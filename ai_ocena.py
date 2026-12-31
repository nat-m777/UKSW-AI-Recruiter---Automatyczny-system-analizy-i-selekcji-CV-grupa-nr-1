"""
Moduł analizy semantycznej CV z wykorzystaniem dużych modeli językowych (LLM).

Odpowiada za komunikację z API Groq (przez interfejs `langchain_openai.ChatOpenAI`),
wymuszenie ustrukturyzowanej odpowiedzi (Structured Output) zgodnej ze schematem
`WynikAnalizyAI`, wyliczenie ważonego wyniku dopasowania oraz klasyfikację
kandydata do odpowiedniej kategorii decyzyjnej.
"""
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field


class WynikAnalizyAI(BaseModel):
    """
    Schemat ustrukturyzowanej odpowiedzi zwracanej przez model językowy (LLM).

    Definiuje oceny cząstkowe w czterech kategoriach (w skali 0–100) oraz listy
    wymagań spełnionych i brakujących (Gap Analysis).
    """
    hard_skills: int = Field(description="Ocena 0-100 za umiejętności twarde")
    """Ocena punktowa (0–100) za dopasowanie umiejętności technicznych i twardych."""

    doswiadczenie: int = Field(description="Ocena 0-100 za doświadczenie zawodowe")
    """Ocena punktowa (0–100) za staż pracy i trafność doświadczenia zawodowego."""

    wyksztalcenie: int = Field(description="Ocena 0-100 za wykształcenie")
    """Ocena punktowa (0–100) za kierunek i poziom wykształcenia."""

    soft_skills: int = Field(description="Ocena 0-100 za kompetencje miękkie i dodatkowe")
    """Ocena punktowa (0–100) za kompetencje miękkie, języki obce i certyfikaty."""

    spelnione_wymagania: list[str] = Field(description="Lista wymagań ze stanowiska, które kandydat spełnia")
    """Wykaz wymagań stanowiskowych potwierdzonych w treści CV kandydata."""

    brakujace_wymagania: list[str] = Field(description="Lista brakujących wymagań (luki kompetencyjne)")
    """Wykaz kompetencji lub kwalifikacji oczekiwanych w ofercie, których brakuje w CV."""

    proponowane_pytania: list[str] = Field(
        description="Od 3 do 5 pytań na rozmowę kwalifikacyjną, dopasowanych do luk kompetencyjnych kandydata"
    )
def kategoryzuj_wynik(wynik_koncowy: float) -> str:
    """
    Przypisuje kandydata do jednej z trzech kategorii decyzyjnych na podstawie wyniku końcowego.

    Progi klasyfikacji:
        - poniżej 50%: `'Niedopasowany'`
        - od 50% do 74.9%: `'Częściowy match'`
        - od 75% do 100%: `'Rekomendowany'`

    Args:
        wynik_koncowy (float): Ważony wynik dopasowania kandydata w skali 0–100.

    Returns:
        str: Etykieta kategorii decyzyjnej kandydata.
    """
    if wynik_koncowy < 50:
        return "Niedopasowany"
    elif wynik_koncowy < 75:
        return "Częściowy match"
    else:
        return "Rekomendowany"


def analizuj_cv(tekst_cv: str, wymagania: str, api_key: str) -> dict:
    """
    Przeprowadza pełną analizę dopasowania treści CV do wymagań stanowiskowych przy użyciu LLM.

    Wywołuje model językowy przez Groq API (`openai/gpt-oss-120b`), oblicza wynik ważony
    według wag: Hard Skills (40%), Doświadczenie (35%), Wykształcenie (15%),
    Soft Skills (10%), a następnie generuje raport z analizą luk kompetencyjnych.

    Args:
        tekst_cv (str): Pełna treść tekstowa CV kandydata.
        wymagania (str): Opis wymagań i kompetencji dla wybranego stanowiska.
        api_key (str): Klucz uwierzytelniający do usługi Groq Cloud API.

    Returns:
        dict: Słownik zawierający `wynik_koncowy`, `kategoria`, `oceny_czastkowe`,
            `spelnione_wymagania` oraz `brakujace_wymagania`.
    """
    llm = ChatOpenAI(
    model="openai/gpt-oss-120b",
    api_key=api_key.strip(),
    base_url="https://api.groq.com/openai/v1",
    temperature=0.1,
)

    structured_llm = llm.with_structured_output(
        WynikAnalizyAI,
        method="function_calling"
    )

    
    prompt = (
        "Jesteś ekspertem ds. rekrutacji. Oceń poniższe CV kandydata względem wymagań stanowiskowych. "
        "Przyznaj punkty od 0 do 100 dla każdej z 4 kategorii oraz wypisz wymagania spełnione i brakujące. "
        "Dodatkowo wygeneruj od 3 do 5 konkretnych pytań na rozmowę kwalifikacyjną. "
        "Pytania powinny wynikać z brakujących kompetencji kandydata i pomagać rekruterowi "
        "zweryfikować jego wiedzę lub doświadczenie. Jeśli nie ma wyraźnych luk, "
        "przygotuj pytania sprawdzające najważniejsze wymagania stanowiska.\n\n"
        f"WYMAGANIA STANOWISKOWE:\n{wymagania}\n\n"
        f"TREŚĆ CV KANDYDATA:\n{tekst_cv}"
    )

    wynik_ai: WynikAnalizyAI = structured_llm.invoke(prompt)

    hard = wynik_ai.hard_skills
    dosw = wynik_ai.doswiadczenie
    wyksz = wynik_ai.wyksztalcenie
    soft = wynik_ai.soft_skills

    # Punkt 5 MVP
    wynik_koncowy = round(hard * 0.40 + dosw * 0.35 + wyksz * 0.15 + soft * 0.10,1,)

    kategoria = kategoryzuj_wynik(wynik_koncowy)

    return {
        "wynik_koncowy": wynik_koncowy,
        "kategoria": kategoria,
        "oceny_czastkowe": {"Hard Skills (40%)": hard,"Doświadczenie (35%)": dosw,"Wykształcenie (15%)": wyksz,"Dodatkowe/Soft Skills (10%)": soft,},
        "spelnione_wymagania": wynik_ai.spelnione_wymagania,
        "brakujace_wymagania": wynik_ai.brakujace_wymagania,
	"proponowane_pytania": wynik_ai.proponowane_pytania,
    }
