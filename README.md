# AI Recruiter – Automatyczny system analizy i selekcji CV
Aplikacja wspierająca dział HR w procesie rekrutacji poprzez wykorzystanie modeli językowych (LLM) do automatycznej analizy, oceny oraz rankingowania aplikacji kandydatów na podstawie zdefiniowanych wymagań stanowiskowych.

## Uruchomienie lokalne
1. `pip install -r requirements.txt`
Terminal 1 - uruchomienie backendu
2. `python3 -m uvicorn main:app --reload'
Terminal 2 - uruchomienie frontendu
3. `python3 -m streamlit run app.py'