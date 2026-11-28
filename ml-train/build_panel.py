"""Monta o painel semanal mun6 × epiweek a partir dos caches de casos, clima e remédios.

v1: `build()` → todos os municípios × semanas de 2026 → cache/panel.parquet
v2: `build(years=..., weather_file=..., muns_file=..., out="panel_v2.parquet")` → municípios da
    amostra fixa × todas as semanas dos anos pedidos (+ dezembro anterior, p/ as janelas).
v3: igual ao v2 com clima NASA POWER → cache/panel_v3.parquet.
Se cache/population.parquet existir, entra `pop` (estimativa IBGE do ano mais próximo).
"""
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from epiweek import epiweek, week_start

REF = Path(__file__).parent / "ref"
CASE_COLS = ["dengue", "chik", "zika"]
WEATHER_COLS = ["precip_mm", "temp_mean", "temp_max", "temp_min", "rh_mean", "station_dist_km"]
V2_YEARS = [2017, 2018, 2019, 2020, 2021, 2026]
FINAL_YEARS = list(range(2017, 2027))
NB_KM = 50  # raio dos vizinhos p/ a incidência da vizinhança
DRUG_PARTIAL = {(2021, 10), (2026, 11)}  # meses incompletos no SNGPC → tratados como ausentes
# mínimo de meses fechados na média móvel de 12 (antes disso o desvio fica NaN; o notebook
# trata como 0 = "sem histórico", senão o teste 2026 sumiria: não há remédio de 2022–2025)
DRUG_MIN_MONTHS = 6


def drug_relative(drugs):
    """Features de remédio robustas a mudança de nível (ex. pós-COVID): para cada classe, a
    participação no total (x / drug_total; drug_age_mean como está; log1p(drug_total)) MENOS a
    média móvel dos 12 meses fechados até aquele mês no mesmo município (mín. DRUG_MIN_MONTHS
    meses, senão NaN).
    Colunas `drel_*`."""
    d = drugs.copy()
    d["ym"] = d["year"] * 12 + d["month"] - 1
    base = {"drel_total": np.log1p(d["drug_total"].astype(float))}
    tot = d["drug_total"].where(d["drug_total"] > 0)
    for c in d.columns:
        if c.startswith("drug_") and c != "drug_total":
            base[c.replace("drug_", "drel_")] = d[c] if c == "drug_age_mean" else d[c] / tot
    v = pd.DataFrame(base).assign(mun6=d["mun6"], ym=d["ym"])
    # grade mensal completa por município para a média móvel respeitar o calendário
    full = pd.MultiIndex.from_product([v.mun6.unique(), range(v.ym.min(), v.ym.max() + 1)],
                                      names=["mun6", "ym"])
    v = v.set_index(["mun6", "ym"]).reindex(full)
    roll = v.groupby(level="mun6").transform(
        lambda s: s.rolling(12, min_periods=DRUG_MIN_MONTHS).mean())
    rel = (v - roll).reset_index()
    rel["year"], rel["month"] = rel["ym"] // 12, rel["ym"] % 12 + 1
    return rel.drop(columns="ym")


def season_weeks(years):
    """Epi weeks de cada ano + semanas desde o início de novembro do ano anterior (janelas de 8
    semanas dos alvos de janeiro). Começa na semana com 8/nov, onde o clima POWER começa."""
    out = set()
    for y in years:
        d = week_start(epiweek(date(y - 1, 11, 8)))
        while d <= date(y, 12, 28):
            out.add(epiweek(d))
            d += timedelta(7)
    return sorted(out)


def build(cache_dir="cache", years=None, weather_file="weather_weekly.parquet", muns_file=None,
          out="panel.parquet") -> Path:
    cache = Path(cache_dir)
    cases = pd.read_parquet(cache / "cases_weekly.parquet")
    drugs = pd.read_parquet(cache / "drugs_monthly.parquet")
    drugs = drugs[[(y, m) not in DRUG_PARTIAL for y, m in zip(drugs.year, drugs.month)]]
    wpath = cache / weather_file
    # v2: o clima (Open-Meteo) pode ainda não existir → colunas ficam NaN
    weather = (pd.read_parquet(wpath) if wpath.exists()
               else pd.DataFrame(columns=["mun6", "epiweek", *WEATHER_COLS], dtype="float64"))

    mun = pd.read_csv(REF / "municipios.csv")
    uf = pd.read_csv(REF / "estados.csv", encoding="utf-8-sig")[["codigo_uf", "uf"]]
    mun = mun.merge(uf, on="codigo_uf")[["codigo_ibge", "uf"]]
    mun["mun6"] = mun["codigo_ibge"] // 10
    if muns_file:
        keep = pd.read_csv(muns_file)["mun6"]
        mun = mun[mun.mun6.isin(keep)]
        assert len(mun) == keep.nunique(), "municípios da amostra fora de ref/municipios.csv"

    if years is None:
        # v1: semanas de 2026 até a última que aparece em casos ou clima
        last = max(cases.loc[cases.epiweek // 100 == 2026, "epiweek"].max(),
                   weather.loc[weather.epiweek // 100 == 2026, "epiweek"].max())
        weeks = list(range(202601, int(last) + 1))
    else:
        weeks = [w for w in season_weeks(years) if w <= cases.epiweek.max()]
    panel = mun[["mun6", "uf"]].merge(pd.DataFrame({"epiweek": weeks}), how="cross")

    panel = panel.merge(cases, on=["mun6", "epiweek"], how="left")
    # contagens (dengue/chik/zika/n_*) sem notificação = 0; médias (ex. delay_mean_days) ficam NaN
    counts = [c for c in cases.columns if c in CASE_COLS or c.startswith("n_")]
    panel[counts] = panel[counts].fillna(0).astype("int64")
    panel["cases_total"] = panel[CASE_COLS].sum(axis=1)
    panel = panel.merge(weather.astype({"mun6": "int64", "epiweek": "int64"}),
                        on=["mun6", "epiweek"], how="left")

    # remédios: cada semana usa o último mês fechado antes do início da semana (sem vazamento)
    starts = panel["epiweek"].map(lambda w: week_start(int(w)))
    ym = starts.map(lambda d: d.year * 12 + d.month - 1) - 1
    panel["year"], panel["month"] = ym // 12, ym % 12 + 1
    drug_cols = [c for c in drugs.columns if c.startswith("drug_")]
    panel = panel.merge(drugs[["mun6", "year", "month", *drug_cols]],
                        on=["mun6", "year", "month"], how="left")
    panel = panel.merge(drug_relative(drugs), on=["mun6", "year", "month"], how="left")
    panel = panel.drop(columns=["year", "month"]).sort_values(["mun6", "epiweek"])

    ppath = cache / "population.parquet"
    if ppath.exists():
        pop = pd.read_parquet(ppath)
        avail = sorted(pop.year.unique())
        nearest = {y: min(avail, key=lambda a: abs(a - y)) for y in panel["epiweek"] // 100}
        panel["year"] = (panel["epiweek"] // 100).map(nearest)
        panel = panel.merge(pop, on=["mun6", "year"], how="left").drop(columns="year")

    # nowcast: casos por semana de início conhecidos d semanas depois (known_d*, dengue_d*, ...)
    kpath = cache / "cases_known.parquet"
    if kpath.exists():
        known = pd.read_parquet(kpath)
        kcols = [c for c in known.columns if c not in ("mun6", "epiweek")]
        panel = panel.merge(known.astype({"mun6": "int64", "epiweek": "int64"}),
                            on=["mun6", "epiweek"], how="left")
        panel[kcols] = panel[kcols].fillna(0)

    path = cache / out
    panel.reset_index(drop=True).to_parquet(path, index=False)
    print(f"panel: {len(panel):,} linhas, {panel.mun6.nunique()} municípios, "
          f"semanas {panel.epiweek.min()}..{panel.epiweek.max()} -> {path}")
    return path


def build_v2(cache_dir="cache"):
    c = Path(cache_dir)
    return build(c, years=V2_YEARS, weather_file="weather_om_weekly.parquet",
                 muns_file=c / "sample_municipalities.csv", out="panel_v2.parquet")


def build_v3(cache_dir="cache"):
    c = Path(cache_dir)
    return build(c, years=V2_YEARS, weather_file="weather_power_weekly.parquet",
                 muns_file=c / "sample_municipalities.csv", out="panel_v3.parquet")


def neighbors(km=NB_KM):
    """Pares (mun6, viz) a até `km` km (centroides de ref/municipios.csv), sem o próprio."""
    from sklearn.neighbors import BallTree

    m = pd.read_csv(REF / "municipios.csv")
    ll = np.radians(m[["latitude", "longitude"]].to_numpy())
    idx = BallTree(ll, metric="haversine").query_radius(ll, r=km / 6371.0)
    m6 = (m.codigo_ibge // 10).to_numpy()
    pairs = [(m6[i], m6[j]) for i, js in enumerate(idx) for j in js if i != j]
    return pd.DataFrame(pairs, columns=["mun6", "viz"])


def add_neighbor_known(panel, cache, km=NB_KM):
    """nb_d0..nb_d8 = soma dos casos conhecidos d semanas depois (known_d*) dos vizinhos a até
    `km` km (todos os municípios com caso, não só os da amostra); nb_pop = soma da população."""
    pairs = neighbors(km)
    pairs = pairs[pairs.mun6.isin(panel.mun6.unique())]
    kcols = [f"known_d{d}" for d in range(9)]
    known = pd.read_parquet(cache / "cases_known.parquet", columns=["mun6", "epiweek", *kcols])
    nb = (pairs.merge(known.rename(columns={"mun6": "viz"}), on="viz")
          .groupby(["mun6", "epiweek"])[kcols].sum())
    nb.columns = [c.replace("known_", "nb_") for c in kcols]
    panel = panel.merge(nb.reset_index(), on=["mun6", "epiweek"], how="left")
    panel[list(nb.columns)] = panel[list(nb.columns)].fillna(0)
    pop = pd.read_parquet(cache / "population.parquet")
    avail = sorted(pop.year.unique())
    years = sorted(set(panel.epiweek // 100))
    near = {y: min(avail, key=lambda a: abs(a - y)) for y in years}
    pp = pairs.merge(pop.rename(columns={"mun6": "viz"}), on="viz")
    nbpop = pp.groupby(["mun6", "year"])["pop"].sum().rename("nb_pop").reset_index()
    panel["year"] = (panel.epiweek // 100).map(near)
    return panel.merge(nbpop, on=["mun6", "year"], how="left").drop(columns="year")


def build_final(cache_dir="cache"):
    c = Path(cache_dir)
    path = build(c, years=FINAL_YEARS, weather_file="weather_power_final_weekly.parquet",
                 muns_file=c / "final_municipalities.csv", out="panel_final.parquet")
    p = add_neighbor_known(pd.read_parquet(path), c)
    p.to_parquet(path, index=False)
    print(f"vizinhos ({NB_KM} km): nb_pop NaN {p.nb_pop.isna().mean():.1%}")
    return path


if __name__ == "__main__":
    import sys

    assert season_weeks([2017])[:2] == [201645, 201646] and season_weeks([2017])[-1] == 201752
    mode = sys.argv[1] if len(sys.argv) > 1 else "v1"
    {"v1": build, "v2": build_v2, "v3": build_v3, "final": build_final}[mode]()
