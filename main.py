from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session
from ai_ocena import analizuj_cv
from database import init_db, get_db, Stanowisko, AplikacjaCV
from typing import Optional

app = FastAPI(title="AI Recruiter API")


@app.on_event("startup")
def on_startup():
    init_db()


class StanowiskoCreate(BaseModel):
    nazwa: str
    wymagania: str

    @field_validator("nazwa", "wymagania")
    @classmethod
    def nie_moze_byc_puste(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Pole nie może być puste ani zawierać samych białych znaków.")
        return v.strip()


class AnalizaCVRequest(BaseModel):
    stanowisko_id: int
    nazwa_kandydata: str
    tekst_cv: str
    api_key: str

class NotatkaUpdate(BaseModel):
    notatka: str

DOZWOLONE_STATUSY = {"Zaakceptowany", "Odrzucony", "Do ponownego przejrzenia"}

class StatusUpdate(BaseModel):
    status_rekrutacji: str

# endpointy stanowisk
@app.post("/stanowiska")
def dodaj_stanowisko(dane: StanowiskoCreate, db: Session = Depends(get_db)):
    nowe_stanowisko = Stanowisko(nazwa=dane.nazwa, wymagania=dane.wymagania)
    db.add(nowe_stanowisko)
    db.commit()
    db.refresh(nowe_stanowisko)
    return nowe_stanowisko


@app.get("/stanowiska")
def pobierz_stanowiska(db: Session = Depends(get_db)):
    return db.query(Stanowisko).order_by(Stanowisko.id.desc()).all()


# endpointy cv i dopasowania
@app.post("/analizuj")
def analizuj_i_zapisz_cv(dane: AnalizaCVRequest, db: Session = Depends(get_db)):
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
    )
    db.add(nowa_aplikacja)
    db.commit()
    db.refresh(nowa_aplikacja)

    return nowa_aplikacja


@app.patch("/aplikacje/{aplikacja_id}/notatka")
def aktualizuj_notatke(aplikacja_id: int, dane: NotatkaUpdate, db: Session = Depends(get_db)):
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
    kategoria: Optional[str] = None,
    min_wynik: float = 0.0,
    db: Session = Depends(get_db)
):
    query = db.query(AplikacjaCV).filter(
        AplikacjaCV.stanowisko_id == stanowisko_id,
        AplikacjaCV.wynik_koncowy >= min_wynik
    )

    if kategoria and kategoria != "Wszystkie":
        query = query.filter(AplikacjaCV.kategoria == kategoria)

    if sortuj == "najgorsze":
        query = query.order_by(AplikacjaCV.wynik_koncowy.asc())
    else:
        query = query.order_by(AplikacjaCV.wynik_koncowy.desc())

    return query.all()

@app.patch("/aplikacje/{aplikacja_id}/status")
def aktualizuj_status_kandydata(aplikacja_id: int, dane: StatusUpdate, db: Session = Depends(get_db)):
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