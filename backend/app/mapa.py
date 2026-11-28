"""Níveis de risco para o mapa: semanas passadas (dados observados) e a próxima semana (modelo).

O nível compara a incidência (casos por 100 mil hab.) com o limiar de surto que o modelo
calculou para cada município (`thresholds` do manifest: média + 2 desvios da incidência
histórica, mínimo 10/100 mil). Nos estados, soma-se casos e população dos municípios e o limiar
é a média dos limiares municipais ponderada pela população.

| nível    | incidência              |
|----------|-------------------------|
| surto    | ≥ 100% do limiar        |
| alerta   | ≥ 60% do limiar         |
| atencao  | ≥ 30% do limiar         |
| estavel  | ≥ 10% do limiar         |
| baixo    | < 10% do limiar         |

- Semanas passadas: incidência observada (casos finais do SINAN no painel do modelo).
- Próxima semana: incidência prevista pelo XGBoost para +1 semana (`_prever_mun`).

A previsão de todos os municípios leva alguns minutos; ela roda numa thread em segundo plano
e o endpoint informa o progresso enquanto isso.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

NIVEIS = ("baixo", "estavel", "atencao", "alerta", "surto")
FRACOES_LIMIAR = (0.1, 0.3, 0.6, 1.0)  # fronteiras entre os níveis, em fração do limiar de surto
SEMANAS_PASSADAS = 52


def niveis_de(incidencia: np.ndarray, limiar: np.ndarray) -> np.ndarray:
    """Vetorizado: incidência e limiar (mesmo formato) → array de nomes de nível."""
    razao = np.asarray(incidencia, float) / np.asarray(limiar, float)
    idx = np.searchsorted(FRACOES_LIMIAR, razao, side="right")
    return np.asarray(NIVEIS, dtype=object)[idx]


@dataclass
class Previsao:
    """Estado do cálculo da próxima semana (preenchido pela thread)."""

    total: int = 0
    feitos: int = 0
    pronta: bool = False
    erro: str | None = None
    municipios: dict[int, str] = field(default_factory=dict)
    estados: dict[str, str] = field(default_factory=dict)


class Mapa:
    def __init__(self, preditor, semanas_passadas: int = SEMANAS_PASSADAS):
        self._preditor = preditor
        ult = int(preditor.ultima_semana)
        p = preditor.p
        semanas = sorted(int(s) for s in p.epiweek.unique() if s <= ult)[-semanas_passadas:]
        self.semanas = semanas
        self.ultima_observada = ult
        self.semana_previsao = int(preditor._add(ult, 1))

        limiar = pd.Series({int(k): float(v) for k, v in preditor.thr.items()}, name="limiar")
        d = p.loc[p.epiweek.isin(semanas), ["mun6", "uf", "epiweek", "cases_total", "pop"]].copy()
        d["limiar"] = d.mun6.map(limiar)
        d = d.dropna(subset=["limiar"])
        d = d[d["pop"] > 0]
        self._uf_de = d.groupby("mun6").uf.first().astype(str).to_dict()
        self._pop = d.groupby("mun6")["pop"].last().astype(float).to_dict()
        self._limiar = limiar

        d["nivel"] = niveis_de(d.cases_total / d["pop"] * 1e5, d.limiar)
        self._mun = {
            int(s): dict(zip(g.mun6.astype(int), g.nivel)) for s, g in d.groupby("epiweek")
        }

        d["lim_pop"] = d.limiar * d["pop"]
        e = d.groupby(["epiweek", "uf"])[["cases_total", "pop", "lim_pop"]].sum()
        e["nivel"] = niveis_de(e.cases_total / e["pop"] * 1e5, e.lim_pop / e["pop"])
        self._uf: dict[int, dict[str, str]] = {}
        for (s, uf), nivel in e.nivel.items():
            self._uf.setdefault(int(s), {})[str(uf)] = nivel

        self.previsao = Previsao(total=len(self._uf_de))
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._pid: int | None = None  # processo dono da thread (gunicorn --preload faz fork)

    # ------------------------------------------------------------------ previsão
    def iniciar_previsao(self) -> None:
        """Dispara (uma vez por processo) o cálculo da próxima semana em segundo plano.

        Threads não sobrevivem ao fork: se o objeto veio do processo-mestre do gunicorn
        (--preload), a thread é criada de novo no worker.
        """
        with self._lock:
            if self._thread is None or self._pid != os.getpid():
                self.previsao = Previsao(total=len(self._uf_de))
                self._pid = os.getpid()
                self._thread = threading.Thread(
                    target=self._calcular_previsao, name="mapa-previsao", daemon=True
                )
                self._thread.start()

    def _calcular_previsao(self) -> None:
        prev = self.previsao
        casos: dict[int, float] = {}
        try:
            for mun6 in self._uf_de:
                try:
                    r = self._preditor._prever_mun(mun6, self.ultima_observada)
                    casos[mun6] = float(np.expm1(r[1]["y"]))  # horizonte 1 = próxima semana
                except (ValueError, KeyError):
                    pass  # sem janela completa: o município fica sem previsão
                prev.feitos += 1
            muns = np.array(list(casos), dtype=np.int64)
            c = np.array([casos[m] for m in muns])
            pop = np.array([self._pop[m] for m in muns])
            lim = np.array([self._limiar[m] for m in muns])
            prev.municipios = dict(zip(muns.tolist(), niveis_de(c / pop * 1e5, lim)))

            df = pd.DataFrame({"uf": [self._uf_de[m] for m in muns], "c": c, "pop": pop})
            df["lim_pop"] = lim * pop
            e = df.groupby("uf")[["c", "pop", "lim_pop"]].sum()
            prev.estados = dict(
                zip(e.index.astype(str), niveis_de(e.c / e["pop"] * 1e5, e.lim_pop / e["pop"]))
            )
            prev.pronta = True
        except Exception as exc:  # noqa: BLE001 — a thread não pode morrer calada
            prev.erro = str(exc)

    # ---------------------------------------------------------------- consultas
    def info(self) -> dict:
        prev = self.previsao
        return {
            "semanas": self.semanas,
            "ultima_observada": self.ultima_observada,
            "semana_previsao": self.semana_previsao,
            "previsao": {
                "pronta": prev.pronta,
                "progresso": round(prev.feitos / prev.total, 3) if prev.total else 1.0,
                "erro": prev.erro,
            },
            "niveis": list(NIVEIS),
        }

    def estados(self, semana: int) -> dict[str, str] | None:
        if semana == self.semana_previsao:
            return self.previsao.estados if self.previsao.pronta else None
        return self._uf.get(semana, {})

    def municipios(self, uf: str, semana: int) -> dict[int, str] | None:
        if semana == self.semana_previsao:
            if not self.previsao.pronta:
                return None
            fonte = self.previsao.municipios
        else:
            fonte = self._mun.get(semana, {})
        return {m: n for m, n in fonte.items() if self._uf_de.get(m) == uf}


_lock_mapas = threading.Lock()


def obter_mapa(preditor, iniciar_previsao: bool = True) -> Mapa:
    """O Mapa do preditor (guardado no próprio objeto), criado na 1ª chamada.

    Por padrão também dispara o cálculo da previsão da próxima semana.
    """
    with _lock_mapas:
        mapa = getattr(preditor, "_mapa_epidemia", None)
        if mapa is None:
            mapa = Mapa(preditor)
            preditor._mapa_epidemia = mapa
    if iniciar_previsao:
        mapa.iniciar_previsao()
    return mapa
