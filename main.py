from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from ai_ocena import analizuj_cv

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