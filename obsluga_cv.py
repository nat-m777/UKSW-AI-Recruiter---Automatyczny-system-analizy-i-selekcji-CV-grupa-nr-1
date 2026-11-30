
import fitz


def sprawdz_i_odczytaj_cv(plik):
    """
    Sprawdza format pliku CV i odczytuje jego tekst.
    Zwraca tekst CV albo komunikat o błędzie.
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
