[← Powrót do strony głównej](./index.md)

# Architektura systemu i dokumentacja REST API

## 1. Architektura aplikacji

System **AI Recruiter** jest zbudowany w architekturze klient–serwer i składa się z czterech głównych warstw:

* **`app.py` (Frontend – Streamlit):**
  * Zarządzanie profilami stanowisk (dodawanie i przeglądanie wymagań).
  * Wgrywanie CV kandydata (tekstowo lub z pliku PDF) oraz uruchamianie analizy AI.
  * Przeglądanie historii ocenionych kandydatów z filtrowaniem po kategorii i minimalnym wyniku oraz sortowaniem według dopasowania.
  * Ręczna zmiana statusu rekrutacyjnego (`Zaakceptowany`, `Odrzucony`, `Do ponownego przejrzenia`) oraz dodawanie i edycja notatek rekrutera.
* **`main.py` (Backend – FastAPI):**
  * Warstwa REST API pośrednicząca między interfejsem Streamlit, modułem analizy AI oraz bazą danych PostgreSQL.
  * Walidacja danych wejściowych przy użyciu modeli Pydantic oraz obsługa kodów błędów HTTP.
* **`database.py` (Warstwa danych – SQLAlchemy + PostgreSQL):**
  * Definicja modeli relacyjnych ORM (`Stanowisko`, `AplikacjaCV`).
  * Zarządzanie połączeniami z bazą danych oraz automatyczna inicjalizacja i migracja schematu tabel (`init_db()`).
* **`ai_ocena.py` oraz `obsluga_cv.py` (Logika domenowa i AI):**
  * `obsluga_cv.py` — odczyt i walidacja tekstu z plików PDF.
  * `ai_ocena.py` — komunikacja z API modelu językowego (Groq), wyznaczanie punktacji w 4 kategoriach wagowych, klasyfikacja dopasowania oraz generowanie *Gap Analysis* (spełnione i brakujące wymagania).

---

## 2. Schemat relacyjny bazy danych

Baza danych `ai_recruiter` składa się z dwóch powiązanych tabel (relacja **1:N** — jedno stanowisko może mieć wiele ocenionych aplikacji CV):

### Tabela `stanowiska`
| Kolumna | Typ | Opis |
| :--- | :--- | :--- |
| `id` | `INTEGER` (PK) | Unikalny identyfikator stanowiska. |
| `nazwa` | `VARCHAR(255)` | Nazwa stanowiska (np. *Python Backend Developer*). |
| `wymagania` | `TEXT` | Lista wymagań i kompetencji dla stanowiska. |
| `utworzono` | `TIMESTAMP` | Data i czas utworzenia profilu stanowiska. |

### Tabela `aplikacje_cv`
| Kolumna | Typ | Opis |
| :--- | :--- | :--- |
| `id` | `INTEGER` (PK) | Unikalny identyfikator oceny CV. |
| `stanowisko_id` | `INTEGER` (FK) | Klucz obcy wskazujący na `stanowiska.id`. |
| `nazwa_kandydata` | `VARCHAR(255)` | Imię i nazwisko lub identyfikator kandydata. |
| `tekst_cv` | `TEXT` | Pełna treść przeanalizowanego CV. |
| `wynik_koncowy` | `FLOAT` | Końcowy wynik dopasowania w procentach (`0–100`). |
| `kategoria` | `VARCHAR(100)` | Kategoria dopasowania (`Rekomendowany`, `Częściowy match`, `Niedopasowany`). |
| `oceny_czastkowe` | `JSON` | Słownik ocen w poszczególnych kategoriach wagowych. |
| `spelnione_wymagania` | `JSON` | Lista wymagań spełnionych przez kandydata (*Gap Analysis*). |
| `brakujace_wymagania` | `JSON` | Lista wymagań brakujących w CV (*Gap Analysis*). |
| `notatka` | `TEXT` | Opcjonalna notatka rekrutera dodawana po ocenie CV. |
| `status_rekrutacji` | `VARCHAR(100)` | Status procesu (`Do ponownego przejrzenia`, `Zaakceptowany`, `Odrzucony`). |
| `utworzono` | `TIMESTAMP` | Data i czas wykonania analizy. |

---

## 3. Dokumentacja endpointów REST API

Domyślny adres bazowy lokalnego serwera API: `http://127.0.0.1:8000`  
*(Interaktywna dokumentacja Swagger UI dostępna jest pod adresem `http://127.0.0.1:8000/docs`)*.

| Metoda | Ścieżka | Opis |
| :--- | :--- | :--- |
| `GET` | `/stanowiska` | Pobiera listę wszystkich zapisanych profili stanowisk posortowaną od najnowszych. |
| `POST` | `/stanowiska` | Tworzy nowe stanowisko. Wymaga JSON: `{"nazwa": "...", "wymagania": "..."}`. |
| `POST` | `/analizuj` | Uruchamia analizę AI dla CV względem wybranego stanowiska i zapisuje wynik w bazie. Wymaga JSON: `{"stanowisko_id": 1, "nazwa_kandydata": "...", "tekst_cv": "...", "api_key": "..."}`. |
| `GET` | `/stanowiska/{stanowisko_id}/aplikacje` | Zwraca listę ocenionych aplikacji CV dla wskazanego stanowiska. Obsługuje opcjonalne parametry zapytania: `sortuj` (`najlepsze` / `najgorsze`), `kategoria`, `min_wynik`. |
| `PATCH` | `/aplikacje/{aplikacja_id}/notatka` | Zapisuje lub aktualizuje notatkę rekrutera dla konkretnej aplikacji. Wymaga JSON: `{"notatka": "..."}`. |
| `PATCH` | `/aplikacje/{aplikacja_id}/status` | Aktualizuje status rekrutacyjny kandydata. Wymaga JSON: `{"status_rekrutacji": "Zaakceptowany" | "Odrzucony" | "Do ponownego przejrzenia"}`. |