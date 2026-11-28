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
- Municípios fora do modelo (sem histórico suficiente): recebem a média dos níveis dos até 3
  municípios com modelo mais próximos, num raio de 100 km, marcados como "estimado".

A previsão é calculada por estado, só quando o estado é pedido (alguns segundos), e fica
guardada; a visão nacional mostra a previsão dos estados já calculados.
"""

from __future__ import annotations

import threading
from pathlib import Path

import numpy as np
import pandas as pd
from flask import current_app, has_app_context

NIVEIS = ("baixo", "estavel", "atencao", "alerta", "surto")
FRACOES_LIMIAR = (0.1, 0.3, 0.6, 1.0)  # fronteiras entre os níveis, em fração do limiar de surto
SEMANAS_PASSADAS = 52
VIZINHOS_K = 3
VIZINHOS_RAIO_KM = 100.0


def niveis_de(incidencia: np.ndarray, limiar: np.ndarray) -> np.ndarray:
    """Vetorizado: incidência e limiar (mesmo formato) → array de nomes de nível."""
    razao = np.asarray(incidencia, float) / np.asarray(limiar, float)
    idx = np.searchsorted(FRACOES_LIMIAR, razao, side="right")
    return np.asarray(NIVEIS, dtype=object)[idx]


class Mapa:
    def __init__(
        self,
        preditor,
        semanas_passadas: int = SEMANAS_PASSADAS,
        coordenadas: pd.DataFrame | None = None,
    ):
        """`coordenadas`: todos os municípios (mun6, uf, lat, lon), para estimar os que
        estão fora do modelo pelos vizinhos; sem ela, esses ficam sem nível."""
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

        self._vizinhos, self._uf_estimado = self._calcular_vizinhos(coordenadas)

        # previsão da próxima semana, por UF, calculada sob demanda
        self._prev_mun: dict[str, dict[int, str]] = {}
        self._prev_uf: dict[str, str] = {}
        self._locks_uf: dict[str, threading.Lock] = {}
        self._lock = threading.Lock()

    def _calcular_vizinhos(self, coord: pd.DataFrame | None):
        """Para cada município fora do modelo: os até K com modelo mais próximos (≤ raio)."""
        if coord is None or coord.empty:
            return {}, {}
        coord = coord.drop_duplicates("mun6").set_index("mun6")
        com = [m for m in self._uf_de if m in coord.index]
        sem = coord.index.difference(pd.Index(list(self._uf_de))).tolist()
        if not com or not sem:
            return {}, {}
        la1, lo1 = np.radians(coord.loc[sem, ["lat", "lon"]].to_numpy(float)).T
        la2, lo2 = np.radians(coord.loc[com, ["lat", "lon"]].to_numpy(float)).T
        # haversine (km), matriz sem × com
        a = (
            np.sin((la2[None] - la1[:, None]) / 2) ** 2
            + np.cos(la1)[:, None] * np.cos(la2)[None] * np.sin((lo2[None] - lo1[:, None]) / 2) ** 2
        )
        dist = 2 * 6371.0 * np.arcsin(np.sqrt(a))
        perto = np.argsort(dist, axis=1)[:, :VIZINHOS_K]
        com_arr = np.array(com)
        vizinhos, uf_de = {}, {}
        for i, m in enumerate(sem):
            idx = [j for j in perto[i] if dist[i, j] <= VIZINHOS_RAIO_KM]
            if idx:
                vizinhos[int(m)] = com_arr[idx].tolist()
                uf_de[int(m)] = str(coord.at[m, "uf"])
        return vizinhos, uf_de

    def _estimar(self, uf: str, fonte: dict[int, str]) -> dict[int, str]:
        """Nível dos municípios da UF fora do modelo = média (arredondada) dos vizinhos."""
        ordem = {n: i for i, n in enumerate(NIVEIS)}
        out = {}
        for m, viz in self._vizinhos.items():
            if self._uf_estimado[m] != uf:
                continue
            vals = [ordem[fonte[v]] for v in viz if v in fonte]
            if vals:
                out[m] = NIVEIS[int(np.floor(np.mean(vals) + 0.5))]
        return out

    # ------------------------------------------------------------------ previsão
    def ufs_com_modelo(self) -> list[str]:
        return sorted(set(self._uf_de.values()))

    def previsao_uf(self, uf: str) -> dict[int, str]:
        """Níveis previstos (próxima semana) dos municípios da UF; calcula na 1ª vez e guarda."""
        if uf in self._prev_mun:
            return self._prev_mun[uf]
        with self._lock:
            trava = self._locks_uf.setdefault(uf, threading.Lock())
        with trava:  # dois pedidos simultâneos da mesma UF calculam uma vez só
            if uf not in self._prev_mun:
                self._calcular_previsao_uf(uf)
        return self._prev_mun[uf]

    def _calcular_previsao_uf(self, uf: str) -> None:
        casos: dict[int, float] = {}
        for mun6, u in self._uf_de.items():
            if u != uf:
                continue
            try:
                r = self._preditor._prever_mun(mun6, self.ultima_observada)
                casos[mun6] = float(np.expm1(r[1]["y"]))  # horizonte 1 = próxima semana
            except (ValueError, KeyError):
                pass  # sem janela completa: o município fica sem previsão
        if not casos:
            self._prev_mun[uf] = {}
            return
        muns = list(casos)
        c = np.array([casos[m] for m in muns])
        pop = np.array([self._pop[m] for m in muns])
        lim = np.array([self._limiar[m] for m in muns])
        self._prev_uf[uf] = str(
            niveis_de([c.sum() / pop.sum() * 1e5], [(lim * pop).sum() / pop.sum()])[0]
        )
        self._prev_mun[uf] = dict(zip(muns, niveis_de(c / pop * 1e5, lim)))

    # ---------------------------------------------------------------- consultas
    def info(self) -> dict:
        return {
            "semanas": self.semanas,
            "ultima_observada": self.ultima_observada,
            "semana_previsao": self.semana_previsao,
            "previsao": {"ufs_calculadas": sorted(self._prev_mun)},
            "niveis": list(NIVEIS),
        }

    def estados(self, semana: int) -> dict[str, str]:
        """Níveis das UFs; na semana da previsão, só as UFs já calculadas."""
        if semana == self.semana_previsao:
            return dict(self._prev_uf)
        return self._uf.get(semana, {})

    def _fonte(self, uf: str, semana: int) -> dict[int, str]:
        if semana == self.semana_previsao:
            return self.previsao_uf(uf)
        return self._mun.get(semana, {})

    def municipios(self, uf: str, semana: int) -> dict[int, str]:
        """Níveis dos municípios da UF com modelo (na previsão, calcula a UF se preciso)."""
        fonte = self._fonte(uf, semana)
        return {m: n for m, n in fonte.items() if self._uf_de.get(m) == uf}

    def municipios_estimados(self, uf: str, semana: int) -> dict[int, str]:
        """Níveis estimados pela vizinhança para os municípios da UF fora do modelo."""
        fonte = self._fonte(uf, semana)
        if semana == self.semana_previsao:
            # vizinhos podem ser de UFs vizinhas: usa as previsões já calculadas de todas
            fonte = {m: n for prev in self._prev_mun.values() for m, n in prev.items()}
        return self._estimar(uf, fonte) if fonte else {}


_lock_mapas = threading.Lock()


def coordenadas_municipios(ml_dir: str | Path) -> pd.DataFrame | None:
    """Todos os municípios do IBGE com coordenadas, de ML_DIR/ref/municipios.csv."""
    from .previsoes import UF_POR_CODIGO

    caminho = Path(ml_dir) / "ref" / "municipios.csv"
    if not caminho.exists():
        return None
    m = pd.read_csv(caminho)
    return pd.DataFrame(
        {
            "mun6": m.codigo_ibge // 10,
            "uf": m.codigo_uf.map(UF_POR_CODIGO),
            "lat": m.latitude,
            "lon": m.longitude,
        }
    ).dropna()


def obter_mapa(preditor) -> Mapa:
    """O Mapa do preditor (guardado no próprio objeto), criado na 1ª chamada."""
    with _lock_mapas:
        mapa = getattr(preditor, "_mapa_epidemia", None)
        if mapa is None:
            coord = None
            if has_app_context():
                coord = coordenadas_municipios(current_app.config["ML_DIR"])
            mapa = Mapa(preditor, coordenadas=coord)
            preditor._mapa_epidemia = mapa
    return mapa
