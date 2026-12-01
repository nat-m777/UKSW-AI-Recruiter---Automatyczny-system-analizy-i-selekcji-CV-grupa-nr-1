
import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"

from ai_ocena import analizuj_cv
from obsluga_cv import sprawdz_i_odczytaj_cv

st.set_page_config(page_title="AI Recruiter", layout="wide")

if "notatka_cv" not in st.session_state:
    st.session_state.notatka_cv = ""

st.title("AI Recruiter – Analiza i ocena CV")



with st.sidebar:
    st.header("Konfiguracja")
    api_key = st.text_input("Klucz API (Groq gsk_...)", type="password")


#Pobranie stanowisk z PostgreSQL przy każdym uruchomieniu aplikacji
try:
    resp_stanowiska = requests.get(f"{API_URL}/stanowiska", timeout=10)
    stanowiska = resp_stanowiska.json() if resp_stanowiska.status_code == 200 else []
except requests.exceptions.ConnectionError:
    st.error("Nie można połączyć się z serwerem FastAPI. Uruchom backend na porcie 8000.")
    st.stop()

#Podział na dwie zakładki (1. Zarządzanie stanowiskami, 2. Wasz obecny ekran oceny + historia)
tab_stanowiska, tab_ocena = st.tabs(["📋 Stanowiska i wymagania", "📄 Analiza CV i historia sesji"])

#zakładka 1: dodawanie stanowiska
with tab_stanowiska:
    st.subheader("Dodaj nowe stanowisko")
    with st.form("form_stanowisko", clear_on_submit=True):
        nazwa_stanowiska = st.text_input(
            "Nazwa stanowiska:",
            placeholder="Np. Python Backend Developer"
        )
        wymagania_stanowiska = st.text_area(
            "Lista wymagań i kompetencji:",
            height=180,
            placeholder="Np. Python, SQL, 2 lata doświadczenia, wykształcenie wyższe, komunikatywność."
        )
        if st.form_submit_button("Zapisz stanowisko", type="primary"):
            if not nazwa_stanowiska.strip() or not wymagania_stanowiska.strip():
                st.error("Pusty profil nie może zostać zapisany. Uzupełnij nazwę stanowiska oraz wymagania.")
            else:
                res = requests.post(
                    f"{API_URL}/stanowiska",
                    json={"nazwa": nazwa_stanowiska, "wymagania": wymagania_stanowiska},
                    timeout=15
                )
                if res.status_code == 200:
                    st.success(f"Zapisano stanowisko: {nazwa_stanowiska}")
                    st.rerun()
                else:
                    st.error(f"Błąd zapisu: {res.json().get('detail', res.text)}")

    st.divider()
    st.subheader("Zapisane stanowiska (z poprzednich sesji)")
    if not stanowiska:
        st.info("Brak zapisanych stanowisk w bazie danych.")
    else:
        for s in stanowiska:
            with st.expander(f"#{s['id']} — {s['nazwa']}"):
                st.write(s["wymagania"])


#zakładka 2
with tab_ocena:
    if not stanowiska:
        st.warning("Najpierw dodaj stanowisko w zakładce 'Stanowiska i wymagania'.")
    else:
        #Wybór stanowiska z bazy oraz podanie nazwy/identyfikatora kandydata
        mapa_stanowisk = {f"#{s['id']} — {s['nazwa']}": s for s in stanowiska}
        wybrana_etykieta = st.selectbox("Wybierz stanowisko z bazy:", list(mapa_stanowisk.keys()))
        wybrane_stanowisko = mapa_stanowisk[wybrana_etykieta]

        nazwa_kandydata = st.text_input("Imię i nazwisko / identyfikator kandydata:", placeholder="Np. Anna Nowak")

        #notatka rekrutera
        st.subheader("Notatka rekrutera")
        st.text_area(
            "Twoja notatka do aktualnego CV:",
            placeholder="Np. Zaprosić na rozmowę, sprawdzić znajomość SQL...",
            key="notatka_cv"
        )

        
        col_input1, col_input2 = st.columns(2)
        with col_input1:
            wymagania = st.text_area(
                "Wymagania stanowiskowe (wczytane ze stanowiska):",
                value=wybrane_stanowisko["wymagania"],
                height=200,
                disabled=True,  # Zablokowane do edycji, bo pochodzą z zapisanego profilu stanowiska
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

        # przycisk oceny
        if st.button("Oceń kandydata", type="primary"):
            if not api_key or not nazwa_kandydata.strip() or not tekst_cv.strip():
                st.error("Uzupełnij token API, nazwę kandydata oraz treść CV.")
            else:
                with st.spinner("Wysyłam dane do API, analizuję CV i zapisuję w bazie..."):
                    try:
                        payload = {
                            "stanowisko_id": wybrane_stanowisko["id"],
                            "nazwa_kandydata": nazwa_kandydata,
                            "tekst_cv": tekst_cv,
                            "notatka": st.session_state.notatka_cv,
                            "api_key": api_key,
                        }
                        response = requests.post(f"{API_URL}/analizuj", json=payload, timeout=60)

                        if response.status_code != 200:
                            blad = response.json().get("detail", response.text)
                            st.error(f"Błąd API ({response.status_code}): {blad}")
                        else:
                            st.success("Ocena zapisana w bazie! Odświeżam listę dopasowań...")
                            st.rerun()  

                    except requests.exceptions.ConnectionError:
                        st.error("Nie można połączyć się z serwerem FastAPI. Upewnij się, że backend działa na porcie 8000.")
                    except Exception as e:
                        st.error(f"Wystąpił błąd: {e}")

        # sekcja wyswietlajaca wyniki z aktualnej i poprzednich sesji z bazy danych
        st.divider()
        st.subheader(f"Zapisane CV i dopasowania dla stanowiska: {wybrane_stanowisko['nazwa']}")

        resp_aplikacje = requests.get(f"{API_URL}/stanowiska/{wybrane_stanowisko['id']}/aplikacje", timeout=10)
        aplikacje = resp_aplikacje.json() if resp_aplikacje.status_code == 200 else []

        if not aplikacje:
            st.info("Brak ocenionych CV dla tego stanowiska.")
        else:
            for wynik in aplikacje:
                kategoria = wynik["kategoria"]
                procent = wynik["wynik_koncowy"]
                ikona = "🟢" if kategoria == "Rekomendowany" else ("🟡" if kategoria == "Częściowy match" else "🔴")

                with st.expander(f"{ikona} {wynik['nazwa_kandydata']} — {procent}% ({kategoria})", expanded=True):
                    # Tutaj wklejony Wasz oryginalny blok wyświetlania wyników:
                    if kategoria == "Rekomendowany":
                        st.success(f"### Wynik końcowy: {procent}% — 🟢 {kategoria} (75–100%)")
                    elif kategoria == "Częściowy match":
                        st.warning(f"### Wynik końcowy: {procent}% — 🟡 {kategoria} (50–74%)")
                    else:
                        st.error(f"### Wynik końcowy: {procent}% — 🔴 {kategoria} (0–49%)")

                    if wynik.get("notatka"):
                        st.info(f"**Notatka rekrutera:** {wynik['notatka']}")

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

                    with st.expander("Pokaż zapisaną treść CV"):
                        st.text(wynik["tekst_cv"])