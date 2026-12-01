from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session
from ai_ocena import analizuj_cv
from database import init_db, get_db, Stanowisko, AplikacjaCV

app = FastAPI(title="AI Recruiter API")

class ZapytanieCV(BaseModel):
    tekst_cv: str
    wymagania: str
    api_key: str

@app.post("/analizuj")
def endpoint_analizuj_cv(dane: ZapytanieCV):
    if not dane.api_key.strip() or not dane.wymagania.strip() or not dane.tekst_cv.strip():
        raise HTTPException(status_code=400, detail="Uzupełnij token API, wymagania oraz treść CV.")
    
    try:
        return analizuj_cv(
            tekst_cv=dane.tekst_cv,
            wymagania=dane.wymagania,
            api_key=dane.api_key
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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
    notatka: str = ""


#endpointy stanowisk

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
        notatka=dane.notatka.strip(),
    )
    db.add(nowa_aplikacja)
    db.commit()
    db.refresh(nowa_aplikacja)

    return nowa_aplikacja


@app.get("/stanowiska/{stanowisko_id}/aplikacje")
def pobierz_aplikacje_dla_stanowiska(stanowisko_id: int, db: Session = Depends(get_db)):
    return (
        db.query(AplikacjaCV)
        .filter(AplikacjaCV.stanowisko_id == stanowisko_id)
        .order_by(AplikacjaCV.wynik_koncowy.desc())
        .all()
    )