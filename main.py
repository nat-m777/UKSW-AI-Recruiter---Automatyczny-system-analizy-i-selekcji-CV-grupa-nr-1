"""
Główny moduł backendu REST API aplikacji AI Recruiter oparty na FastAPI.

Udostępnia endpointy HTTP do zarządzania stanowiskami rekrutacyjnymi, uruchamiania
analizy AI przesłanych aplikacji CV, filtrowania i sortowania wyników dopasowania
oraz aktualizacji statusów i notatek rekrutera w bazie PostgreSQL.
"""
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session
from ai_ocena import analizuj_cv
from database import init_db, get_db, Stanowisko, AplikacjaCV
from typing import Optional

app = FastAPI(title="AI Recruiter API")


@app.on_event("startup")
def on_startup():
    """Zdarzenie startowe aplikacji FastAPI wywołujące inicjalizację schematu bazy danych."""
    init_db()


class StanowiskoCreate(BaseModel):
    """Schemat danych wejściowych (DTO) do utworzenia nowego stanowiska rekrutacyjnego."""
    
    nazwa: str
    """Nazwa stanowiska pracy (nie może być pusta)."""

    wymagania: str
    """Szczegółowy opis wymagań stanowiskowych (nie może być pusty)."""

    @field_validator("nazwa", "wymagania")
    @classmethod
    def nie_moze_byc_puste(cls, v: str) -> str:
        """Waliduje, czy przekazane pole tekstowe nie jest puste ani nie składa się wyłącznie ze spacji."""
        if not v or not v.strip():
            raise ValueError("Pole nie może być puste ani zawierać samych białych znaków.")
        return v.strip()


class AnalizaCVRequest(BaseModel):
    """Schemat danych wejściowych (DTO) żądania analizy CV kandydata przez AI."""

    stanowisko_id: int
    """Identyfikator stanowiska z bazy danych, względem którego oceniane jest CV."""

    nazwa_kandydata: str
    """Imię i nazwisko lub identyfikator kandydata."""

    tekst_cv: str
    """Wyekstrahowana treść tekstowa dokumentu CV."""

    api_key: str
    """Klucz API do serwisu Groq Cloud wymagany do wykonania zapytania LLM."""

class NotatkaUpdate(BaseModel):
    """Schemat danych wejściowych (DTO) do aktualizacji notatki rekrutera przy aplikacji."""
   
    notatka: str
    """Nowa treść notatki przypisanej do kandydata."""

DOZWOLONE_STATUSY = {"Zaakceptowany", "Odrzucony", "Do ponownego przejrzenia"}
"""Zbiór dopuszczalnych wartości statusu rekrutacyjnego kandydata."""

class StatusUpdate(BaseModel):
    """Schemat danych wejściowych (DTO) do zmiany statusu rekrutacyjnego kandydata."""
    
    status_rekrutacji: str
    """Docelowy status rekrutacji (musi należeć do zbioru `DOZWOLONE_STATUSY`)."""


@app.post("/stanowiska")
def dodaj_stanowisko(dane: StanowiskoCreate, db: Session = Depends(get_db)):
    """
    Tworzy i zapisuje nowe stanowisko rekrutacyjne w bazie danych (`POST /stanowiska`).

    Args:
        dane (StanowiskoCreate): Zwalidowane dane nowego stanowiska.
        db (Session): Sesja bazy danych SQLAlchemy.

    Returns:
        Stanowisko: Utworzony rekord stanowiska wraz z nadanym identyfikatorem `id`.
    """
    nowe_stanowisko = Stanowisko(nazwa=dane.nazwa, wymagania=dane.wymagania)
    db.add(nowe_stanowisko)
    db.commit()
    db.refresh(nowe_stanowisko)
    return nowe_stanowisko


@app.get("/stanowiska")
def pobierz_stanowiska(db: Session = Depends(get_db)):
    """
    Zwraca listę wszystkich zapisanych stanowisk posortowaną od najnowszego (`GET /stanowiska`).

    Args:
        db (Session): Sesja bazy danych SQLAlchemy.

    Returns:
        list[Stanowisko]: Lista obiektów `Stanowisko` z bazy danych.
    """
    return db.query(Stanowisko).order_by(Stanowisko.id.desc()).all()



@app.post("/analizuj")
def analizuj_i_zapisz_cv(dane: AnalizaCVRequest, db: Session = Depends(get_db)):
    """
    Przeprowadza ocenę CV za pomocą silnika AI i zapisuje wynik w bazie danych (`POST /analizuj`).

    Weryfikuje kompletność danych wejściowych oraz istnienie wskazanego stanowiska,
    wywołuje funkcję `analizuj_cv`, a następnie utrwala wynik w tabeli `aplikacje_cv`.

    Args:
        dane (AnalizaCVRequest): Dane kandydata, treść CV, ID stanowiska oraz klucz API.
        db (Session): Sesja bazy danych SQLAlchemy.

    Raises:
        HTTPException: Kod 400 przy braku wymaganych pól, 404 gdy stanowisko nie istnieje,
            lub 500 w przypadku błędu komunikacji z API modelu językowego.

    Returns:
        AplikacjaCV: Zapisany rekord oceny CV wraz z punktacją i analizą luk.
    """
    if not dane.api_key.strip() or not dane.tekst_cv.strip() or not dane.nazwa_kandydata.strip():
        raise HTTPException(status_code=400, detail="Uzupełnij klucz API, nazwę kandydata oraz treść CV.")

    stanowisko = db.query(Stanowisko).filter(Stanowisko.id == dane.stanowisko_id).first()
    if not stanowisko:
        raise HTTPException(status_code=404, detail="Wybrane stanowisko nie istnieje.")

    try:
        wynik = analizuj_cv(
            tekst_cv=dane.tekst_cv,
            wymagania=stanowisko.wymagania,
            api_key=dane.api_key
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Błąd analizy AI: {str(e)}")

    nowa_aplikacja = AplikacjaCV(
        stanowisko_id=stanowisko.id,
        nazwa_kandydata=dane.nazwa_kandydata.strip(),
        tekst_cv=dane.tekst_cv.strip(),
        wynik_koncowy=wynik["wynik_koncowy"],
        kategoria=wynik["kategoria"],
        oceny_czastkowe=wynik["oceny_czastkowe"],
        spelnione_wymagania=wynik["spelnione_wymagania"],
        brakujace_wymagania=wynik["brakujace_wymagania"],
	proponowane_pytania=wynik["proponowane_pytania"],
    )
    db.add(nowa_aplikacja)
    db.commit()
    db.refresh(nowa_aplikacja)

    return nowa_aplikacja


@app.patch("/aplikacje/{aplikacja_id}/notatka")
def aktualizuj_notatke(aplikacja_id: int, dane: NotatkaUpdate, db: Session = Depends(get_db)):
    """
    Aktualizuje notatkę rekrutera dla wskazanej aplikacji CV (`PATCH /aplikacje/{aplikacja_id}/notatka`).

    Args:
        aplikacja_id (int): Identyfikator aplikacji CV w bazie danych.
        dane (NotatkaUpdate): Nowa treść notatki.
        db (Session): Sesja bazy danych SQLAlchemy.

    Raises:
        HTTPException: Kod 404, jeśli aplikacja o podanym ID nie istnieje.

    Returns:
        AplikacjaCV: Zaktualizowany rekord aplikacji CV.
    """
    aplikacja = db.query(AplikacjaCV).filter(AplikacjaCV.id == aplikacja_id).first()
    if not aplikacja:
        raise HTTPException(status_code=404, detail="Nie znaleziono oceny CV.")

    aplikacja.notatka = dane.notatka.strip()
    db.commit()
    db.refresh(aplikacja)
    return aplikacja

@app.get("/stanowiska/{stanowisko_id}/aplikacje")
def pobierz_aplikacje_dla_stanowiska(
    stanowisko_id: int,
    sortuj: str = "najlepsze",
    sortuj_po: str = "wynik_koncowy",
    kategoria: Optional[str] = None,
    min_wynik: float = 0.0,
    cecha_filtr: Optional[str] = None,
    min_ocena_cechy: float = 0.0,
    db: Session = Depends(get_db)
):
    """
    Pobiera listę przeanalizowanych CV dla danego stanowiska z obsługą filtrowania
    i sortowania również po wybranej cesze (ocenie cząstkowej).

    Args:
        stanowisko_id (int): Identyfikator stanowiska.
        sortuj (str, optional): Kierunek sortowania (`'najlepsze'` lub `'najgorsze'`).
        sortuj_po (str, optional): Kryterium sortowania (`'wynik_koncowy'` lub nazwa cechy
            z `oceny_czastkowe`, np. `'Hard Skills (40%)'`).
        kategoria (Optional[str], optional): Filtr po kategorii dopasowania.
        min_wynik (float, optional): Minimalny próg wyniku końcowego (domyślnie `0.0`).
        cecha_filtr (Optional[str], optional): Nazwa cechy do filtrowania po progu minimalnym.
        min_ocena_cechy (float, optional): Minimalna ocena (0–100) dla wskazanej cechy.
        db (Session): Sesja bazy danych SQLAlchemy.

    Returns:
        list[AplikacjaCV]: Przefiltrowana i posortowana lista aplikacji kandydatów.
    """
    query = db.query(AplikacjaCV).filter(
        AplikacjaCV.stanowisko_id == stanowisko_id,
        AplikacjaCV.wynik_koncowy >= min_wynik
    )

    if kategoria and kategoria != "Wszystkie":
        query = query.filter(AplikacjaCV.kategoria == kategoria)

    aplikacje = query.all()

    # Filtrowanie po minimalnej ocenie wybranej cechy
    if cecha_filtr and cecha_filtr != "Brak" and min_ocena_cechy > 0:
        aplikacje = [
            a for a in aplikacje
            if float((a.oceny_czastkowe or {}).get(cecha_filtr, 0)) >= min_ocena_cechy
        ]

    # Wybór klucza sortowania (wynik końcowy lub wybrana cecha cząstkowa)
    odwrotnie = (sortuj != "najgorsze")
    if sortuj_po and sortuj_po != "wynik_koncowy":
        aplikacje.sort(
            key=lambda x: float((x.oceny_czastkowe or {}).get(sortuj_po, 0)),
            reverse=odwrotnie
        )
    else:
        aplikacje.sort(
            key=lambda x: float(x.wynik_koncowy),
            reverse=odwrotnie
        )

    return aplikacje

@app.get("/stanowiska/{stanowisko_id}/statystyki")
def pobierz_statystyki(stanowisko_id: int, db: Session = Depends(get_db)):
    """Zwraca statystyki punktowe kandydatów dla wybranego stanowiska."""

    stanowisko = db.query(Stanowisko).filter(
        Stanowisko.id == stanowisko_id
    ).first()

    if not stanowisko:
        raise HTTPException(status_code=404, detail="Wybrane stanowisko nie istnieje.")

    aplikacje = db.query(AplikacjaCV).filter(
        AplikacjaCV.stanowisko_id == stanowisko_id
    ).all()

    wyniki = [a.wynik_koncowy for a in aplikacje]
    liczba = len(wyniki)

    return {
        "liczba_kandydatow": liczba,
        "sredni_wynik": round(sum(wyniki) / liczba, 2) if liczba else 0,
        "rozkład_punktowy": {
            "0-49": sum(1 for w in wyniki if w < 50),
            "50-74": sum(1 for w in wyniki if 50 <= w < 75),
            "75-100": sum(1 for w in wyniki if w >= 75),
        },
        "kategorie": {
            "Rekomendowany": sum(1 for a in aplikacje if a.kategoria == "Rekomendowany"),
            "Częściowy match": sum(1 for a in aplikacje if a.kategoria == "Częściowy match"),
            "Niedopasowany": sum(1 for a in aplikacje if a.kategoria == "Niedopasowany"),
        }
    }

@app.patch("/aplikacje/{aplikacja_id}/status")
def aktualizuj_status_kandydata(aplikacja_id: int, dane: StatusUpdate, db: Session = Depends(get_db)):
    """
    Zmienia status rekrutacyjny wybranego kandydata (`PATCH /aplikacje/{aplikacja_id}/status`).

    Args:
        aplikacja_id (int): Identyfikator aplikacji CV w bazie danych.
        dane (StatusUpdate): Nowy status rekrutacji z listy dozwolonych wartości.
        db (Session): Sesja bazy danych SQLAlchemy.

    Raises:
        HTTPException: Kod 400 przy nieprawidłowej nazwie statusu lub 404, gdy aplikacja nie istnieje.

    Returns:
        AplikacjaCV: Zaktualizowany rekord aplikacji CV.
    """
    if dane.status_rekrutacji not in DOZWOLONE_STATUSY:
        raise HTTPException(
            status_code=400,
            detail=f"Nieprawidłowy status. Dozwolone wartości: {', '.join(DOZWOLONE_STATUSY)}"
        )

    aplikacja = db.query(AplikacjaCV).filter(AplikacjaCV.id == aplikacja_id).first()
    if not aplikacja:
        raise HTTPException(status_code=404, detail="Nie znaleziono oceny CV.")

    aplikacja.status_rekrutacji = dane.status_rekrutacji
    db.commit()
    db.refresh(aplikacja)
    return aplikacja
