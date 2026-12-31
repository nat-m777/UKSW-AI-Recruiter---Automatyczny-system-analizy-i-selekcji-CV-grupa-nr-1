"""
Moduł warstwy bazodanowej aplikacji AI Recruiter.

Odpowiada za konfigurację połączenia z bazą danych PostgreSQL za pomocą SQLAlchemy ORM,
definicję modeli tabel (`Stanowisko`, `AplikacjaCV`), automatyczną inicjalizację
schematu bazy danych oraz zarządzanie cyklem życia sesji bazodanowych.
"""

import os
import getpass
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, JSON, DateTime, ForeignKey, text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DOMYSLNY_USER = getpass.getuser()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"postgresql://{DOMYSLNY_USER}@localhost:5432/ai_recruiter"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Stanowisko(Base):
    """
    Model ORM reprezentujący profil stanowiska rekrutacyjnego (tabela `stanowiska`).

    Przechowuje nazwę otwartej rekrutacji, opis wymagań kwalifikacyjnych oraz relację
    do wszystkich przypisanych aplikacji kandydatów.
    """
    __tablename__ = "stanowiska"

    id = Column(Integer, primary_key=True, index=True)
    """Unikalny identyfikator stanowiska (klucz główny)."""
    nazwa = Column(String(255), nullable=False)
    """Nazwa stanowiska pracy (np. 'Junior Python Developer')."""
    wymagania = Column(Text, nullable=False)
    """Szczegółowy opis wymagań twardych i miękkich dla stanowiska."""
    utworzono = Column(DateTime, default=datetime.utcnow)
    """Znacznik czasu (UTC) utworzenia rekordu stanowiska."""

    aplikacje = relationship("AplikacjaCV", back_populates="stanowisko", cascade="all, delete-orphan")
    """Relacja jeden-do-wielu z aplikacjami kandydatów (`AplikacjaCV`) złożonymi na to stanowisko."""


class AplikacjaCV(Base):
    """
    Model ORM reprezentujący przeanalizowane CV kandydata (tabela `aplikacje_cv`).

    Przechowuje wyekstrahowaną treść dokumentu CV, wynik punktowy dopasowania,
    oceny cząstkowe, zestawienie luk kompetencyjnych (Gap Analysis), status
    rekrutacyjny oraz notatki rekrutera.
    """
    __tablename__ = "aplikacje_cv"

    id = Column(Integer, primary_key=True, index=True)
    """Unikalny identyfikator aplikacji CV (klucz główny)."""

    stanowisko_id = Column(Integer, ForeignKey("stanowiska.id"), nullable=False)
    """Klucz obcy wskazujący na powiązane stanowisko w tabeli `stanowiska`."""

    nazwa_kandydata = Column(String(255), nullable=False)
    """Imię i nazwisko kandydata lub nazwa identyfikująca przesłane CV."""

    tekst_cv = Column(Text, nullable=False)
    """Pełna treść tekstowa wyodrębniona z pliku CV kandydata."""

    wynik_koncowy = Column(Float, nullable=False)
    """Ważony wynik końcowy dopasowania kandydata do stanowiska w skali 0–100%."""

    kategoria = Column(String(100), nullable=False)
    """Kategoria decyzyjna kandydata (np. 'Rekomendowany', 'Częściowy match', 'Niedopasowany')."""

    oceny_czastkowe = Column(JSON, nullable=False)
    """Słownik JSON z punktacją cząstkową w poszczególnych kategoriach (np. hard skills, doświadczenie)."""

    spelnione_wymagania = Column(JSON, nullable=False)
    """Lista JSON wymagań ze stanowiska potwierdzonych w CV kandydata."""

    brakujace_wymagania = Column(JSON, nullable=False)
    """Lista JSON brakujących kompetencji (Gap Analysis) niewykazanych w CV."""

    proponowane_pytania = Column(JSON, nullable=False, default=list)

    utworzono = Column(DateTime, default=datetime.utcnow)
    """Znacznik czasu (UTC) wykonania analizy i zapisania aplikacji."""

    status_rekrutacji = Column(String(100), default="Do ponownego przejrzenia", nullable=False)
    """Aktualny status kandydata w procesie rekrutacji (np. 'Do ponownego przejrzenia', 'Zaakceptowany', 'Odrzucony')."""

    stanowisko = relationship("Stanowisko", back_populates="aplikacje")
    """Relacja zwrotna do obiektu `Stanowisko`, którego dotyczy aplikacja."""

    notatka = Column(Text, default="")
    """Indywidualna notatka lub komentarz dodany przez rekrutera."""


def init_db():
    """
    Inicjalizuje schemat bazy danych przy starcie serwera aplikacji.
    Tworzy brakujące tabele i uzupełnia brakujące kolumny.
    """
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE aplikacje_cv "
                "ADD COLUMN IF NOT EXISTS status_rekrutacji VARCHAR(100) NOT NULL DEFAULT 'Do ponownego przejrzenia';"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE aplikacje_cv "
                "ADD COLUMN IF NOT EXISTS proponowane_pytania JSON NOT NULL DEFAULT '[]'::json;"
            )
        )


def get_db():
    """
    Generator sesji bazodanowej wykorzystywany jako zależność (Dependency Injection) w FastAPI.

    Yields:
        Session: Aktywna sesja SQLAlchemy (`SessionLocal`) automatycznie zamykana po obsłużeniu żądania.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
