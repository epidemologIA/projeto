import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/vigilancia"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    RESTX_MASK_SWAGGER = False
    RESTX_ERROR_404_HELP = False
    # Pasta do ml-train (inference.py, modelos e ref/municipios.csv); padrão: ml-train/ do repo.
    ML_DIR = os.getenv("ML_DIR", str(Path(__file__).resolve().parents[2] / "ml-train"))
    # Carrega o modelo ao subir a API (≈45 s, ≈3 GB de RAM) em vez de na 1ª requisição.
    ML_PRELOAD = os.getenv("ML_PRELOAD", "0") == "1"


class TestConfig(Config):
    TESTING = True
    ML_PRELOAD = False
    # Em Docker aponta para o Postgres de testes; localmente cai no SQLite em memória.
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite://")
