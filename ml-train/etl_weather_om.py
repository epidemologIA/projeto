"""ETL do clima v2: Open-Meteo archive (ERA5) diário por município -> semana epidemiológica.

Uso:
    uv run --no-sync python etl_weather_om.py download [--test] [--day-budget N]
    uv run --no-sync python etl_weather_om.py build [--test]

Custo (doc de preços do Open-Meteo): uma requisição vale max(1, dias/14) * max(1, nvars/10)
chamadas; plano grátis: 10k/dia, 5k/hora, 600/min. Baixa um JSON por (mun6, ano) em
cache/om_raw/, pulando o que já existe (pode ser interrompido e retomado).
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from epiweek import epiweek

HERE = Path(__file__).parent
CACHE = HERE / "cache"
RAW = CACHE / "om_raw"
LOG = RAW / "progress.log"
URL = "https://archive-api.open-meteo.com/v1/archive"
DAILY = ["precipitation_sum", "temperature_2m_mean", "temperature_2m_max",
         "temperature_2m_min", "relative_humidity_2m_mean"]
YEARS = [2017, 2018, 2019, 2020, 2021, 2026]
TEST_MUN = [355030, 261160, 230440]  # São Paulo, Recife, Fortaleza
HOUR_BUDGET = 4500  # abaixo do limite de 5000/h


def _range(y: int) -> tuple[date, date]:
    return date(y - 1, 12, 1), date(y, 8, 31)


def call_cost(start: date, end: date, nvars: int = len(DAILY)) -> float:
    """Custo em 'chamadas' de uma requisição para um local."""
    return max(1.0, ((end - start).days + 1) / 14) * max(1.0, nvars / 10)


def municipalities(test: bool) -> pd.DataFrame:
    """mun6 + lat/lon (sede, ref/municipios.csv) da amostra fixa (ou das 3 cidades de teste)."""
    ref = pd.read_csv(HERE / "ref" / "municipios.csv")
    ref["mun6"] = ref["codigo_ibge"] // 10
    path = CACHE / "sample_municipalities.csv"
    ids = TEST_MUN if test else pd.read_csv(path)["mun6"].astype(int).tolist()
    out = ref[ref["mun6"].isin(ids)][["mun6", "latitude", "longitude"]]
    assert len(out) == len(set(ids)), "mun6 da amostra sem coordenada em ref/municipios.csv"
    return out


def _log(msg: str) -> None:
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def _get(params: dict) -> dict:
    """GET com back-off em 429/erros de rede; só envia lat/lon/datas/variáveis."""
    req = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "python-urllib"})
    wait = 60
    while True:
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            _log(f"HTTP {e.code}: {e.read()[:200]!r}; aguardando {wait}s")
        except (urllib.error.URLError, TimeoutError) as e:
            _log(f"erro de rede {e}; aguardando {wait}s")
        time.sleep(wait)
        wait = min(wait * 2, 3600)


def download(test: bool, day_budget: float) -> None:
    """Baixa os JSON faltantes, com pausa proporcional ao custo de cada requisição."""
    RAW.mkdir(parents=True, exist_ok=True)
    mun = municipalities(test)
    todo = [(r.mun6, r.latitude, r.longitude, y) for r in mun.itertuples() for y in YEARS
            if not (RAW / f"{r.mun6}_{y}.json").exists()]
    total = sum(call_cost(*_range(y)) for *_, y in todo)
    _log(f"inicio: {len(todo)} requisições pendentes, ~{total:.0f} chamadas")
    pause = max(3600 / HOUR_BUDGET, 86400 / day_budget)  # segundos por chamada
    for i, (m, lat, lon, y) in enumerate(todo, 1):
        start, end = _range(y)
        data = _get({"latitude": lat, "longitude": lon, "start_date": start.isoformat(),
                     "end_date": end.isoformat(), "daily": ",".join(DAILY),
                     "timezone": "America/Sao_Paulo"})
        tmp = RAW / f"{m}_{y}.json.tmp"
        tmp.write_text(json.dumps(data["daily"]))
        tmp.rename(RAW / f"{m}_{y}.json")  # atômico: arquivo parcial nunca parece completo
        _log(f"{i}/{len(todo)} {m} {y} ok")
        time.sleep(call_cost(start, end) * pause)
    _log("fim")


def build(test: bool) -> pd.DataFrame:
    """Agrega os JSON diários em cache/weather_om_weekly.parquet (só semanas com 7 dias)."""
    frames = []
    for m in municipalities(test)["mun6"]:
        for y in YEARS:
            p = RAW / f"{m}_{y}.json"
            if p.exists():
                d = pd.DataFrame(json.loads(p.read_text()))
                d["mun6"] = m
                frames.append(d)
    d = pd.concat(frames, ignore_index=True).drop_duplicates(["mun6", "time"])
    d["epiweek"] = [epiweek(date.fromisoformat(t)) for t in d["time"]]
    g = d.groupby(["mun6", "epiweek"])
    w = pd.DataFrame({
        "precip_mm": g["precipitation_sum"].sum(min_count=7),
        "temp_mean": g["temperature_2m_mean"].mean(),
        "temp_max": g["temperature_2m_max"].max(),
        "temp_min": g["temperature_2m_min"].min(),
        "rh_mean": g["relative_humidity_2m_mean"].mean(),
        "n": g["time"].count(),
    }).reset_index()
    w = w[w.pop("n") == 7]  # descarta semanas parciais nas bordas de cada faixa
    w["station_dist_km"] = 0.0
    out = CACHE / ("weather_om_weekly_test.parquet" if test else "weather_om_weekly.parquet")
    w.to_parquet(out, index=False)
    return w


def compare(w: pd.DataFrame) -> None:
    """Correlação semanal ERA5 x INMET em 2026 (semanas 01..35) nas cidades de teste."""
    inmet = pd.read_parquet(CACHE / "weather_weekly.parquet")
    j = w.merge(inmet, on=["mun6", "epiweek"], suffixes=("_om", "_in"))
    j = j[(j["epiweek"] >= 202601) & (j["epiweek"] <= 202635)]
    for m, g in j.groupby("mun6"):
        print(m, f"n={g['precip_mm_in'].notna().sum()}",
              f"r_precip={g['precip_mm_om'].corr(g['precip_mm_in']):.2f}",
              f"r_temp={g['temp_mean_om'].corr(g['temp_mean_in']):.2f}",
              f"precip_tot om/in={g['precip_mm_om'].sum():.0f}/{g['precip_mm_in'].sum():.0f}",
              f"temp_mean om/in={g['temp_mean_om'].mean():.1f}/{g['temp_mean_in'].mean():.1f}")


if __name__ == "__main__":
    test = "--test" in sys.argv
    budget = float(sys.argv[sys.argv.index("--day-budget") + 1]) if "--day-budget" in sys.argv \
        else 9000.0
    if "download" in sys.argv:
        download(test, budget)
    if "build" in sys.argv:
        w = build(test)
        print(w.shape, w["epiweek"].nunique(), w.isna().mean().round(3).to_dict())
        if test:
            compare(w)
