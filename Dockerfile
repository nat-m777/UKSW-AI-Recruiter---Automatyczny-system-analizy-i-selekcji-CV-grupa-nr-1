FROM python:3.11-slim

WORKDIR /app

COPY . .

RUN if [ -f requirements.txt ]; then pip install --no-cache-dir -r requirements.txt; fi && \
    pip install --no-cache-dir fastapi uvicorn streamlit sqlalchemy "psycopg[binary]" pypdf langchain-groq requests

EXPOSE 8000 8501