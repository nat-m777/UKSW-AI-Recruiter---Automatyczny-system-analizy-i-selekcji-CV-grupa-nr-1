[← Powrót do strony głównej](./index.md)

# Konfiguracja lokalnej bazy danych PostgreSQL

Aplikacja **AI Recruiter** wykorzystuje relacyjną bazę danych **PostgreSQL** do trwałego przechowywania profili stanowisk, analizowanych dokumentów CV, wyników dopasowania, notatek rekrutera oraz statusów rekrutacyjnych. Po sklonowaniu repozytorium z serwisu GitHub należy utworzyć lokalną bazę danych zgodnie z poniższą instrukcją.

## 1. Wymagania wstępne
* Zainstalowany i uruchomiony serwer **PostgreSQL** (wersja 14 lub nowsza).
* Zainstalowane zależności Pythona z pliku `requirements.txt` (w tym `sqlalchemy` oraz `psycopg2-binary`).

## 2. Instalacja i uruchomienie PostgreSQL

* **macOS (Homebrew):**
  ```bash
  brew install postgresql@16
  brew services start postgresql@16