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
    # E-mail dos relatórios. Padrão: Mailpit (servidor de testes, não entrega nada).
    MAIL_SERVER = os.getenv("MAIL_SERVER", "localhost")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "1025"))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "0") == "1"
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_FROM = os.getenv("MAIL_FROM", "epidemIA <relatorios@epidemia.app.br>")
    # Ao cadastrar uma farmácia, envia o relatório de exemplo para o e-mail dela.
    ENVIAR_RELATORIO_NO_CADASTRO = os.getenv("ENVIAR_RELATORIO_NO_CADASTRO", "1") == "1"


class TestConfig(Config):
    TESTING = True
    ML_PRELOAD = False
    ENVIAR_RELATORIO_NO_CADASTRO = False
    # Em Docker aponta para o Postgres de testes; localmente cai no SQLite em memória.
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite://")
