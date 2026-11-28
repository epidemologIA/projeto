"""ETL do clima: INMET horário (2026) -> semana epidemiológica por município (mun6).

Saídas: cache/weather_stations.parquet (meta das estações) e cache/weather_weekly.parquet.
"""

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from epiweek import epiweek, week_start

RAW = Path("/home/forge/prog/projects/hackathon/dados/data/inet/2026")
HERE = Path(__file__).parent
CACHE = HERE / "cache"
MAX_KM = 150.0
VARS = ["precip_mm", "temp_mean", "temp_max", "temp_min", "rh_mean"]
# posição das colunas no CSV do INMET (conferida pelo prefixo do cabeçalho abaixo)
COLS = {0: "Data", 2: "PRECIPITA", 7: "TEMPERATURA DO AR", 9: "TEMPERATURA MÁX",
        10: "TEMPERATURA MÍN", 15: "UMIDADE RELATIVA"}


def _num(s: pd.Series) -> pd.Series:
    """Converte texto com vírgula decimal em float; vazio e -9999 viram NaN."""
    v = pd.to_numeric(s.str.replace(",", ".", regex=False), errors="coerce")
    return v.mask(v <= -9999)


def parse_station(path: Path) -> tuple[dict, pd.DataFrame]:
    """Lê um CSV de estação e devolve (meta, agregados semanais)."""
    with open(path, encoding="latin1") as f:
        meta_lines = [next(f) for _ in range(9)]
    kv = {ln.split(";")[0].rstrip(":"): ln.split(";")[1].strip() for ln in meta_lines[:8]}
    header = meta_lines[8].split(";")
    for i, pref in COLS.items():
        assert header[i].startswith(pref), f"{path.name}: coluna {i} = {header[i]!r}"
    meta = {"station": kv["CODIGO (WMO)"], "uf": kv["UF"], "nome": kv["ESTACAO"],
            "lat": float(kv["LATITUDE"].replace(",", ".")),
            "lon": float(kv["LONGITUDE"].replace(",", "."))}

    raw = pd.read_csv(path, sep=";", encoding="latin1", skiprows=9, header=None,
                      usecols=list(COLS), dtype=str)
    h = pd.DataFrame({
        # shortcut: dia em UTC (não horário local), erro de ~3h na borda do dia; ok p/ semana
        "date": pd.to_datetime(raw[0], format="%Y/%m/%d").dt.date,
        "p": _num(raw[2]), "t": _num(raw[7]), "tx": _num(raw[9]), "tn": _num(raw[10]),
        "rh": _num(raw[15]),
    })
    g = h.groupby("date")
    cnt = g.count()  # horas válidas por variável
    d = pd.DataFrame({"precip_mm": g["p"].sum(), "temp_mean": g["t"].mean(),
                      "temp_max": g["tx"].max(), "temp_min": g["tn"].min(),
                      "rh_mean": g["rh"].mean()})
    for col, src in zip(VARS, ["p", "t", "tx", "tn", "rh"]):
        d.loc[cnt[src] < 18, col] = np.nan  # dia só vale com >= 18 horas válidas
    # sem temperatura e sem umidade no dia: logger suspeito, chuva (ex.: zeros) não é confiável
    bad = d["temp_mean"].isna() & d["rh_mean"].isna() & d["precip_mm"].notna()
    meta["dias_mascarados"] = int(bad.sum())
    d.loc[bad, "precip_mm"] = np.nan

    d["epiweek"] = [epiweek(x) for x in d.index]
    gw = d.groupby("epiweek")
    ndays = gw["precip_mm"].count()
    w = pd.DataFrame({
        # chuva: soma escalada para 7 dias; NaN se < 5 dias válidos
        "precip_mm": (gw["precip_mm"].sum() * 7 / ndays).where(ndays >= 5),
        "temp_mean": gw["temp_mean"].mean(), "temp_max": gw["temp_max"].max(),
        "temp_min": gw["temp_min"].min(), "rh_mean": gw["rh_mean"].mean(),
    }).reset_index()
    w["station"] = meta["station"]
    return meta, w


def _haversine(lat1, lon1, lat2, lon2) -> np.ndarray:
    """Distância (km) entre todos os pares (matriz len(lat1) x len(lat2))."""
    la1, lo1 = np.radians(lat1)[:, None], np.radians(lon1)[:, None]
    la2, lo2 = np.radians(lat2)[None, :], np.radians(lon2)[None, :]
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(a))


def _mask_dry_outliers(sw: pd.DataFrame, st: pd.DataFrame) -> pd.DataFrame:
    """Chuva = 0 na semana enquanto >= 2 das 3 vizinhas mais próximas (<= 100 km) têm > 20 mm
    -> pluviômetro suspeito, vira NaN."""
    d = _haversine(st["lat"].to_numpy(), st["lon"].to_numpy(),
                   st["lat"].to_numpy(), st["lon"].to_numpy())
    np.fill_diagonal(d, np.inf)
    nb = np.argsort(d, axis=1)[:, :3]
    nb_ok = np.take_along_axis(d, nb, axis=1) <= 100.0
    p = sw.pivot(index="epiweek", columns="station", values="precip_mm")
    p = p.reindex(columns=st["station"])
    v = p.to_numpy()  # semanas x estações (valores originais, antes da máscara)
    wet = ((v[:, nb] > 20) & nb_ok[None]).sum(axis=2)  # nan > 20 é False
    flag = pd.DataFrame((v == 0) & (wet >= 2), index=p.index, columns=p.columns)
    flag = flag.stack().rename("flag").reset_index()
    sw = sw.merge(flag, on=["epiweek", "station"], how="left")
    print("semanas-estação mascaradas (seco vs vizinhas):", int(sw["flag"].sum()))
    sw.loc[sw["flag"].fillna(False).astype(bool), "precip_mm"] = np.nan
    return sw.drop(columns="flag")


def build() -> pd.DataFrame:
    """Gera cache/weather_stations.parquet e cache/weather_weekly.parquet."""
    CACHE.mkdir(exist_ok=True)
    metas, weeks = [], []
    for p in sorted(RAW.glob("*.CSV")):
        m, w = parse_station(p)
        metas.append(m)
        weeks.append(w)
    st = pd.DataFrame(metas)
    assert st["station"].is_unique
    print("dias-estação mascarados (sem temp e umidade):", st["dias_mascarados"].sum())
    st.to_parquet(CACHE / "weather_stations.parquet", index=False)
    sw = pd.concat(weeks, ignore_index=True)

    # só semanas completas dentro do período coberto (1/jan a 31/out/2026)
    first, last = date(2026, 1, 1), date(2026, 10, 31)
    wk = sorted(x for x in map(int, sw["epiweek"].unique())
                if week_start(x) >= first and week_start(x) + timedelta(6) <= last)
    sw = sw[sw["epiweek"].isin(wk)]
    sw = _mask_dry_outliers(sw, st)

    mun = pd.read_csv(HERE / "ref" / "municipios.csv")
    mun6 = (mun["codigo_ibge"] // 10).to_numpy()
    dist = _haversine(mun["latitude"].to_numpy(), mun["longitude"].to_numpy(),
                      st["lat"].to_numpy(), st["lon"].to_numpy())
    order = np.argsort(dist, axis=1)  # estações da mais próxima à mais distante
    dsort = np.take_along_axis(dist, order, axis=1)
    near = dsort <= MAX_KM
    rows = np.arange(len(mun))

    out = []
    for e in wk:
        vals = sw[sw["epiweek"] == e].set_index("station").reindex(st["station"])
        rec = {"mun6": mun6, "epiweek": np.full(len(mun), e)}
        for v in VARS:
            ok = ~np.isnan(vals[v].to_numpy()[order]) & near
            j = ok.argmax(axis=1)  # primeira estação válida, em ordem de distância
            has = ok[rows, j]
            rec[v] = np.where(has, vals[v].to_numpy()[order[rows, j]], np.nan)
            if v == "precip_mm":
                rec["station_dist_km"] = np.where(has, dsort[rows, j], np.nan)
        out.append(pd.DataFrame(rec))
    df = pd.concat(out, ignore_index=True)[["mun6", "epiweek", *VARS, "station_dist_km"]]
    assert not df.duplicated(["mun6", "epiweek"]).any()
    df.to_parquet(CACHE / "weather_weekly.parquet", index=False)
    return df


if __name__ == "__main__":
    df = build()
    print(df.shape, df["epiweek"].min(), df["epiweek"].max(), df["epiweek"].nunique())
    print(df.isna().mean().round(3))
