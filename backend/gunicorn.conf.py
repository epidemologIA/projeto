"""Configuração do gunicorn (lida automaticamente da pasta de trabalho)."""


def post_worker_init(worker):
    """Começa a previsão do mapa assim que o worker sobe (não espera a 1ª requisição)."""
    app = worker.wsgi
    if not app.config.get("ML_PRELOAD"):
        return
    from app.mapa import obter_mapa
    from app.previsoes import ModeloIndisponivelError, obter_preditor

    with app.app_context():
        try:
            obter_mapa(obter_preditor())
        except ModeloIndisponivelError as exc:
            app.logger.error("Previsão do mapa não iniciada: %s", exc)
