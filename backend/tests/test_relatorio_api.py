import json
from pathlib import Path

import pytest

from app.relatorios import gerador, renderizar_tex
from app.relatorios.montagem import nivel_alerta, nivel_por_variacao
from app.relatorios.schemas import RelatorioFarmaciaSchema
from tests.test_crud import FARMACIA

EXEMPLO = json.loads(
    (Path(__file__).parents[1] / "app" / "relatorios" / "exemplo.json").read_text(encoding="utf-8")
)


@pytest.fixture
def farmacia(ml_client):
    assert ml_client.post("/api/farmacias", json=FARMACIA).status_code == 201
    return FARMACIA


def test_relatorio_json_da_farmacia(ml_client, farmacia):
    r = ml_client.get("/api/relatorios/farmacias/11.222.333/0001-81")
    assert r.status_code == 200, r.json
    d = r.json
    RelatorioFarmaciaSchema().load(d)  # válido pelo contrato do PDF
    assert d["buscas"] == []
    assert (d["semana"], d["ano"]) == (47, 2026)
    assert [p["semana"] for p in d["previsao"]] == [48, 49, 50, 51]
    assert d["nivel_alerta"] == "atencao"  # prob 0,12 entre os limiares atencao e alerta
    assert [x["nivel"] for x in d["doencas"]] == ["alerta", "atencao", "baixo"]
    assert d["vendas"][0] == {
        "categoria": "Antimicrobianos (controlados)",
        "variacao_semana": 12.0,
        "variacao_ano": None,
    }
    assert {x["prioridade"] for x in d["recomendacoes"]} == {"alta"}
    assert "não de dados de venda" in d["resumo"]
    assert "Campina Grande/PB" in d["resumo"]
    renderizar_tex(d)  # o template aceita os dados reais (variação None nas vendas)


def test_relatorio_farmacia_inexistente_ou_sem_municipio(ml_client):
    assert ml_client.get("/api/relatorios/farmacias/11222333000181").status_code == 404
    outra = {**FARMACIA, "cidade": "Cidade Inventada"}
    assert ml_client.post("/api/farmacias", json=outra).status_code == 201
    r = ml_client.get("/api/relatorios/farmacias/11222333000181")
    assert r.status_code == 404
    assert "IBGE" in r.json["message"]


def test_relatorio_pdf(ml_client, farmacia, monkeypatch):
    monkeypatch.setattr(gerador, "_motor_disponivel", lambda: "nenhum")  # força o erro do motor
    r = ml_client.get("/api/relatorios/farmacias/11222333000181.pdf")
    assert r.status_code == 503
    assert "PDF" in r.json["message"]

    chamadas = []
    monkeypatch.setattr(
        "app.api.relatorios.compilar_pdf", lambda tex: chamadas.append(tex) or b"%PDF-1.7 fake"
    )
    r = ml_client.get("/api/relatorios/farmacias/11222333000181?formato=pdf")
    assert r.status_code == 200
    assert r.mimetype == "application/pdf" and r.data.startswith(b"%PDF")
    assert r"\begin{document}" in chamadas[0]


def test_post_pdf_valida_e_gera(client, monkeypatch):
    monkeypatch.setattr("app.api.relatorios.compilar_pdf", lambda tex: b"%PDF-1.7 fake")
    assert client.post("/api/relatorios/pdf", json={"semana": 1}).status_code == 400
    r = client.post("/api/relatorios/pdf", json=EXEMPLO)
    assert r.status_code == 200 and r.mimetype == "application/pdf"


def test_regras_de_nivel():
    assert nivel_alerta(0.7, 0) == "surto"
    assert nivel_alerta(0.5, 0) == "alerta"
    assert nivel_alerta(0.3, 0) == "atencao"
    assert nivel_alerta(0.1, 0) == "estavel"
    assert nivel_alerta(None, -30) == "baixo"
    limiares = {"atencao": 0.08, "alerta": 0.2, "surto": 0.4}  # vindos do modelo
    assert nivel_alerta(0.11, 0, limiares) == "atencao"
    assert nivel_alerta(0.25, 0, limiares) == "alerta"
    assert nivel_alerta(0.05, 0, limiares) == "estavel"
    assert nivel_por_variacao(150) == "surto" and nivel_por_variacao(0) == "estavel"


def test_template_com_serie_zerada_e_secoes_vazias():
    dados = {**EXEMPLO, "buscas": [], "vendas": [], "clima": None, "recomendacoes": []}
    dados["serie"] = [{**p, "valor": 0, "media": 0} for p in EXEMPLO["serie"]]
    dados["previsao"] = [
        {**p, "valor": 0, "inferior": 0, "superior": 0, "media": 0} for p in EXEMPLO["previsao"]
    ]
    tex = renderizar_tex(dados)
    assert "Google Trends" not in tex
    assert "Vendas de medicamentos" not in tex
    assert "Condições meteorológicas" not in tex
