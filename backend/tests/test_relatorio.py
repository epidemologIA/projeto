import copy
import json
from pathlib import Path

import pytest

from app.relatorios import montar_contexto, renderizar_tex
from app.relatorios.gerador import escapar

EXEMPLO = json.loads(
    (Path(__file__).parents[1] / "app" / "relatorios" / "exemplo.json").read_text(encoding="utf-8")
)


def test_renderiza_exemplo_completo():
    tex = renderizar_tex(EXEMPLO)
    assert tex.startswith("%%")
    assert r"\begin{document}" in tex and r"\end{document}" in tex
    assert r"Drogaria São José \& Filhos" in tex  # escapado
    assert "11.222.333/0001-81" in tex  # CNPJ formatado
    assert r"\VAR{" not in tex and r"\BLOCK{" not in tex  # nada sobrou sem renderizar
    assert "SE 49" in tex and "SE 52" in tex


def test_escapa_caracteres_especiais():
    assert escapar("50% & R$ 10_00 #1 {x}") == r"50\% \& R\$ 10\_00 \#1 \{x\}"


def test_kpis_calculados():
    ctx = montar_contexto(EXEMPLO)
    assert ctx["kpi"]["pico_semana"] == 51
    assert ctx["kpi"]["confianca"] == 82
    assert ctx["manchete"].startswith("Alerta: a previsão indica aumento de")


def test_secoes_opcionais_somem_sem_dados():
    dados = copy.deepcopy(EXEMPLO)
    for chave in ("buscas", "vendas", "historico"):
        dados[chave] = []
    dados["clima"] = None
    tex = renderizar_tex(dados)
    assert "Google Trends}" not in tex
    assert "Condições meteorológicas" not in tex


def test_dados_invalidos_sao_rejeitados():
    from marshmallow import ValidationError

    dados = copy.deepcopy(EXEMPLO)
    dados["nivel_alerta"] = "catastrofico"
    with pytest.raises(ValidationError):
        montar_contexto(dados)
