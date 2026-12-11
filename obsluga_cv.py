"""
Moduł obsługi i walidacji plików CV w formacie PDF.

Wykorzystuje bibliotekę PyMuPDF (`fitz`) do weryfikacji integralności przesłanych
dokumentów oraz ekstrakcji warstwy tekstowej ze wszystkich stron pliku CV.
"""
import fitz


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
