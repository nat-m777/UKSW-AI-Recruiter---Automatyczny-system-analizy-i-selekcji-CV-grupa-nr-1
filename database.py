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
    __tablename__ = "stanowiska"

    id = Column(Integer, primary_key=True, index=True)
    nazwa = Column(String(255), nullable=False)
    wymagania = Column(Text, nullable=False)
    utworzono = Column(DateTime, default=datetime.utcnow)

    aplikacje = relationship("AplikacjaCV", back_populates="stanowisko", cascade="all, delete-orphan")


class AplikacjaCV(Base):
    __tablename__ = "aplikacje_cv"

    id = Column(Integer, primary_key=True, index=True)
    stanowisko_id = Column(Integer, ForeignKey("stanowiska.id"), nullable=False)
    nazwa_kandydata = Column(String(255), nullable=False)
    tekst_cv = Column(Text, nullable=False)
    wynik_koncowy = Column(Float, nullable=False)
    kategoria = Column(String(100), nullable=False)
    oceny_czastkowe = Column(JSON, nullable=False)
    spelnione_wymagania = Column(JSON, nullable=False)
    brakujace_wymagania = Column(JSON, nullable=False)
    utworzono = Column(DateTime, default=datetime.utcnow)
    status_rekrutacji = Column(String(100), default="Do ponownego przejrzenia", nullable=False)
    stanowisko = relationship("Stanowisko", back_populates="aplikacje")
    notatka = Column(Text, default="")


def init_db():
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE aplikacje_cv "
                "ADD COLUMN IF NOT EXISTS status_rekrutacji VARCHAR(100) NOT NULL DEFAULT 'Do ponownego przejrzenia';"
            )
        )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()