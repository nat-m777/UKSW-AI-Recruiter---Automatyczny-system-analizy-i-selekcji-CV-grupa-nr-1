[← Powrót do strony głównej](./index.md)

# Dokumentacja klas, metod i pól projektu

Poniższa sekcja opisuje strukturę kodu źródłowego aplikacji **AI Recruiter**, w tym modele bazodanowe SQLAlchemy, schematy walidacji Pydantic oraz główne funkcje logiki biznesowej i integracji z AI.

---

## 1. Moduł `database.py` (Modele ORM i połączenie z bazą)

Moduł odpowiada za konfigurację silnika SQLAlchemy, sesji bazodanowych oraz definicję klas mapowanych na tabele w bazie PostgreSQL.

### Klasa `Stanowisko(Base)`
Reprezentuje profil stanowiska rekrutacyjnego wraz z wymaganiami (`__tablename__ = "stanowiska"`).

* **Pola (atrybuty):**
  * `id: Column(Integer, primary_key=True, index=True)` — unikalny identyfikator stanowiska.
  * `nazwa: Column(String(255), nullable=False)` — nazwa stanowiska (np. *Python Developer*).
  * `wymagania: Column(Text, nullable=False)` — opis wymagań i kompetencji oczekiwanych od kandydata.
  * `utworzono: Column(DateTime, default=datetime.utcnow)` — znacznik czasu utworzenia wpisu.
  * `aplikacje: relationship("AplikacjaCV", back_populates="stanowisko", cascade="all, delete-orphan")` — relacja **1:N** wiążąca stanowisko ze wszystkimi przypisanymi aplikacjami CV.

### Klasa `AplikacjaCV(Base)`
Reprezentuje pojedyncze ocenione CV kandydata przypisane do konkretnego stanowiska (`__tablename__ = "aplikacje_cv"`).

* **Pola (atrybuty):**
  * `id: Column(Integer, primary_key=True, index=True)` — unikalny identyfikator aplikacji.
  * `stanowisko_id: Column(Integer, ForeignKey("stanowiska.id"), nullable=False)` — klucz obcy wskazujący na stanowisko.
  * `nazwa_kandydata: Column(String(255), nullable=False)` — imię i nazwisko lub etykieta kandydata.
  * `tekst_cv: Column(Text, nullable=False)` — pełna treść tekstowa przeanalizowanego CV.
  * `wynik_koncowy: Column(Float, nullable=False)` — łączny wynik dopasowania w skali `0–100%`.
  * `kategoria: Column(String(100), nullable=False)` — kategoria dopasowania (`Rekomendowany`, `Częściowy match`, `Niedopasowany`).
  * `oceny_czastkowe: Column(JSON, nullable=False)` — słownik ocen w poszczególnych kryteriach wagowych.
  * `spelnione_wymagania: Column(JSON, nullable=False)` — lista wymagań spełnionych przez kandydata (*Gap Analysis*).
  * `brakujace_wymagania: Column(JSON, nullable=False)` — lista brakujących kompetencji (*Gap Analysis*).
  * `notatka: Column(Text, nullable=True)` — opcjonalna notatka rekrutera dodawana po ocenie.
  * `status_rekrutacji: Column(String(100), nullable=False, default="Do ponownego przejrzenia")` — status kandydata w procesie rekrutacji.
  * `utworzono: Column(DateTime, default=datetime.utcnow)` — data i czas przeprowadzenia analizy.
  * `stanowisko: relationship("Stanowisko", back_populates="aplikacje")` — relacja zwrotna do obiektu `Stanowisko`.

### Funkcje pomocnicze modułu `database.py`
* `init_db() -> None` — tworzy tabele w bazie PostgreSQL (`Base.metadata.create_all`) oraz wykonuje bezpieczną migrację kolumny `status_rekrutacji` (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`).
* `get_db() -> Generator[Session, None, None]` — generator dostarczający sesję bazodanową SQLAlchemy dla endpointów FastAPI z automatycznym zamknięciem połączenia w bloku `finally`.

---

## 2. Moduł `main.py` (Backend REST API i modele Pydantic)

Moduł definiuje aplikację `FastAPI`, schematy walidacji danych wejściowych oraz metody obsługujące żądania HTTP.

### Klasy schematów wejściowych (`BaseModel`)
* **`StanowiskoCreate`** — waliduje dane przy tworzeniu stanowiska:
  * `nazwa: str` — nazwa stanowiska.
  * `wymagania: str` — treść wymagań.
* **`AnalizaRequest`** — waliduje dane przesyłane do oceny CV przez AI:
  * `stanowisko_id: int` — ID stanowiska z bazy.
  * `nazwa_kandydata: str` — nazwa kandydata.
  * `tekst_cv: str` — wyekstrahowany tekst CV.
  * `api_key: Optional[str]` — klucz API Groq (jeśli nie ustawiono w zmiennej środowiskowej).
* **`NotatkaUpdate`** — waliduje aktualizację notatki rekrutera:
  * `notatka: str` — treść notatki.
* **`StatusUpdate`** — waliduje zmianę statusu rekrutacyjnego:
  * `status_rekrutacji: str` — jedna z dozwolonych wartości (`Zaakceptowany`, `Odrzucony`, `Do ponownego przejrzenia`).

### Kluczowe funkcje endpointów API
* `pobierz_stanowiska(db: Session)` (`GET /stanowiska`) — zwraca listę wszystkich stanowisk posortowaną malejąco po dacie utworzenia.
* `utworz_stanowisko(dane: StanowiskoCreate, db: Session)` (`POST /stanowiska`) — waliduje dane i zapisuje nowy rekord `Stanowisko` w bazie.
* `analizuj_cv(dane: AnalizaRequest, db: Session)` (`POST /analizuj`) — pobiera wymagania stanowiska, wywołuje funkcję `ocen_cv_ai()`, a następnie zapisuje pełny wynik analizy w tabeli `aplikacje_cv`.
* `pobierz_aplikacje(stanowisko_id: int, sortuj: str, kategoria: Optional[str], min_wynik: Optional[float], db: Session)` (`GET /stanowiska/{stanowisko_id}/aplikacje`) — filtruje i sortuje kandydatów przypisanych do danego stanowiska.
* `aktualizuj_notatke(aplikacja_id: int, dane: NotatkaUpdate, db: Session)` (`PATCH /aplikacje/{aplikacja_id}/notatka`) — zapisuje notatkę rekrutera dla wybranej aplikacji.
* `aktualizuj_status(aplikacja_id: int, dane: StatusUpdate, db: Session)` (`PATCH /aplikacje/{aplikacja_id}/status`) — weryfikuje poprawność statusu i aktualizuje pole `status_rekrutacji`.

---

## 3. Moduł `ai_ocena.py` (Silnik oceny AI i Gap Analysis)

Moduł integruje aplikację z zewnętrznym modelem językowym (Groq API) w celu ustrukturyzowanej oceny CV.

### Kluczowe funkcje
* `ocen_cv_ai(wymagania: str, tekst_cv: str, api_key: Optional[str] = None) -> dict` — wysyła prompt systemowy wraz z wymaganiami stanowiska i treścią CV do modelu LLM, parsuje odpowiedź JSON i zwraca słownik zawierający `wynik_koncowy`, `kategoria`, `oceny_czastkowe`, `spelnione_wymagania` oraz `brakujace_wymagania`.

---

## 4. Moduł `obsluga_cv.py` (Przetwarzanie plików PDF)

Moduł odpowiada za odczyt plików przesyłanych przez użytkownika w interfejsie Streamlit.

### Kluczowe funkcje
* `wyciagnij_tekst_z_pdf(plik_pdf) -> str` — odczytuje kolejne strony dokumentu PDF przy użyciu biblioteki `pypdf` (`PdfReader`), łączy wyodrębniony tekst oraz sprawdza, czy plik nie jest pusty lub zaszyfrowany.