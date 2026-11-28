"""Acesso ao modelo de previsão (ml-train/inference.py) e à tabela de municípios do IBGE."""

from __future__ import annotations

import csv
import importlib
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

from flask import current_app

# código IBGE da UF (2 primeiros dígitos do município) → sigla
UF_POR_CODIGO = {
    11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO",
    21: "MA", 22: "PI", 23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA",
    31: "MG", 32: "ES", 33: "RJ", 35: "SP",
    41: "PR", 42: "SC", 43: "RS",
    50: "MS", 51: "MT", 52: "GO", 53: "DF",
}  # fmt: skip


class ModeloIndisponivelError(Exception):
    """O módulo de inferência ou os arquivos do modelo não puderam ser carregados."""


# shortcut: um Preditor por processo, carregado na 1ª requisição e nunca recarregado (cada worker
# do gunicorn guarda sua cópia na memória); reinicie a API após retreinar o modelo.
_preditores: dict[str, object] = {}


def obter_preditor():
    """Preditor injetado em app.extensions["preditor"] (testes) ou carregado de ML_DIR."""
    if (injetado := current_app.extensions.get("preditor")) is not None:
        return injetado
    ml_dir = current_app.config["ML_DIR"]
    if ml_dir not in _preditores:
        try:
            if ml_dir not in sys.path:
                sys.path.insert(0, ml_dir)
            _preditores[ml_dir] = importlib.import_module("inference").carregar(ml_dir)
        except Exception as exc:  # ImportError, arquivo de modelo ausente, versão incompatível…
            current_app.logger.exception("Falha ao carregar o modelo de %s", ml_dir)
            raise ModeloIndisponivelError(
                f"Modelo de previsão indisponível (ML_DIR={ml_dir}): {exc}"
            ) from exc
    return _preditores[ml_dir]


def normalizar_nome(nome: str) -> str:
    """'São João do Rio do Peixe' → 'sao joao do rio do peixe' (sem acento, pontuação ou caixa)."""
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).strip()


@lru_cache(maxsize=4)
def _municipios(caminho: str) -> list[dict]:
    try:
        with open(caminho, encoding="utf-8") as arq:
            linhas = list(csv.DictReader(arq))
    except OSError as exc:
        raise ModeloIndisponivelError(f"Tabela de municípios não encontrada: {caminho}") from exc
    return [
        {
            "mun6": int(linha["codigo_ibge"]) // 10,
            "nome": linha["nome"],
            "uf": UF_POR_CODIGO[int(linha["codigo_uf"])],
            "_chave": normalizar_nome(linha["nome"]),
        }
        for linha in linhas
    ]


def municipios() -> list[dict]:
    return _municipios(str(Path(current_app.config["ML_DIR"]) / "ref" / "municipios.csv"))


def buscar_municipios(nome: str, uf: str | None = None, limite: int = 50) -> list[dict]:
    """Busca parcial pelo nome (sem acento); nomes exatos vêm primeiro."""
    chave = normalizar_nome(nome)
    achados = [
        m for m in municipios() if chave in m["_chave"] and (not uf or m["uf"] == uf.upper())
    ]
    achados.sort(key=lambda m: (m["_chave"] != chave, m["_chave"]))
    return [{k: v for k, v in m.items() if k != "_chave"} for m in achados[:limite]]


def mun6_de(cidade: str, uf: str) -> int | None:
    """Código IBGE de 6 dígitos pelo nome exato (normalizado) da cidade e a UF."""
    chave = normalizar_nome(cidade)
    for m in municipios():
        if m["_chave"] == chave and m["uf"] == uf.upper():
            return m["mun6"]
    return None
