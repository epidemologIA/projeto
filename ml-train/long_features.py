"""Features do horizonte longo (26/52 semanas), compartilhadas pelo `05_long_horizon.ipynb` e
pelo `inference.py` (só pandas/numpy).

Entrada em t: as últimas 52 semanas em 13 blocos de 4 semanas (bloco 0 = t-3..t). Casos dos
blocos 0 e 1 (últimas 8 semanas) usam o nowcast `known_d{k}` (semana t-k conhecida em t); os
mais antigos, a contagem final. Clima por bloco, contexto, incidência dos vizinhos no último
bloco e dois indicadores baratos de imunidade (semanas desde o último surto e incidência
máxima nas últimas 52 semanas).
"""
import numpy as np
import pandas as pd

N_BLOCKS, BLOCK, NOWCAST = 13, 4, 8
CASES = {"tot": ("known", "cases_total"), "dengue": ("dengue", "dengue"),
         "chik": ("chik", "chik"), "zika": ("zika", "zika")}
WX = {"precip_mm": "sum", "temp_mean": "mean", "dewpoint_mean": "mean", "rh_mean": "mean"}
CAP_WEEKS = 520  # "nunca teve surto" vira 10 anos


def add_outbreak(p, thr, min_inc=10.0, min_cases=5):
    """incidence e outbreak (incidência > limiar do município e ≥ min_cases casos)."""
    p["incidence"] = p["cases_total"] / p["pop"] * 1e5
    t = p["mun6"].map(thr).fillna(min_inc)
    p["outbreak"] = ((p["incidence"] > t) & (p["cases_total"] >= min_cases)).astype(float)
    return p


def feature_names():
    names = [f"{c}_b{b}" for c in [*CASES, "inc"] for b in range(N_BLOCKS)]
    names += [f"{w}_b{b}" for w in WX for b in range(N_BLOCKS)]
    return names + ["woy_sin", "woy_cos", "log_pop"] + [f"reg_{r}" for r in range(1, 6)] + [
        "nb_inc_b0", "weeks_since_outbreak", "max_inc_52"]


def features(p):
    """p: linhas de um ou mais municípios, ordenadas por (mun6, epiweek), semanas contínuas,
    com colunas known_d*/dengue_d*/..., nb_d*, nb_pop, pop, clima e outbreak.
    Devolve DataFrame float32 (mesmo índice de p) com `feature_names()`."""
    key = p["mun6"]

    def sh(s, k):
        return s.groupby(key).shift(k)

    def roll(s, how, n=BLOCK):
        r = s.groupby(key).rolling(n, min_periods=n)
        return (r.sum() if how == "sum" else r.mean() if how == "mean" else r.max()).droplevel(0)

    out = {}
    blk = {}
    for name, (kp, fin) in CASES.items():
        b0 = sum(sh(p[f"{kp}_d{k}"], k) for k in range(BLOCK))
        b1 = sum(sh(p[f"{kp}_d{k}"], k) for k in range(BLOCK, NOWCAST))
        r = roll(p[fin].astype(float), "sum")
        blk[name] = [b0, b1] + [sh(r, BLOCK * b) for b in range(2, N_BLOCKS)]
        for b, v in enumerate(blk[name]):
            out[f"{name}_b{b}"] = np.log1p(v)
    for b, v in enumerate(blk["tot"]):
        out[f"inc_b{b}"] = np.log1p(v / BLOCK / p["pop"] * 1e5)  # incidência semanal média
    for w, how in WX.items():
        r = roll(p[w].astype(float), how)
        for b in range(N_BLOCKS):
            out[f"{w}_b{b}"] = sh(r, BLOCK * b)
    woy = (p["epiweek"] % 100) / 52.0
    out["woy_sin"], out["woy_cos"] = np.sin(2 * np.pi * woy), np.cos(2 * np.pi * woy)
    out["log_pop"] = np.log(p["pop"])
    for r_ in range(1, 6):
        out[f"reg_{r_}"] = (p["mun6"] // 100_000 == r_).astype(float)
    nb = sum(sh(p[f"nb_d{k}"], k) for k in range(BLOCK))
    out["nb_inc_b0"] = np.log1p((nb / BLOCK / p["nb_pop"] * 1e5).fillna(0.0))
    # imunidade: só semanas ≥ 8 atrás usam o rótulo final (as recentes ainda estão incompletas)
    pos = p.groupby(key).cumcount()
    last = pos.where(sh(p["outbreak"], NOWCAST) == 1).groupby(key).ffill()
    out["weeks_since_outbreak"] = (pos - (last - NOWCAST)).fillna(CAP_WEEKS).clip(upper=CAP_WEEKS)
    old = sh(roll(p["incidence"], "max", 52 - NOWCAST), NOWCAST)
    recent = pd.concat([sh(p[f"known_d{k}"], k) for k in range(NOWCAST)], axis=1).max(axis=1)
    out["max_inc_52"] = np.log1p(np.fmax(old, recent / p["pop"] * 1e5))
    return pd.DataFrame(out, index=p.index)[feature_names()].astype(np.float32)
