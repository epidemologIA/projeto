"""Baixa estimativas de população municipal do IBGE (SIDRA agregado 6579, variável 9324)
→ cache/population.parquet (mun6, year, pop). Só a consulta pública, nada é enviado."""
import json
import urllib.request
from pathlib import Path

import pandas as pd

YEARS = [2017, 2018, 2019, 2020, 2021, 2024, 2025, 2026]
URL = ("https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/{y}/variaveis/9324"
       "?localidades=N6%5Ball%5D")


def build(cache_dir="cache"):
    rows = []
    for y in YEARS:
        with urllib.request.urlopen(URL.format(y=y), timeout=120) as r:
            series = json.load(r)[0]["resultados"][0]["series"]
        for s in series:
            v = s["serie"][str(y)]
            if v.isdigit():
                rows.append((int(s["localidade"]["id"]) // 10, y, int(v)))
        print(y, len(series))
    df = pd.DataFrame(rows, columns=["mun6", "year", "pop"])
    out = Path(cache_dir) / "population.parquet"
    df.to_parquet(out, index=False)
    print(f"{len(df)} linhas -> {out}")


if __name__ == "__main__":
    build()
