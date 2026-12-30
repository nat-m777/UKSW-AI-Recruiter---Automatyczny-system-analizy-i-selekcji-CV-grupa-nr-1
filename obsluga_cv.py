"""
Moduł obsługi i walidacji plików CV w formacie PDF.

Wykorzystuje bibliotekę PyMuPDF (`fitz`) do weryfikacji integralności przesłanych
dokumentów oraz ekstrakcji warstwy tekstowej ze wszystkich stron pliku CV.
"""
import fitz
import re


def sprawdz_i_odczytaj_cv(plik):
    """
    Waliduje format oraz nagłówek pliku PDF, a następnie wyodrębnia z niego treść tekstową.

    Sprawdza kolejno:
        1. Rozszerzenie pliku (`.pdf`).
        2. Sygnaturę binarną nagłówka pliku (`%PDF-`).
        3. Możliwość poprawnego otwarcia dokumentu i obecność warstwy tekstowej.

    Args:
        plik: Obiekt pliku przesłanego przez interfejs użytkownika (np. `UploadedFile` ze Streamlit).

    Returns:
        tuple[str | None, str | None]: Krotka `(tekst_cv, komunikat_bledu)`.
            W przypadku sukcesu zwraca `(wyodrebniony_tekst, None)`, a w przypadku
            błędu walidacji lub uszkodzenia pliku `(None, opis_bledu)`.
    """

    # Sprawdzenie rozszerzenia
    if not plik.name.lower().endswith(".pdf"):
        return None, "Nieprawidłowy format pliku. Wgraj CV w formacie PDF."

    # Odczyt zawartości pliku
    zawartosc = plik.read()

    # Sprawdzenie nagłówka PDF
    if not zawartosc.startswith(b"%PDF-"):
        return None, "Plik ma rozszerzenie PDF, ale nie jest prawidłowym dokumentem PDF."

    try:
        dokument = fitz.open(stream=zawartosc, filetype="pdf")

        tekst = ""

        for strona in dokument:
            tekst += strona.get_text()

        dokument.close()

        if not tekst.strip():
            return None, "Nie udało się odczytać tekstu z CV. Plik może być pusty lub zawierać skan."

        return tekst, None

    except Exception:
        return None, "Nie udało się otworzyć pliku PDF. Plik może być uszkodzony."


import re

def sprawdz_dane_kontaktowe(tekst_cv: str) -> list[str]:
    """
    Sprawdza, czy w treści CV znajdują się podstawowe dane kontaktowe kandydata:
    imię i nazwisko, adres e-mail oraz numer telefonu.

    Args:
        tekst_cv (str): Wyekstrahowana treść tekstowa CV.

    Returns:
        list[str]: Lista brakujących danych (np. `['imię i nazwisko', 'adres e-mail']`).
    """
    brakujace = []

    # 1. Sprawdzanie imienia i nazwiska (wymagane DWA słowa w tej samej linii)
    linie = [linia.strip() for linia in tekst_cv.splitlines() if linia.strip()]

    wzorzec_etykieta = (
        r"(?i)imi[ęe][ \t]+i[ \t]+nazwisko[ \t]*:[ \t]*"
        r"[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+[ \t]+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż-]+"
    )
    wzorzec_naglowek = (
        r"^[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+[ \t]+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż-]+$"
    )

    ma_imie_nazwisko = bool(
        re.search(wzorzec_etykieta, tekst_cv)
        or any(re.match(wzorzec_naglowek, linia) for linia in linie[:3])
    )
    if not ma_imie_nazwisko:
        brakujace.append("imię i nazwisko")

    # 2. Wzorzec adresu e-mail
    wzorzec_email = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
    if not re.search(wzorzec_email, tekst_cv):
        brakujace.append("adres e-mail")

    # 3. Wzorzec numeru telefonu (np. +48 123 456 789, 123-456-789, 123456789)
    wzorzec_telefon = r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{2,3}\)?[\s-]?){2,3}\d{2,3}"
    if not re.search(wzorzec_telefon, tekst_cv):
        brakujace.append("numer telefonu")

    return brakujace