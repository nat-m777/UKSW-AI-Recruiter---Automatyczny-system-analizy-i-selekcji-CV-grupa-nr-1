# AI Recruiter – Automatyczny system analizy i selekcji CV

Aplikacja wspierająca dział HR w procesie rekrutacji poprzez wykorzystanie modeli językowych (LLM) do automatycznej analizy, oceny oraz rankingowania aplikacji kandydatów na podstawie zdefiniowanych wymagań stanowiskowych.

## Uruchomienie lokalne

1. **Instalacja zależności:**
   `python3 -m pip install -r requirements.txt`

2. **Uruchomienie backendu (Terminal 1):**
   `python3 -m uvicorn main:app --reload`

3. **Uruchomienie frontendu (Terminal 2):**
   `python3 -m streamlit run app.py`