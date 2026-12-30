"""
Moduł obsługi i walidacji plików CV w formatach PDF oraz DOCX.

Wykorzystuje bibliotekę PyMuPDF (`fitz`) do weryfikacji integralności plików PDF
oraz `python-docx` do odczytu plików DOCX (paragrafów i tabel). Zawiera również
walidację kompletności podstawowych danych kontaktowych kandydata.
"""
import io
import re
import fitz
from docx import Document


def _odczytaj_docx(zawartosc: bytes) -> str:
    """Wyodrębnia tekst z pliku DOCX (paragrafy oraz zawartość tabel)."""
    dokument = Document(io.BytesIO(zawartosc))
    fragmenty = []

    for akapit in dokument.paragraphs:
        if akapit.text.strip():
            fragmenty.append(akapit.text.strip())

    for tabela in dokument.tables:
        for wiersz in tabela.rows:
            komorki = [k.text.strip() for k in wiersz.cells if k.text.strip()]
            if komorki:
                fragmenty.append(" | ".join(komorki))

    return "\n".join(fragmenty)


def sprawdz_i_odczytaj_cv(plik):
    """
    Waliduje format oraz integralność pliku PDF lub DOCX, a następnie wyodrębnia
    z niego treść tekstową.

    Args:
        plik: Obiekt pliku przesłanego przez interfejs użytkownika (np. `UploadedFile` ze Streamlit).

    Returns:
        tuple[str | None, str | None]: Krotka `(tekst_cv, komunikat_bledu)`.
            W przypadku sukcesu zwraca `(wyodrebniony_tekst, None)`, a w przypadku
            błędu walidacji lub uszkodzenia pliku `(None, opis_bledu)`.
    """
    nazwa_pliku = plik.name.lower()
    zawartosc = plik.read()

    if nazwa_pliku.endswith(".pdf"):
        if not zawartosc.startswith(b"%PDF-"):
            return None, "Plik ma rozszerzenie PDF, ale nie jest prawidłowym dokumentem PDF."

        try:
            dokument = fitz.open(stream=zawartosc, filetype="pdf")
            tekst = "".join(strona.get_text() for strona in dokument)
            dokument.close()

            if not tekst.strip():
                return None, "Nie udało się odczytać tekstu z CV. Plik może być pusty lub zawierać skan."

            return tekst, None
        except Exception:
            return None, "Nie udało się otworzyć pliku PDF. Plik może być uszkodzony."

    elif nazwa_pliku.endswith(".docx"):
        if not zawartosc.startswith(b"PK"):
            return None, "Plik ma rozszerzenie DOCX, ale nie jest prawidłowym dokumentem DOCX."

        try:
            tekst = _odczytaj_docx(zawartosc)

            if not tekst.strip():
                return None, "Nie udało się odczytać tekstu z CV. Plik DOCX jest pusty."

            return tekst, None
        except Exception as e:
            return None, f"Nie udało się otworzyć pliku DOCX: {e}"

    return None, "Nieprawidłowy format pliku. Wgraj CV w formacie PDF lub DOCX."


def sprawdz_dane_kontaktowe(tekst_cv: str) -> list[str]:
    """
    Sprawdza, czy w treści CV znajdują się podstawowe dane kontaktowe kandydata:
    adres e-mail oraz numer telefonu.

    Args:
        tekst_cv (str): Wyekstrahowana treść tekstowa CV.

    Returns:
        list[str]: Lista brakujących danych (np. `['adres e-mail', 'numer telefonu']`).
    """
    brakujace = []

    # 1. Wzorzec adresu e-mail
    wzorzec_email = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
    if not re.search(wzorzec_email, tekst_cv):
        brakujace.append("adres e-mail")

    # 2. Wzorzec numeru telefonu (np. +48 123 456 789, 123-456-789, 123456789)
    wzorzec_telefon = r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{2,3}\)?[\s-]?){2,3}\d{2,3}"
    if not re.search(wzorzec_telefon, tekst_cv):
        brakujace.append("numer telefonu")

    return brakujace