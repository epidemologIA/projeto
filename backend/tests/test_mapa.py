import numpy as np
import pandas as pd
import pytest

from app.mapa import Mapa, niveis_de

SEMANAS = [202640, 202641, 202642]


class PreditorMapaFake:
    """Mínimo que o Mapa usa do inference.Preditor: painel, limiares e _prever_mun."""

    ultima_semana = 202642

    def __init__(self):
        # 250750 (PB, limiar 50): incidência 2, 20, 70 → baixo, atencao, surto
        # 250400 (PB, limiar 10): sempre 0 casos → baixo
        # 261160 (PE, limiar 100): incidência 40 → atencao
        linhas = []
        for i, s in enumerate(SEMANAS):
            linhas += [
                (250750, "PB", s, [2, 20, 70][i], 100_000),
                (250400, "PB", s, 0, 100_000),
                (261160, "PE", s, 40, 100_000),
            ]
        self.p = pd.DataFrame(linhas, columns=["mun6", "uf", "epiweek", "cases_total", "pop"])
        self.thr = {250750: 50.0, 250400: 10.0, 261160: 100.0}

    def _add(self, semana, k):
        return semana + k

    def _prever_mun(self, mun6, semana):
        if mun6 == 250400:
            raise ValueError("sem janela completa")
        casos = {250750: 35.0, 261160: 120.0}[mun6]  # PB 35/50 → alerta; PE 120/100 → surto
        return {1: {"y": float(np.log1p(casos))}}


def test_niveis_de_fronteiras():
    inc = np.array([0, 9.9, 10, 30, 59, 60, 99, 100, 500])
    assert list(niveis_de(inc, np.full(9, 100.0))) == [
        "baixo", "baixo", "estavel", "atencao", "atencao", "alerta", "alerta", "surto", "surto",
    ]  # fmt: skip


def test_niveis_observados_por_semana():
    mapa = Mapa(PreditorMapaFake())
    assert mapa.semanas == SEMANAS
    assert mapa.semana_previsao == 202643
    assert mapa.municipios("PB", 202640) == {250400: "baixo", 250750: "baixo"}
    assert mapa.municipios("PB", 202642)[250750] == "surto"
    assert mapa.municipios("PE", 202641) == {261160: "atencao"}
    # PB na SE 42: (70 + 0) casos / 200 mil = 35/100 mil; limiar médio (50+10)/2 = 30 → surto
    assert mapa.estados(202642) == {"PB": "surto", "PE": "atencao"}


def test_previsao_calculada_por_uf_sob_demanda():
    mapa = Mapa(PreditorMapaFake())
    assert mapa.estados(202643) == {}  # nenhuma UF calculada ainda
    assert mapa.municipios("PB", 202643) == {250750: "alerta"}  # calcula PB (250400 sem janela)
    assert mapa.estados(202643) == {"PB": "alerta"}  # só PB até agora
    assert mapa.info()["previsao"] == {"ufs_calculadas": ["PB"]}
    assert mapa.municipios("PE", 202643) == {261160: "surto"}
    assert mapa.estados(202643) == {"PB": "alerta", "PE": "surto"}


def test_previsao_uf_e_guardada():
    preditor = PreditorMapaFake()
    chamadas = []
    original = preditor._prever_mun
    preditor._prever_mun = lambda m, s: chamadas.append(m) or original(m, s)
    mapa = Mapa(preditor)
    mapa.municipios("PB", 202643)
    mapa.municipios("PB", 202643)
    assert sorted(chamadas) == [250400, 250750]  # uma vez por município, não por pedido


@pytest.fixture
def mapa_client(app):
    app.extensions["preditor"] = PreditorMapaFake()
    return app.test_client()


def test_endpoints_do_mapa(mapa_client):
    info = mapa_client.get("/api/mapa/semanas").json
    assert info["semanas"] == SEMANAS and info["semana_previsao"] == 202643

    r = mapa_client.get("/api/mapa/estados?semana=202641").json
    assert r["tipo"] == "observado"
    assert r["regioes"] == [
        {"codigo": "PB", "nivel": "atencao"},
        {"codigo": "PE", "nivel": "atencao"},
    ]

    r = mapa_client.get("/api/mapa/municipios/pb").json  # padrão: última semana observada
    assert r["semana"] == 202642 and {"codigo": 250750, "nivel": "surto"} in r["regioes"]

    assert mapa_client.get("/api/mapa/estados?semana=201001").status_code == 404
    assert mapa_client.get("/api/mapa/municipios/XX").status_code == 404


def test_endpoint_previsao_por_uf(mapa_client):
    r = mapa_client.get("/api/mapa/estados?semana=202643").json
    assert r["tipo"] == "previsao" and r["regioes"] == []
    r = mapa_client.get("/api/mapa/municipios/PE?semana=202643").json
    com_modelo = [x for x in r["regioes"] if not x.get("estimado")]
    assert r["tipo"] == "previsao" and com_modelo == [{"codigo": 261160, "nivel": "surto"}]
    r = mapa_client.get("/api/mapa/estados?semana=202643").json
    assert r["regioes"] == [{"codigo": "PE", "nivel": "surto"}]


def test_municipios_fora_do_modelo_herdam_nivel_dos_vizinhos():
    # 250100 fica a ~10 km de 250750 e 250400; 250200 está a mais de 100 km de todos
    coord = pd.DataFrame(
        [
            (250750, "PB", -7.12, -34.86),
            (250400, "PB", -7.20, -34.90),
            (261160, "PE", -8.05, -34.90),
            (250100, "PB", -7.15, -34.95),
            (250200, "PB", -6.00, -38.50),
        ],
        columns=["mun6", "uf", "lat", "lon"],
    )
    mapa = Mapa(PreditorMapaFake(), coordenadas=coord)
    # SE 42: vizinhos 250750 (surto=4), 250400 (baixo=0), 261160 (atencao=2) → média 2 → atencao
    assert mapa.municipios_estimados("PB", 202642) == {250100: "atencao"}
    assert 250200 not in mapa.municipios_estimados("PB", 202642)  # longe demais: sem nível
    assert 250100 not in mapa.municipios("PB", 202642)  # só os com modelo


def test_endpoint_marca_estimados(app):
    from app.mapa import Mapa as M

    preditor = PreditorMapaFake()
    coord = pd.DataFrame(
        [(250750, "PB", -7.12, -34.86), (250400, "PB", -7.2, -34.9), (250100, "PB", -7.15, -34.95)],
        columns=["mun6", "uf", "lat", "lon"],
    )
    preditor._mapa_epidemia = M(preditor, coordenadas=coord)
    app.extensions["preditor"] = preditor
    r = app.test_client().get("/api/mapa/municipios/PB?semana=202642").json
    # vizinhos 250750 (surto=4) e 250400 (baixo=0) → média 2 → atencao
    assert {"codigo": 250100, "nivel": "atencao", "estimado": True} in r["regioes"]
