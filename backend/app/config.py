import os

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
    # Pasta do ml-train (inference.py, modelos e ref/municipios.csv).
    ML_DIR = os.getenv("ML_DIR", "/home/forge/prog/projects/hackathon/projeto-ml-train/ml-train")


class TestConfig(Config):
    TESTING = True
    # Em Docker aponta para o Postgres de testes; localmente cai no SQLite em memória.
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite://")
