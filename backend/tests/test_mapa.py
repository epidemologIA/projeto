import time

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


def esperar(mapa, limite=5.0):
    inicio = time.time()
    while not mapa.previsao.pronta and time.time() - inicio < limite:
        time.sleep(0.01)
    assert mapa.previsao.pronta, mapa.previsao.erro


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


def test_previsao_proxima_semana():
    mapa = Mapa(PreditorMapaFake())
    assert mapa.estados(202643) is None  # ainda não calculada
    mapa.iniciar_previsao()
    esperar(mapa)
    assert mapa.municipios("PB", 202643) == {250750: "alerta"}  # 250400 sem previsão
    assert mapa.municipios("PE", 202643) == {261160: "surto"}
    assert mapa.estados(202643) == {"PB": "alerta", "PE": "surto"}
    assert mapa.info()["previsao"] == {"pronta": True, "progresso": 1.0, "erro": None}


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


def test_endpoint_previsao_em_calculo_e_pronta(mapa_client):
    from app.mapa import obter_mapa

    r = mapa_client.get("/api/mapa/estados?semana=202643")
    assert r.status_code in (200, 202)  # 202 enquanto a thread calcula
    mapa = obter_mapa(mapa_client.application.extensions["preditor"], iniciar_previsao=False)
    esperar(mapa)
    r = mapa_client.get("/api/mapa/estados?semana=202643").json
    assert r["tipo"] == "previsao"
    assert r["regioes"] == [{"codigo": "PB", "nivel": "alerta"}, {"codigo": "PE", "nivel": "surto"}]
