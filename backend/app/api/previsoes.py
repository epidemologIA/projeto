from flask_restx import Namespace, Resource, reqparse

from ..previsoes import buscar_municipios, obter_preditor
from ..validators import UFS

ns = Namespace("previsoes", description="Previsões de casos de arboviroses (modelo do ml-train)")

semana_parser = reqparse.RequestParser()
semana_parser.add_argument(
    "semana", type=int, location="args", help="Semana epidemiológica YYYYWW (padrão: a última)"
)

busca_parser = reqparse.RequestParser()
busca_parser.add_argument("nome", required=True, location="args", help="Busca parcial pelo nome")
busca_parser.add_argument("uf", location="args")


def prever(nivel: str, codigo, semana: int | None) -> dict:
    """Chama o modelo e traduz os erros do contrato: KeyError → 404, ValueError → 422."""
    try:
        return obter_preditor().prever(nivel, codigo, semana)
    except KeyError:
        ns.abort(404, f"Sem modelo para {'o município' if nivel == 'mun' else 'a UF'} {codigo}.")
    except ValueError as exc:
        ns.abort(422, f"Dados insuficientes para a previsão: {exc}")


@ns.route("/municipios")
class MunicipioBusca(Resource):
    @ns.expect(busca_parser)
    def get(self):
        """Busca municípios pelo nome (sem acento), ex.: ?nome=João Pessoa&uf=PB (máx. 50)."""
        args = busca_parser.parse_args()
        return buscar_municipios(args["nome"], args["uf"])


@ns.route("/municipios/<int:mun6>")
@ns.param("mun6", "Código IBGE de 6 dígitos, ex.: 250750 (Campina Grande)")
class PrevisaoMunicipio(Resource):
    @ns.expect(semana_parser)
    def get(self, mun6):
        """Série recente, previsão das próximas semanas e indicadores do município."""
        return prever("mun", mun6, semana_parser.parse_args()["semana"])


@ns.route("/estados/<string:uf>")
@ns.param("uf", "Sigla da UF, ex.: PB")
class PrevisaoEstado(Resource):
    @ns.expect(semana_parser)
    def get(self, uf):
        """Série recente, previsão das próximas semanas e indicadores da UF."""
        uf = uf.upper()
        if uf not in UFS:
            ns.abort(404, f"UF inválida: {uf}.")
        return prever("uf", uf, semana_parser.parse_args()["semana"])
