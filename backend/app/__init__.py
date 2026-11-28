from flask import Flask
from flask_cors import CORS

from .config import Config
from .extensions import db


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    CORS(app)

    from . import models  # noqa: F401  (registra as tabelas)
    from .api import bp as api_bp

    app.register_blueprint(api_bp)

    @app.cli.command("init-db")
    def init_db():
        """Cria as tabelas no banco configurado em DATABASE_URL."""
        db.create_all()
        print("Tabelas criadas.")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app
