
import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000/analizuj"

from ai_ocena import analizuj_cv
from obsluga_cv import sprawdz_i_odczytaj_cv

st.set_page_config(page_title="AI Recruiter", layout="wide")

if "notatka_cv" not in st.session_state:
    st.session_state.notatka_cv = ""

st.title("AI Recruiter – Analiza i ocena CV")

st.subheader("Notatka rekrutera")
st.text_area(
    "Twoja notatka do aktualnego CV:",
    placeholder="Np. Zaprosić na rozmowę, sprawdzić znajomość SQL...",
    key="notatka_cv"
)


with st.sidebar:
    st.header("Konfiguracja")
    api_key = st.text_input("Klucz API (Groq gsk_...)", type="password")

col_input1, col_input2 = st.columns(2)
with col_input1:
    wymagania = st.text_area(
        "Wymagania stanowiskowe:",
        height=200,
        placeholder="Np. Python, SQL, 2 lata doświadczenia, wykształcenie wyższe, komunikatywność.",
    )

with col_input2:
    tekst_cv = st.text_area(
        "Treść CV kandydata:",
        height=200,
        placeholder="Wklej treść CV kandydata do analizy...",
    )

    plik_cv = st.file_uploader(
        "Lub wgraj CV w formacie PDF:",
        type=["pdf"]
    )

    if plik_cv is not None:
        odczytany_tekst, blad = sprawdz_i_odczytaj_cv(plik_cv)

        if blad:
            st.error(blad)
        else:
            tekst_cv = odczytany_tekst
            st.success("CV zostało poprawnie wczytane!")



if st.button("Oceń kandydata", type="primary"):
    if not api_key or not wymagania.strip() or not tekst_cv.strip():
        st.error("Uzupełnij token API, wymagania oraz treść CV.")
    else:
        with st.spinner("Wysyłam dane do API i analizuję CV..."):
            try:
                payload = {
                    "tekst_cv": tekst_cv,
                    "wymagania": wymagania,
                    "api_key": api_key,
                }
                response = requests.post(API_URL, json=payload, timeout=60)

                if response.status_code != 200:
                    blad = response.json().get("detail", response.text)
                    st.error(f"Błąd API ({response.status_code}): {blad}")
                else:
                    wynik = response.json()

                    st.divider()

                    kategoria = wynik["kategoria"]
                    procent = wynik["wynik_koncowy"]

                    if kategoria == "Rekomendowany":
                        st.success(f"### Wynik końcowy: {procent}% — 🟢 {kategoria} (75–100%)")
                    elif kategoria == "Częściowy match":
                        st.warning(f"### Wynik końcowy: {procent}% — 🟡 {kategoria} (50–74%)")
                    else:
                        st.error(f"### Wynik końcowy: {procent}% — 🔴 {kategoria} (0–49%)")

                    st.write("**Punktacja w poszczególnych kategoriach:**")
                    cols_wagi = st.columns(4)
                    for idx, (nazwa_kat, punkty) in enumerate(wynik["oceny_czastkowe"].items()):
                        cols_wagi[idx].metric(label=nazwa_kat, value=f"{punkty}/100")

                    st.divider()

                    st.subheader("Gap Analysis (Spełnione vs Brakujące wymagania)")
                    col_gap1, col_gap2 = st.columns(2)

                    with col_gap1:
                        st.success("✅ Spełnione wymagania")
                        if wynik["spelnione_wymagania"]:
                            for item in wynik["spelnione_wymagania"]:
                                st.write(f"- {item}")
                        else:
                            st.write("Brak spełnionych wymagań.")

                    with col_gap2:
                        st.warning("❌ Brakujące wymagania")
                        if wynik["brakujace_wymagania"]:
                            for item in wynik["brakujace_wymagania"]:
                                st.write(f"- {item}")
                        else:
                            st.write("Brak brakujących wymagań.")

            except requests.exceptions.ConnectionError:
                st.error("Nie można połączyć się z serwerem FastAPI. Upewnij się, że backend działa na porcie 8000.")
            except Exception as e:
                st.error(f"Wystąpił błąd: {e}")