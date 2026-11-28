import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


MUNICIPIOS_CSV = """codigo_ibge,nome,latitude,longitude,capital,codigo_uf,siafi_id,ddd,fuso_horario
2504009,Campina Grande,-7.2,-35.9,0,25,2105,83,America/Sao_Paulo
2507507,João Pessoa,-7.1,-34.8,1,25,2051,83,America/Sao_Paulo
2611606,Recife,-8.0,-34.9,1,26,2531,81,America/Sao_Paulo
"""


def previsao_fake(nivel="mun", codigo=250400, semana=202647) -> dict:
    """Saída de Preditor.prever() no formato do contrato do ml-train/inference.py."""
    serie = [
        {"semana": semana - 11 + i, "casos": 10 + i, "incidencia": 20.0 + 2 * i, "media": 20.0}
        for i in range(12)
    ]
    previsao = [
        {
            "semana": semana + h,
            "horizonte": h,
            "incidencia": 42.0 + 3 * h,
            "inferior": 35.0 + 2 * h,
            "superior": 50.0 + 4 * h,
            "media": 21.0,
        }
        for h in range(1, 5)
    ]
    return {
        "nivel": nivel,
        "codigo": codigo,
        "nome": "Campina Grande",
        "uf": "PB",
        "populacao": 419379,
        "semana": semana,
        "serie": serie,
        "previsao": previsao,
        "prob_surto": 0.12,
        "limiar_surto": 40.0,
        "limiares_alerta": {"atencao": 0.08, "alerta": 0.2, "surto": 0.4},
        "confianca": 0.8,
        "doencas": [
            {"nome": "Dengue", "casos_4sem": 120, "variacao": 85.0},
            {"nome": "Chikungunya", "casos_4sem": 12, "variacao": 25.0},
            {"nome": "Zika", "casos_4sem": 1, "variacao": -40.0},
        ],
        "clima": {
            "temperatura_media": 27.5,
            "temperatura_normal": 26.8,
            "chuva_mm": 80.0,
            "chuva_normal_mm": 60.0,
            "umidade": 78.0,
            "umidade_normal": 75.0,
        },
        "vendas": [
            {
                "categoria": "antimicrob",
                "variacao_mes": 12.0,
                "variacao_ano": None,
                "referencia": "",
            },
            {
                "categoria": "tramadol_codeina",
                "variacao_mes": -3.0,
                "variacao_ano": 8.0,
                "referencia": "",
            },
        ],
        "historico": [
            {"ano": 2024, "casos": 300, "variacao": 20.0},
            {"ano": 2025, "casos": 180, "variacao": -15.0},
            {"ano": 2026, "casos": 410, "variacao": 60.0},
        ],
        "modelo": {"nome": "fake"},
    }


class FakePreditor:
    """Substitui o inference.Preditor nos testes (não precisa dos arquivos do ml-train)."""

    ultima_semana = 202647

    def prever(self, nivel, codigo, semana=None):
        if codigo in (999999, "XX"):
            raise KeyError(codigo)
        if codigo == 111111:
            raise ValueError("menos de 12 semanas de histórico")
        return previsao_fake(nivel, codigo, semana or self.ultima_semana)


@pytest.fixture
def ml_app(app, tmp_path):
    """App com o FakePreditor injetado e uma tabela de municípios mínima."""
    (tmp_path / "ref").mkdir()
    (tmp_path / "ref" / "municipios.csv").write_text(MUNICIPIOS_CSV, encoding="utf-8")
    app.config["ML_DIR"] = str(tmp_path)
    app.extensions["preditor"] = FakePreditor()
    return app


@pytest.fixture
def ml_client(ml_app):
    return ml_app.test_client()
