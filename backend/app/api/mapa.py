from flask_restx import Namespace, Resource, reqparse

from ..mapa import obter_mapa
from ..previsoes import obter_preditor
from ..validators import UFS

ns = Namespace(
    "mapa",
    description="Níveis de risco por semana (observado) e da próxima semana (modelo), para o mapa",
)

semana_parser = reqparse.RequestParser()
semana_parser.add_argument(
    "semana", type=int, location="args", help="Semana epidemiológica YYYYWW (padrão: a última)"
)


def _mapa():
    return obter_mapa(obter_preditor())


def _semana(mapa) -> tuple[int, str]:
    semana = semana_parser.parse_args()["semana"] or mapa.ultima_observada
    if semana == mapa.semana_previsao:
        return semana, "previsao"
    if semana not in mapa.semanas:
        ns.abort(404, f"Semana {semana} fora do período do mapa.")
    return semana, "observado"


@ns.route("/semanas")
class Semanas(Resource):
    def get(self):
        """Semanas disponíveis (observadas), a semana prevista e o andamento da previsão."""
        return _mapa().info()


@ns.route("/estados")
class Estados(Resource):
    @ns.expect(semana_parser)
    def get(self):
        """Nível de risco de cada UF na semana (observado ou previsão).

        Na semana da previsão vêm só as UFs já calculadas (a previsão de uma UF é calculada
        quando os municípios dela são pedidos).
        """
        mapa = _mapa()
        semana, tipo = _semana(mapa)
        niveis = mapa.estados(semana)
        return {
            "semana": semana,
            "tipo": tipo,
            "regioes": [{"codigo": uf, "nivel": n} for uf, n in sorted(niveis.items())],
        }


@ns.route("/municipios/<string:uf>")
@ns.param("uf", "Sigla da UF, ex.: PB")
class Municipios(Resource):
    @ns.expect(semana_parser)
    def get(self, uf):
        """Nível de risco dos municípios da UF (código IBGE de 6 dígitos) na semana.

        Na semana da previsão, a 1ª consulta da UF calcula a previsão (alguns segundos).
        """
        uf = uf.upper()
        if uf not in UFS:
            ns.abort(404, f"UF inválida: {uf}.")
        mapa = _mapa()
        semana, tipo = _semana(mapa)
        niveis = mapa.municipios(uf, semana)
        estimados = mapa.municipios_estimados(uf, semana)
        regioes = [{"codigo": m, "nivel": n} for m, n in niveis.items()]
        regioes += [{"codigo": m, "nivel": n, "estimado": True} for m, n in estimados.items()]
        return {
            "semana": semana,
            "tipo": tipo,
            "uf": uf,
            "regioes": sorted(regioes, key=lambda r: r["codigo"]),
        }
