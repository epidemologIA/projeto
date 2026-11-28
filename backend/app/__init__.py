import click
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

    @app.cli.command("relatorio-exemplo")
    @click.option("--saida", default="relatorio_exemplo.pdf", help="Arquivo .pdf ou .tex")
    @click.option("--motor", default="auto", help="auto, tectonic, latexmk ou olcli")
    def relatorio_exemplo(saida, motor):
        """Gera o relatório de demanda com os dados de app/relatorios/exemplo.json."""
        import json
        from pathlib import Path

        from .relatorios import compilar_pdf, renderizar_tex

        dados = json.loads(
            (Path(__file__).parent / "relatorios" / "exemplo.json").read_text("utf-8")
        )
        tex = renderizar_tex(dados)
        if saida.endswith(".tex"):
            Path(saida).write_text(tex, encoding="utf-8")
        else:
            Path(saida).write_bytes(compilar_pdf(tex, motor=motor))
        print(f"Gerado: {saida}")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    if app.config.get("ML_PRELOAD"):
        _carregar_modelo(app)

    return app


def _carregar_modelo(app: Flask) -> None:
    """Carrega o modelo já na subida (com gunicorn --preload, uma vez só, antes dos workers).

    Se falhar (arquivos do LFS ausentes etc.), a API sobe mesmo assim: os endpoints de previsão
    respondem 503 e tentam carregar de novo na próxima requisição.
    """
    from .previsoes import ModeloIndisponivelError, obter_preditor

    with app.app_context():
        try:
            from .mapa import obter_mapa

            # níveis das semanas passadas já na subida; a previsão (thread) começa no worker,
            # em gunicorn.conf.py, porque threads não sobrevivem ao fork do --preload
            obter_mapa(obter_preditor(), iniciar_previsao=False)
            app.logger.warning("Modelo de previsão carregado de %s", app.config["ML_DIR"])
        except ModeloIndisponivelError as exc:
            app.logger.error("Modelo não carregado na subida: %s", exc)
