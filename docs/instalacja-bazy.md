[← Powrót do strony głównej](./index.md)

# Konfiguracja lokalnej bazy danych PostgreSQL

Aplikacja **AI Recruiter** wykorzystuje relacyjną bazę danych **PostgreSQL** do trwałego przechowywania profili stanowisk, analizowanych dokumentów CV, wyników dopasowania, notatek rekrutera oraz statusów rekrutacyjnych. Po sklonowaniu repozytorium z serwisu GitHub należy utworzyć lokalną bazę danych zgodnie z poniższą instrukcją.

## 1. Wymagania wstępne
- Zainstalowany i uruchomiony serwer **PostgreSQL** (wersja 14 lub nowsza).
- Zainstalowane zależności Pythona z pliku `requirements.txt` (w tym `sqlalchemy` oraz `psycopg2-binary`).

## 2. Instalacja i uruchomienie PostgreSQL

- **macOS (Homebrew):**
  ```bash
  brew install postgresql@16
  brew services start postgresql@16
  ```

- **Linux (Ubuntu / Debian):**
  ```bash
  sudo apt update
  sudo apt install postgresql postgresql-contrib
  sudo systemctl start postgresql
  sudo systemctl enable postgresql
  ```

- **Windows:**
  - Pobierz oficjalny instalator ze strony [enterprisedb.com/downloads/postgres-postgresql-downloads](https://www.enterprisedb.com/downloads/postgres-postgresql-downloads) (wybierz PostgreSQL 16 dla Windows x86-64).
  - Uruchom plik `.exe`, ustaw hasło dla użytkownika `postgres` i pozostaw domyślny port **`5432`**.
  - Upewnij się w usługach systemu (`Win + R` → `services.msc`), że usługa **`postgresql-x64-16`** ma status **Uruchomiono**.

## 3. Utworzenie bazy danych `ai_recruiter`

Domyślnie backend łączy się z lokalną bazą danych o nazwie **`ai_recruiter`** na porcie **`5432`**.

- **macOS:**
  ```bash
  createdb ai_recruiter
  ```

- **Linux (Ubuntu / Debian):**
  ```bash
  sudo -u postgres createdb ai_recruiter
  ```

- **Windows:**
  - Otwórz z menu Start aplikację **SQL Shell (psql)**, zatwierdź domyślne parametry (`localhost`, `postgres`, `5432`, `postgres`) i wpisz hasło ustawione podczas instalacji.
  - Wykonaj polecenie SQL:
    ```sql
    CREATE DATABASE ai_recruiter;
    ```
  - Wpisz `\q`, aby zamknąć konsolę (bazę możesz też utworzyć graficznie w programie **pgAdmin 4** → Databases → Create → Database).

## 4. Konfiguracja połączenia (`DATABASE_URL`)

- **macOS / Linux:**
  ```bash
  export DATABASE_URL="postgresql://postgres:twoje_haslo@localhost:5432/ai_recruiter"
  ```

- **Windows (PowerShell):**
  ```powershell
  $env:DATABASE_URL="postgresql://postgres:twoje_haslo@localhost:5432/ai_recruiter"
  ```

## 5. Automatyczna inicjalizacja schematu tabel

- **macOS / Linux:**
  ```bash
  python3 -m uvicorn main:app --reload
  ```

- **Windows:**
  ```powershell
  python -m uvicorn main:app --reload
  ```

## 6. Weryfikacja poprawności działania

- Uruchom backend FastAPI (krok 5) i upewnij się, że w terminalu nie pojawiają się błędy połączenia z bazą danych.
- W drugim oknie terminala uruchom interfejs użytkownika Streamlit:
  ```bash
  streamlit run app.py
  ```
- Dodaj testowe stanowisko w zakładce **Stanowiska i wymagania** i odśwież stronę (`F5` / `Cmd+R`) — jeśli stanowisko pozostaje widoczne na liście, baza danych została skonfigurowana poprawnie.