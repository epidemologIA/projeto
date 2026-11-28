from flask import Blueprint
from flask_restx import Api

from ..previsoes import ModeloIndisponivelError
from .common import ConflitoError, DadosInvalidosError
from .doencas import ns as doencas_ns
from .farmacias import ns as farmacias_ns
from .mapa import ns as mapa_ns
from .medicamentos import ns as medicamentos_ns
from .previsoes import ns as previsoes_ns
from .relatorios import ns as relatorios_ns
from .usuarios import ns as usuarios_ns

bp = Blueprint("api", __name__, url_prefix="/api")

api = Api(
    bp,
    title="Vigilância de Arboviroses — API",
    version="0.1",
    description=(
        "CRUD de usuários, farmácias, doenças e medicamentos; previsões de casos e relatórios."
    ),
    doc="/docs",
)

for namespace in (
    usuarios_ns,
    farmacias_ns,
    doencas_ns,
    medicamentos_ns,
    previsoes_ns,
    mapa_ns,
    relatorios_ns,
):
    api.add_namespace(namespace)


@api.errorhandler(DadosInvalidosError)
def _erro_validacao(erro: DadosInvalidosError):
    return {"message": "Dados inválidos.", "errors": erro.erros}, 400


@api.errorhandler(ConflitoError)
def _erro_conflito(erro: ConflitoError):
    return {"message": str(erro)}, 409


@api.errorhandler(ModeloIndisponivelError)
def _erro_modelo(erro: ModeloIndisponivelError):
    return {"message": str(erro)}, 503
