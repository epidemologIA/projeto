"""ETL do clima v2: NASA POWER (diário, ponto = sede do município) -> semana epidemiológica.

Uso:
    uv run --no-sync python etl_weather_power.py download [--test]
    uv run --no-sync python etl_weather_power.py build [--test]
    uv run --no-sync python etl_weather_power.py download build --final

--final: os 2409 municípios de cache/final_municipalities.csv, 2016-11-01..FINAL_END, todas as
semanas completas, em cache/power_raw_final/ -> cache/weather_power_final_weekly.parquet.

Uma requisição por município cobrindo 2016-11-01..2026-09-05 (a API diária de ponto aceita
até 20 parâmetros e não documenta limite de período). Um JSON por mun6 em cache/power_raw/,
pulando o que já existe (pode ser interrompido e retomado). Datas são dias solares locais.
"""

import json
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime

import numpy as np
import pandas as pd

from epiweek import epiweek, week_start
from etl_weather_om import CACHE, TEST_MUN, municipalities

RAW = CACHE / "power_raw_v2"  # v2: + orvalho, vento, radiação
LOG = RAW / "progress.log"
URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMS = {"PRECTOTCORR": "precip_mm", "T2M": "temp_mean", "T2M_MAX": "temp_max",
          "T2M_MIN": "temp_min", "RH2M": "rh_mean", "T2MDEW": "dewpoint_mean",
          "WS2M": "wind_mean", "ALLSKY_SFC_SW_DWN": "radiation_mean"}
START, END = "20161101", "20260905"  # inclui a semana 202635 inteira
YEARS = [2017, 2018, 2019, 2020, 2021, 2026]
FINAL_END = "20261121"  # último sábado com todas as variáveis (POWER tem latência de dias)
FINAL = False  # ligado por --final
WORKERS = 4  # poucas conexões simultâneas, por educação com o serviço
_lock = threading.Lock()


def _log(msg: str) -> None:
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    with _lock:
        print(line, flush=True)
        with open(LOG, "a") as f:
            f.write(line + "\n")


def _get(params: dict) -> dict:
    """GET com back-off em 429/5xx/erros de rede; só envia lat/lon/datas/parâmetros."""
    req = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "python-urllib"})
    wait = 30
    while True:
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            _log(f"HTTP {e.code}; aguardando {wait}s")
        except (urllib.error.URLError, TimeoutError) as e:
            _log(f"erro de rede {e}; aguardando {wait}s")
        time.sleep(wait)
        wait = min(wait * 2, 1800)


def _fetch(m: int, lat: float, lon: float) -> None:
    data = _get({"parameters": ",".join(PARAMS), "community": "AG", "longitude": lon,
                 "latitude": lat, "start": START, "end": END, "format": "JSON"})
    tmp = RAW / f"{m}.json.tmp"
    tmp.write_text(json.dumps(data["properties"]["parameter"]))
    tmp.rename(RAW / f"{m}.json")  # atômico: arquivo parcial nunca parece completo
    time.sleep(1)


def download(test: bool) -> None:
    """Baixa os JSON faltantes com um pool pequeno de threads."""
    RAW.mkdir(parents=True, exist_ok=True)
    todo = [r for r in _munis(test).itertuples()
            if not (RAW / f"{r.mun6}.json").exists()]
    _log(f"inicio: {len(todo)} municípios pendentes")
    t0, done = time.time(), [0]

    def job(r):
        _fetch(r.mun6, r.latitude, r.longitude)
        with _lock:
            done[0] += 1
            n = done[0]
        _log(f"{n}/{len(todo)} {r.mun6} ok ({time.time() - t0:.0f}s)")

    with ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(job, todo))  # list() propaga exceções
    _log(f"fim em {time.time() - t0:.0f}s")


def _munis(test: bool) -> pd.DataFrame:
    """Lista de municípios (mun6, lat, lon): amostra v2 ou, com --final, a lista final."""
    if not FINAL or test:
        return municipalities(test)
    ref = pd.read_csv(CACHE.parent / "ref" / "municipios.csv")
    ref["mun6"] = ref["codigo_ibge"] // 10
    ids = pd.read_csv(CACHE / "final_municipalities.csv")["mun6"].astype(int)
    out = ref[ref["mun6"].isin(ids)][["mun6", "latitude", "longitude"]]
    assert len(out) == ids.nunique(), "mun6 da lista final sem coordenada"
    return out


def _in_range(e: int) -> bool:
    """Semana entre 1/nov do ano anterior e a semana 35 de um dos anos do estudo."""
    return any(e // 100 == y and e % 100 <= 35 or
               e // 100 == y - 1 and week_start(e) >= date(y - 1, 11, 1) for y in YEARS)


def build(test: bool) -> pd.DataFrame:
    """Agrega os JSON diários em cache/weather_power_weekly.parquet (só semanas com 7 dias)."""
    frames = []
    for m in _munis(test)["mun6"]:
        p = RAW / f"{m}.json"
        if p.exists():
            d = pd.DataFrame(json.loads(p.read_text())).rename(columns=PARAMS)
            d["mun6"] = m
            frames.append(d.rename_axis("day").reset_index())
    d = pd.concat(frames, ignore_index=True)
    d[list(PARAMS.values())] = d[list(PARAMS.values())].mask(lambda x: x <= -999, np.nan)
    days = {s: epiweek(date(int(s[:4]), int(s[4:6]), int(s[6:]))) for s in d["day"].unique()}
    d["epiweek"] = d["day"].map(days)
    d["wet"] = (d["precip_mm"] >= 1).where(d["precip_mm"].notna())  # dia com chuva >= 1 mm
    g = d.groupby(["mun6", "epiweek"])
    w = pd.DataFrame({
        "precip_mm": g["precip_mm"].sum(min_count=7),  # NaN se faltar qualquer dia
        "temp_mean": g["temp_mean"].mean(), "temp_max": g["temp_max"].max(),
        "temp_min": g["temp_min"].min(), "rh_mean": g["rh_mean"].mean(),
        "dewpoint_mean": g["dewpoint_mean"].mean(), "wind_mean": g["wind_mean"].mean(),
        "radiation_mean": g["radiation_mean"].mean(),
        "precip_days": g["wet"].sum(min_count=7), "precip_max_day": g["precip_mm"].max(),
        "n": g["day"].count(),
    }).reset_index()
    w = w[w.pop("n") == 7]
    if not FINAL:
        w = w[w["epiweek"].map(_in_range)]
    w["station_dist_km"] = 0.0
    name = "weather_power_final_weekly" if FINAL else "weather_power_weekly"
    out = CACHE / (f"{name}_test.parquet" if test else f"{name}.parquet")
    w.to_parquet(out, index=False)
    return w


def compare(w: pd.DataFrame) -> None:
    """Correlação semanal 2026 (semanas 01..35): POWER x INMET e POWER x Open-Meteo (teste)."""
    for name, f in [("INMET", "weather_weekly.parquet"), ("OM", "weather_om_weekly_test.parquet")]:
        o = pd.read_parquet(CACHE / f)
        j = w.merge(o, on=["mun6", "epiweek"], suffixes=("_pw", "_o"))
        j = j[(j["epiweek"] >= 202601) & (j["epiweek"] <= 202635) & j["mun6"].isin(TEST_MUN)]
        for m, g in j.groupby("mun6"):
            print(name, m, f"n={g['precip_mm_o'].notna().sum()}",
                  f"r_precip={g['precip_mm_pw'].corr(g['precip_mm_o']):.2f}",
                  f"r_temp={g['temp_mean_pw'].corr(g['temp_mean_o']):.2f}",
                  f"precip_tot pw/o={g['precip_mm_pw'].sum():.0f}/{g['precip_mm_o'].sum():.0f}",
                  f"temp pw/o={g['temp_mean_pw'].mean():.1f}/{g['temp_mean_o'].mean():.1f}")


if __name__ == "__main__":
    test = "--test" in sys.argv
    if "--final" in sys.argv:
        FINAL, END, RAW = True, FINAL_END, CACHE / "power_raw_final"
        LOG = RAW / "progress.log"
    if "download" in sys.argv:
        download(test)
    if "build" in sys.argv:
        w = build(test)
        print(w.shape, w["mun6"].nunique(), w["epiweek"].nunique(),
              w.isna().mean().round(4).to_dict())
        if not FINAL:
            compare(w)
        print("semanas:", w["epiweek"].min(), "..", w["epiweek"].max())
