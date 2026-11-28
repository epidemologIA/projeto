"""Converte a saída de Preditor.prever() no JSON do relatório da farmácia (RelatorioFarmaciaSchema).

Só usa o que o modelo entrega: casos (SINAN), clima e vendas de medicamentos controlados (SNGPC).
Não temos Google Trends nem vendas de medicamentos isentos de prescrição, então `buscas` fica vazio
e as recomendações de estoque são estimadas a partir da previsão de casos.
"""

from __future__ import annotations

from datetime import date

# Nível de alerta pela probabilidade de surto (prob_surto). Os limiares vêm do modelo
# (prever()["limiares_alerta"], escolhidos na validação: o XGB dá probabilidades baixas).
# shortcut: estes valores fixos só valem para modelos antigos sem limiares_alerta; remover
# quando todos os modelos publicados trouxerem a chave.
LIMIARES_PADRAO = {"surto": 0.7, "alerta": 0.5, "atencao": 0.3}
# Nível pela variação (%) vs. média histórica, usado nas doenças (que não têm prob_surto).
VARIACAO_SURTO = 100.0
VARIACAO_ALERTA = 50.0
VARIACAO_ATENCAO = 20.0
# Abaixo disto (%) da média histórica o nível é "baixo"; entre isto e a atenção, "estável".
VARIACAO_BAIXO = -10.0

# Recomendações: prioridade pela variação prevista de casos no pico.
RECOMENDACAO_ALTA = 50.0
RECOMENDACAO_MEDIA = 20.0
PRODUTOS = (
    "Paracetamol 500/750 mg",
    "Dipirona 500 mg / gotas",
    "Soro de reidratação oral",
    "Repelentes (icaridina, DEET)",
)
SUGESTOES = {
    "alta": "Reforçar o estoque para as próximas semanas",
    "media": "Aumentar um pouco o pedido e acompanhar a evolução",
    "baixa": "Manter o pedido habitual",
}

# Classes do SNGPC (só medicamentos controlados) → rótulo no relatório.
CATEGORIAS_SNGPC = {
    "total": "Medicamentos controlados (total)",
    "antimicrob": "Antimicrobianos (controlados)",
    "antimicrob_child": "Antimicrobianos para menores de 12 anos (controlados)",
    "antimicrob_nodent": "Antimicrobianos, exceto odontologia (controlados)",
    "oral_liquid_child": "Antimicrobianos em suspensão oral (controlados)",
    "azitromicina": "Azitromicina (controlado)",
    "amoxicilina": "Amoxicilina (controlado)",
    "cefalexina": "Cefalexina (controlado)",
    "tramadol": "Tramadol (controlado)",
    "codeina": "Codeína (controlado)",
    "tramadol_codeina": "Tramadol/codeína (controlados)",
}


def nivel_por_variacao(variacao: float) -> str:
    if variacao >= VARIACAO_SURTO:
        return "surto"
    if variacao >= VARIACAO_ALERTA:
        return "alerta"
    if variacao >= VARIACAO_ATENCAO:
        return "atencao"
    return "baixo" if variacao <= VARIACAO_BAIXO else "estavel"


def nivel_alerta(prob_surto: float | None, variacao: float, limiares: dict | None = None) -> str:
    prob = prob_surto or 0.0
    limiares = limiares or LIMIARES_PADRAO
    for nivel in ("surto", "alerta", "atencao"):
        if prob >= limiares[nivel]:
            return nivel
    return "baixo" if variacao <= VARIACAO_BAIXO else "estavel"


def _variacao(valor: float, media: float | None) -> float:
    return (valor - media) / media * 100 if media else 0.0


def _categoria(nome: str) -> str:
    chave = nome.lower().removeprefix("drug_")
    return CATEGORIAS_SNGPC.get(chave, f"{nome} (controlados, SNGPC)")


def _recomendacoes(variacao: float) -> list[dict]:
    if variacao >= RECOMENDACAO_ALTA:
        prioridade = "alta"
    elif variacao >= RECOMENDACAO_MEDIA:
        prioridade = "media"
    else:
        prioridade = "baixa"
    return [
        {
            "produto": produto,
            "variacao_demanda": round(variacao, 1),
            "sugestao": SUGESTOES[prioridade],
            "prioridade": prioridade,
        }
        for produto in PRODUTOS
    ]


def _resumo(cidade: str, uf: str, pico: dict, variacao: float, prob: float | None) -> str:
    if variacao >= 5:
        tendencia = f"{round(variacao)}% acima da média histórica"
    elif variacao <= -5:
        tendencia = f"{abs(round(variacao))}% abaixo da média histórica"
    else:
        tendencia = "próxima da média histórica"
    texto = (
        f"O modelo prevê incidência de {pico['incidencia']:.1f} casos por 100 mil habitantes "
        f"em {cidade}/{uf} na SE {pico['semana'] % 100}, {tendencia}"
    )
    if prob is not None:
        texto += f", com probabilidade de surto de {round(prob * 100)}%"
    return (
        texto + ". Os valores são estimativas do modelo. As recomendações de estoque são "
        "estimadas a partir da previsão de casos, não de dados de venda."
    )


def montar_relatorio(farmacia, previsao: dict, hoje: date | None = None) -> dict:
    """Monta o dicionário no formato de exemplo.json (ainda não validado)."""
    semana = previsao["semana"]
    pontos = previsao["previsao"]
    pico = max(pontos, key=lambda p: p["incidencia"]) if pontos else None
    variacao = _variacao(pico["incidencia"], pico["media"]) if pico else 0.0
    prob = previsao.get("prob_surto")
    clima = previsao.get("clima")
    if clima and any(v is None for v in clima.values()):
        clima = None  # clima incompleto: a seção é omitida

    return {
        "farmacia": {
            "nome": farmacia.nome,
            "cnpj": farmacia.cnpj,
            "cidade": farmacia.cidade,
            "estado": farmacia.estado,
        },
        "macro_regiao": farmacia.macro_regiao,
        "semana": semana % 100,
        "ano": semana // 100,
        "emitido_em": (hoje or date.today()).isoformat(),
        "doenca_principal": "Arboviroses",
        "nivel_alerta": nivel_alerta(prob, variacao, previsao.get("limiares_alerta")),
        "confianca": previsao["confianca"],
        "resumo": _resumo(farmacia.cidade, farmacia.estado, pico, variacao, prob) if pico else "",
        "serie": [
            {"semana": p["semana"] % 100, "valor": p["incidencia"], "media": p["media"]}
            for p in previsao["serie"]
        ],
        "previsao": [
            {
                "semana": p["semana"] % 100,
                "valor": p["incidencia"],
                "inferior": p["inferior"],
                "superior": p["superior"],
                "media": p["media"],
            }
            for p in pontos
        ],
        "doencas": [
            {
                "nome": d["nome"],
                "variacao": d["variacao"],
                "nivel": nivel_por_variacao(d["variacao"]),
            }
            for d in previsao.get("doencas") or []
            if d.get("variacao") is not None
        ],
        "buscas": [],  # sem Google Trends: nunca inventar
        "vendas": [
            {
                "categoria": _categoria(v["categoria"]),
                "variacao_semana": v.get("variacao_mes"),
                "variacao_ano": v.get("variacao_ano"),
            }
            for v in previsao.get("vendas") or []
            if v.get("variacao_mes") is not None or v.get("variacao_ano") is not None
        ],
        "clima": clima,
        "historico": previsao.get("historico") or [],
        "recomendacoes": _recomendacoes(variacao) if pico else [],
    }
