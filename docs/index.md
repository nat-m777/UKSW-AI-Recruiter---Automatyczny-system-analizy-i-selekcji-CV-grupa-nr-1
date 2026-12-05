# AI Recruiter – Dokumentacja Techniczna

**AI Recruiter** to aplikacja wspierająca proces rekrutacji poprzez automatyczną analizę dopasowania dokumentów CV (tekstowych oraz PDF) do wymagań stanowiskowych z wykorzystaniem modeli językowych (Groq API), backendu **FastAPI**, interfejsu **Streamlit** oraz bazy danych **PostgreSQL**.

## Spis treści

1. [Konfiguracja lokalnej bazy danych PostgreSQL](./instalacja-bazy.md) – instalacja, tworzenie bazy `ai_recruiter`, zmienna `DATABASE_URL`.
2. [Architektura systemu i dokumentacja REST API](./architektura-api.md) – podział modułów, schemat relacyjny bazy danych oraz opis endpointów.
3. [Dokumentacja klas, metod i pól projektu](./dokumentacja-kodu.md) – opis modeli ORM, schematów Pydantic oraz głównych funkcji aplikacji.

## Szybki start

1. Upewnij się, że masz uruchomiony serwer PostgreSQL z utworzoną bazą `ai_recruiter`.
2. Zainstaluj wymagane biblioteki:
   ```bash
   pip install -r requirements.txt