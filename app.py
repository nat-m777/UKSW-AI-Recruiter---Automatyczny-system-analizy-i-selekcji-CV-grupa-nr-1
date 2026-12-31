"""
Moduł warstwy prezentacji (Frontend) aplikacji AI Recruiter oparty na frameworku Streamlit.

Odpowiada za renderowanie interfejsu użytkownika w przeglądarce oraz komunikację
z backendem REST API (FastAPI) przez żądania HTTP (`requests`).

Główne sekcje interfejsu:
- Panel boczny (`st.sidebar`): konfiguracja klucza uwierzytelniającego Groq Cloud API.
- Zakładka `Stanowiska i wymagania`: formularz definiowania nowych profili rekrutacyjnych
      oraz podgląd stanowisk zapisanych w bazie PostgreSQL.
- Zakładka `Analiza CV i historia sesji`: wybór stanowiska, przesyłanie CV w formacie PDF
      lub DOCX (lub wklejenie treści tekstowej), uruchamianie oceny AI, filtrowanie i sortowanie
      rankingu kandydatów po wyniku i cechach, zmiana statusu rekrutacyjnego oraz zarządzanie
      notatkami rekrutera.
"""
import streamlit as st
import requests
from obsluga_cv import sprawdz_i_odczytaj_cv, sprawdz_dane_kontaktowe

API_URL = "http://127.0.0.1:8000"
"""Bazowy adres URL serwera backendowego FastAPI."""

st.set_page_config(page_title="AI Recruiter", layout="wide")

st.title("AI Recruiter – Analiza i ocena CV")

with st.sidebar:
    st.header("Konfiguracja")
    api_key = st.text_input("Klucz API (Groq gsk_...)", type="password")

# Pobranie stanowisk z PostgreSQL przy każdym uruchomieniu aplikacji
try:
    resp_stanowiska = requests.get(f"{API_URL}/stanowiska", timeout=10)
    stanowiska = resp_stanowiska.json() if resp_stanowiska.status_code == 200 else []
except requests.exceptions.ConnectionError:
    st.error("Nie można połączyć się z serwerem FastAPI. Uruchom backend na porcie 8000.")
    st.stop()

# Podział na dwie zakładki
tab_stanowiska, tab_ocena = st.tabs(["📋 Stanowiska i wymagania", "📄 Analiza CV i historia sesji"])

# Zakładka 1: dodawanie stanowiska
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

# Zakładka 2: analiza CV i historia
with tab_ocena:
    if not stanowiska:
        st.warning("Najpierw dodaj stanowisko w zakładce 'Stanowiska i wymagania'.")
    else:
        mapa_stanowisk = {f"#{s['id']} — {s['nazwa']}": s for s in stanowiska}
        wybrana_etykieta = st.selectbox("Wybierz stanowisko z bazy:", list(mapa_stanowisk.keys()))
        wybrane_stanowisko = mapa_stanowisk[wybrana_etykieta]

        nazwa_kandydata = st.text_input("Imię i nazwisko / identyfikator kandydata:", placeholder="Np. Anna Nowak")

        col_input1, col_input2 = st.columns(2)
        with col_input1:
            wymagania = st.text_area(
                "Wymagania stanowiskowe (wczytane ze stanowiska):",
                value=wybrane_stanowisko["wymagania"],
                height=200,
                disabled=True,
            )

        with col_input2:
            tekst_cv = st.text_area(
                "Treść CV kandydata:",
                height=200,
                placeholder="Wklej treść CV kandydata do analizy...",
            )

            plik_cv = st.file_uploader(
                "Lub wgraj CV w formacie PDF lub DOCX:",
                type=["pdf", "docx"]
            )

            if plik_cv is not None:
                odczytany_tekst, blad = sprawdz_i_odczytaj_cv(plik_cv)
                if blad:
                    st.error(blad)
                else:
                    tekst_cv = odczytany_tekst
                    st.success("CV zostało poprawnie wczytane!")

            if tekst_cv.strip():
                brakujace_dane = sprawdz_dane_kontaktowe(tekst_cv)
                if brakujace_dane:
                    st.warning(
                        f"⚠️ Niekompletne dane kandydata — w CV nie znaleziono: "
                        f"{', '.join(brakujace_dane)}."
                    )

        # Przycisk oceny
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

        # Sekcja wyświetlająca wyniki z aktualnej i poprzednich sesji z bazy danych
        st.divider()
        st.subheader(f"Zapisane CV i dopasowania dla stanowiska: {wybrane_stanowisko['nazwa']}")

        CECHY_DOSTEPNE = [
            "Hard Skills (40%)",
            "Doświadczenie (35%)",
            "Wykształcenie (15%)",
            "Dodatkowe/Soft Skills (10%)",
        ]

        # Rząd 1: Główne kryteria sortowania i kategoria
        col_f1, col_f2, col_f3 = st.columns([2, 2, 2])
        with col_f1:
            kryterium_sortowania = st.selectbox(
                "Sortuj według (najważniejsza cecha):",
                options=["Wynik końcowy (ważony)"] + CECHY_DOSTEPNE,
                key="kryterium_sortowania_cecha"
            )
        with col_f2:
            opcja_sortowania = st.selectbox(
                "Kierunek sortowania:",
                options=["Od najlepszego do najgorszego", "Od najgorszego do najlepszego"],
                key="sortowanie_kandydatow"
            )
        with col_f3:
            filtr_kategoria = st.selectbox(
                "Filtruj po kategorii:",
                options=["Wszystkie", "Rekomendowany", "Częściowy match", "Niedopasowany"],
                key="filtr_kategorii"
            )

        # Rząd 2: Progi minimalne (wynik ogólny + wybrana cecha)
        col_p1, col_p2, col_p3 = st.columns([2, 2, 2])
        with col_p1:
            min_procent = st.slider(
                "Minimalny wynik ogólny (%):",
                min_value=0,
                max_value=100,
                value=0,
                step=5,
                key="filtr_min_wynik"
            )
        with col_p2:
            filtr_cecha = st.selectbox(
                "Filtruj po minimalnej ocenie cechy:",
                options=["Brak"] + CECHY_DOSTEPNE,
                key="filtr_cecha_nazwa"
            )
        with col_p3:
            min_ocena_cechy = st.slider(
                "Minimalna ocena wybranej cechy (pkt):",
                min_value=0,
                max_value=100,
                value=0,
                step=5,
                disabled=(filtr_cecha == "Brak"),
                key="filtr_min_ocena_cechy"
            )

        param_sortuj = "najlepsze" if opcja_sortowania == "Od najlepszego do najgorszego" else "najgorsze"
        param_sortuj_po = "wynik_koncowy" if kryterium_sortowania == "Wynik końcowy (ważony)" else kryterium_sortowania

        params = {
            "sortuj": param_sortuj,
            "sortuj_po": param_sortuj_po,
            "kategoria": filtr_kategoria,
            "min_wynik": min_procent,
            "cecha_filtr": filtr_cecha if filtr_cecha != "Brak" else None,
            "min_ocena_cechy": min_ocena_cechy if filtr_cecha != "Brak" else 0,
        }

        resp_aplikacje = requests.get(
            f"{API_URL}/stanowiska/{wybrane_stanowisko['id']}/aplikacje",
            params=params,
            timeout=10
        )
        aplikacje = resp_aplikacje.json() if resp_aplikacje.status_code == 200 else []
        # Statystyki rekrutacyjne dla wybranego stanowiska
        resp_statystyki = requests.get(
            f"{API_URL}/stanowiska/{wybrane_stanowisko['id']}/statystyki",
            timeout=10
        )

        if resp_statystyki.status_code == 200:
            statystyki = resp_statystyki.json()

            st.subheader("📊 Analityka rekrutacyjna")

            met1, met2 = st.columns(2)
            met1.metric(
                "Liczba kandydatów",
                statystyki["liczba_kandydatow"]
            )
            met2.metric(
                "Średni wynik dopasowania",
                f"{statystyki['sredni_wynik']}%"
            )

            rozklad = statystyki["rozkład_punktowy"]

            st.write("**Rozkład punktowy kandydatów:**")
            st.bar_chart({
                "Przedział": ["0–49%", "50–74%", "75–100%"],
                "Liczba kandydatów": [
                    rozklad["0-49"],
                    rozklad["50-74"],
                    rozklad["75-100"]
                ]
            }, x="Przedział", y="Liczba kandydatów")

            st.write("**Liczba kandydatów w poszczególnych kategoriach:**")
            st.write(statystyki["kategorie"])

        st.divider()

        if not aplikacje:
            st.info("Brak ocenionych CV dla tego stanowiska.")
        else:
            STATUSY_OPCJE = ["Do ponownego przejrzenia", "Zaakceptowany", "Odrzucony"]
            STATUSY_IKONY = {
                "Zaakceptowany": "✅",
                "Odrzucony": "⛔",
                "Do ponownego przejrzenia": "⏳",
            }
            for wynik in aplikacje:
                app_id = wynik["id"]
                kategoria = wynik["kategoria"]
                procent = wynik["wynik_koncowy"]
                aktualny_status = wynik.get("status_rekrutacji") or "Do ponownego przejrzenia"
                ikona = "🟢" if kategoria == "Rekomendowany" else ("🟡" if kategoria == "Częściowy match" else "🔴")
                ikona_statusu = STATUSY_IKONY.get(aktualny_status, "⏳")

                with st.expander(
                    f"{ikona} {wynik['nazwa_kandydata']} — {procent}% ({kategoria}) | Status: {ikona_statusu} {aktualny_status}",
                    expanded=False
                ):
                    brakujace_dane_karta = sprawdz_dane_kontaktowe(wynik["tekst_cv"])
                    if brakujace_dane_karta:
                        st.warning(
                            f"⚠️ Niekompletne dane kandydata — brak w CV: "
                            f"{', '.join(brakujace_dane_karta)}."
                        )

                    # Ręczna zmiana statusu rekrutacyjnego
                    col_st1, col_st2 = st.columns([3, 1])
                    with col_st1:
                        wybrany_status = st.selectbox(
                            "Status rekrutacyjny kandydata:",
                            options=STATUSY_OPCJE,
                            index=STATUSY_OPCJE.index(aktualny_status) if aktualny_status in STATUSY_OPCJE else 0,
                            key=f"select_status_{app_id}",
                        )
                    with col_st2:
                        st.write("")
                        st.write("")
                        if st.button("Zapisz status", key=f"btn_status_{app_id}"):
                            res_status = requests.patch(
                                f"{API_URL}/aplikacje/{app_id}/status",
                                json={"status_rekrutacji": wybrany_status},
                                timeout=10,
                            )
                            if res_status.status_code == 200:
                                st.success(f"Zmieniono status na: {wybrany_status}")
                                st.rerun()
                            else:
                                st.error("Nie udało się zaktualizować statusu.")

                    st.divider()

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

                    st.divider()

                    st.subheader("🎯 Proponowane pytania na rozmowę")

                    pytania = wynik.get("proponowane_pytania") or []

                    if pytania:
                        for idx, pytanie in enumerate(pytania, start=1):
                            st.write(f"**{idx}.** {pytanie}")
                    else:
                        st.info("Brak zapisanych pytań dla tego kandydata.")

                    aktualna_notatka = (wynik.get("notatka") or "").strip()
                    stan_edycji_klucz = f"edytuj_notatke_{app_id}"

                    if aktualna_notatka:
                        st.info(f"**Notatka rekrutera:** {aktualna_notatka}")

                    etykieta_przycisku = "✏️ Edytuj notatkę" if aktualna_notatka else "➕ Dodaj notatkę"
                    if st.button(etykieta_przycisku, key=f"toggle_notatka_{app_id}"):
                        st.session_state[stan_edycji_klucz] = not st.session_state.get(stan_edycji_klucz, False)

                    if st.session_state.get(stan_edycji_klucz, False):
                        wpisana_notatka = st.text_area(
                            "Treść notatki rekrutera:",
                            value=aktualna_notatka,
                            placeholder="Np. Zaprosić na rozmowę techniczną, dopytać o SQL...",
                            key=f"pole_notatka_{app_id}",
                        )
                        col_n1, col_n2 = st.columns([1, 5])
                        with col_n1:
                            if st.button("Zapisz", type="primary", key=f"zapisz_notatka_{app_id}"):
                                res_notatka = requests.patch(
                                    f"{API_URL}/aplikacje/{app_id}/notatka",
                                    json={"notatka": wpisana_notatka},
                                    timeout=10,
                                )
                                if res_notatka.status_code == 200:
                                    st.session_state[stan_edycji_klucz] = False
                                    st.rerun()
                                else:
                                    st.error("Nie udało się zapisać notatki.")
                        with col_n2:
                            if st.button("Anuluj", key=f"anuluj_notatka_{app_id}"):
                                st.session_state[stan_edycji_klucz] = False
                                st.rerun()

                    with st.expander("Pokaż zapisaną treść CV"):
                        st.text(wynik["tekst_cv"])
