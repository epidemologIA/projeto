"""Gera caches sintéticos (mesmo schema dos ETLs) em cache/synthetic/ e monta o painel com eles.

Sinal plantado: casos(t) dependem de casos(t-1) e da chuva em t-2/t-3; remédios do mês
acompanham os casos do mês. Assim casos+clima deve vencer o baseline só-calendário.
"""
from pathlib import Path

import numpy as np
import pandas as pd

import build_panel
from epiweek import week_start

N_MUN = 300


def main(seed=0, v2=False):
    """v1: 2026 em cache/synthetic/; v2: anos multi-ano + amostra fixa em cache/synthetic_v2/."""
    OUT = Path("cache/synthetic_v2" if v2 else "cache/synthetic")
    WEEKS = ([w for w in build_panel.season_weeks(build_panel.FINAL_YEARS) if w <= 202643] if v2
             else list(range(202601, 202644)))
    rng = np.random.default_rng(seed)
    OUT.mkdir(parents=True, exist_ok=True)
    mun6 = rng.choice(pd.read_csv("ref/municipios.csv").codigo_ibge.to_numpy() // 10,
                      N_MUN, replace=False)
    T = len(WEEKS)
    wk = np.array(WEEKS) % 100 - 1  # semana do ano (sazonalidade)
    # chuva sazonal (pico no início do ano) com ruído por município
    rain = np.clip(40 + 35 * np.cos(2 * np.pi * wk / 52)[None] * rng.uniform(.5, 1.5, (N_MUN, 1))
                   + rng.normal(0, 18, (N_MUN, T)), 0, None)
    zr = (rain - rain.mean()) / rain.std()
    base = rng.normal(0.5, 1.0, N_MUN)
    cases = np.zeros((N_MUN, T))
    for t in range(T):
        prev = np.log1p(cases[:, t - 1]) if t else base
        rain_eff = 0.7 * (zr[:, t - 2] if t >= 2 else 0) + 0.5 * (zr[:, t - 3] if t >= 3 else 0)
        lam = np.exp(0.3 * base + 0.6 * prev + rain_eff)
        cases[:, t] = rng.poisson(np.minimum(lam, 5000))
    temp = 26 + 3 * np.cos(2 * np.pi * wk / 52)[None] + rng.normal(0, 1, (N_MUN, T))

    idx = pd.MultiIndex.from_product([mun6, WEEKS], names=["mun6", "epiweek"])
    split = rng.dirichlet([8, 2, 1], N_MUN * T)  # dengue/chik/zika
    tot = cases.ravel()
    c = pd.DataFrame({"dengue": np.round(tot * split[:, 0]), "chik": np.round(tot * split[:, 1])},
                     index=idx).reset_index()
    c["zika"] = np.clip(tot - c.dengue - c.chik, 0, None)
    c[["dengue", "chik", "zika"]] = c[["dengue", "chik", "zika"]].astype("int64")
    c[c[["dengue", "chik", "zika"]].sum(axis=1) > 0].to_parquet(OUT / "cases_weekly.parquet")

    w = pd.DataFrame({"precip_mm": rain.ravel(), "temp_mean": temp.ravel(),
                      "temp_max": temp.ravel() + 5, "temp_min": temp.ravel() - 5,
                      "rh_mean": np.clip(60 + 0.3 * rain.ravel()
                                         + rng.normal(0, 5, N_MUN * T), 0, 100),
                      "station_dist_km": np.repeat(rng.uniform(0, 80, N_MUN), T)}, index=idx)
    if v2:  # Open-Meteo: sem buracos, station_dist_km = 0
        w.assign(station_dist_km=0.0).reset_index().to_parquet(OUT / "weather_om_weekly.parquet")
        pd.DataFrame({"mun6": mun6}).to_csv(OUT / "sample_municipalities.csv", index=False)
    else:
        w = w.reset_index().sample(frac=0.98, random_state=seed)  # buracos pequenos
        w.to_parquet(OUT / "weather_weekly.parquet")

    # remédios mensais correlacionados com os casos do mês; só anos do estudo, 2026 até outubro
    # (dez/2016 e dez/2025 faltam, como nos dados reais)
    c["year"] = c.epiweek.map(lambda e: week_start(int(e)).year)
    c["month"] = c.epiweek.map(lambda e: week_start(int(e)).month)
    c["tot"] = c[["dengue", "chik", "zika"]].sum(axis=1)
    d = c.groupby(["mun6", "year", "month"]).tot.sum().reset_index()
    d = d[d.year.isin(build_panel.V2_YEARS) & ((d.year < 2026) | (d.month <= 10))]
    d["drug_antimicrob"] = rng.poisson(300 + 0.5 * d.tot)
    d["drug_amoxicilina"] = rng.poisson(100 + 0.2 * d.tot)
    d["drug_tramadol"] = rng.poisson(50 + 2 * d.tot)  # este acompanha os casos
    d["drug_total"] = d.drug_antimicrob + d.drug_tramadol + rng.poisson(1000, len(d))
    d.drop(columns="tot").to_parquet(OUT / "drugs_monthly.parquet")

    if v2:
        # extras do v3: colunas novas de casos/remédios, clima NASA POWER e população
        tt = c["tot"].to_numpy()
        c["n_hosp"] = rng.binomial(tt, 0.05)
        c["n_lab_tested"] = rng.binomial(tt, 0.3)
        c["n_artralgia"] = rng.binomial(tt, 0.4)
        c["delay_mean_days"] = np.where(tt > 0, rng.gamma(4, 1.5, len(c)), np.nan)
        cols = ["mun6", "epiweek", "dengue", "chik", "zika", "n_hosp", "n_lab_tested",
                "n_artralgia", "delay_mean_days"]
        c.loc[tt > 0, cols].to_parquet(OUT / "cases_weekly.parquet")
        # nowcast: fração conhecida d semanas após o início ≈ 1 − 0.5^(d+1)
        kn = c.loc[tt > 0, ["mun6", "epiweek"]].copy()
        for dd in range(9):
            frac = 1 - 0.5 ** (dd + 1) if dd < 8 else 1.0
            for p in ["dengue", "chik", "zika"]:
                kn[f"{p}_d{dd}"] = np.floor(c.loc[tt > 0, p] * frac).astype("int64")
            kn[f"known_d{dd}"] = kn[f"dengue_d{dd}"] + kn[f"chik_d{dd}"] + kn[f"zika_d{dd}"]
        kn.to_parquet(OUT / "cases_known.parquet")
        d["drug_age_mean"] = rng.normal(45, 5, len(d))
        d.drop(columns="tot").to_parquet(OUT / "drugs_monthly.parquet")
        w.assign(station_dist_km=0.0, dewpoint_mean=w.temp_mean - 4,
                 wind_mean=rng.gamma(2, 1.5, len(w)), radiation_mean=rng.normal(18, 3, len(w)),
                 precip_days=np.clip(w.precip_mm / 10, 0, 7).round(),
                 precip_max_day=w.precip_mm / 3).reset_index().to_parquet(
            OUT / "weather_power_weekly.parquet")
        pop = rng.lognormal(10, 1.2, N_MUN).astype(int) + 1000
        pd.DataFrame([(m, y, p) for m, p in zip(mun6, pop) for y in build_panel.V2_YEARS],
                     columns=["mun6", "year", "pop"]).to_parquet(OUT / "population.parquet")
        # final: mesma amostra/clima com os nomes do treino final
        pd.DataFrame({"mun6": mun6}).to_csv(OUT / "final_municipalities.csv", index=False)
        pd.read_parquet(OUT / "weather_power_weekly.parquet").to_parquet(
            OUT / "weather_power_final_weekly.parquet")
        build_panel.build_v2(OUT)
        build_panel.build_v3(OUT)
        build_panel.build_final(OUT)
    else:
        build_panel.build(OUT)


if __name__ == "__main__":
    import sys

    main(v2="v2" in sys.argv)
