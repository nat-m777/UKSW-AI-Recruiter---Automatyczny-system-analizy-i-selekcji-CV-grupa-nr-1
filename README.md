# AI Recruiter – Automatyczny system analizy i selekcji CV

Aplikacja wspierająca dział HR w procesie rekrutacji poprzez wykorzystanie modeli językowych (LLM) do automatycznej analizy, oceny oraz rankingowania aplikacji kandydatów na podstawie zdefiniowanych wymagań stanowiskowych.

## Uruchomienie lokalne

1. **Instalacja zależności:**
   `python3 -m pip install -r requirements.txt`

2. **Przygotowanie bazy PostgreSQL (jednorazowo):**
   * Uruchom serwer PostgreSQL (np. na macOS: `brew services start postgresql@18`).
   * Utwórz pustą bazę danych: `createdb ai_recruiter`
   * *(Opcjonalnie)* Jeśli używasz innych danych logowania niż domyślny użytkownik systemowy, ustaw zmienną środowiskową:
     `export DATABASE_URL="postgresql://uzytkownik:haslo@localhost:5432/ai_recruiter"`

3. **Uruchomienie backendu (Terminal 1):**
   `python3 -m uvicorn main:app --reload`
   *(Dokumentacja API dostępna pod `http://127.0.0.1:8000/docs`)*

4. **Uruchomienie frontendu (Terminal 2):**
   `python3 -m streamlit run app.py`
   *(Interfejs dostępny pod `http://localhost:8501`)*

5. **Konfiguracja klucza API:**
   Aplikacja wykorzystuje do oceny CV model językowy udostępniany przez GroqCloud.
   Aby uzyskać wymagany klucz należy:
   a) Zarejestrować lub zalogować się na https://console.groq.com/home
   b) Przejść do zakładki **API Keys** i kliknąć **Create API Key**
   c) Skopiować wygenerowany klucz i wkleić go w polu **Klucz API** w panelu bocznym aplikacji

