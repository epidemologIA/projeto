# ml-train — arbovirus early-warning model comparison

Goal: find which **model** (GRU, LSTM, Random Forest, XGBoost) and which **dataset combination**
best forecasts arbovirus cases (dengue + chikungunya + zika) 2 weeks ahead, per municipality.

Datasets (raw, read-only): `/home/forge/prog/projects/hackathon/dados/data/`
1. **cases** — SINAN notifications (`dengue/`, `chikungunya/`, `zika/` *.csv.zip)
2. **drugs** — ANVISA SNGPC pharmacy sales (`anvisa/EDA_Industrializados_YYYYMM.csv`, `;`-sep, latin1, ~800 MB/month, monthly, municipality *name* + UF)
3. **weather** — INMET hourly station data (`inet/2026/*.CSV`, `;`-sep, latin1, decimal comma, 8 header lines with station lat/lon)

Only **2026 (Jan–Oct)** has all three, so every comparison uses 2026 data.

## Shared keys / helpers
- `mun6` int — first 6 digits of IBGE municipality code (SINAN `ID_MN_RESI` format).
- `epiweek` int `YYYYWW` — MMWR epi week, use `epiweek.py` (`epiweek(date)`, `week_start(yyyyww)`).
- `ref/municipios.csv` (codigo_ibge 7-digit, nome, latitude, longitude, codigo_uf), `ref/estados.csv` (codigo_uf, uf sigla; file has a UTF-8 BOM).
- Python env: `uv run --no-sync` inside `ml-train/` (NEVER plain `uv run`/`uv sync`: it re-downloads torch) (duckdb, polars, pandas, torch, xgboost, sklearn installed). **Do not `uv add`** — ask the supervisor.
- Machine: 15 GB RAM (~8 free), 20 cores, RTX 3050 4 GB. DuckDB: `SET memory_limit='4GB'; SET threads=8`.

## Cache contracts (`ml-train/cache/`, parquet)
| file | owner | columns |
|---|---|---|
| `cases_weekly.parquet` | etl_cases.py | mun6, epiweek, dengue, chik, zika (int counts, discarded cases removed) |
| `weather_weekly.parquet` | etl_weather.py | mun6, epiweek, precip_mm, temp_mean, temp_max, temp_min, rh_mean, station_dist_km |
| `drugs_monthly.parquet` | etl_drugs.py | mun6, year, month, + drug feature columns prefixed `drug_` |
| `panel.parquet` | build_panel.py | mun6, uf, epiweek, cases_*, weather cols, drug_* (lagged: month fully closed before the week starts) |

## Modeling protocol (`01_model_comparison.ipynb`)
- Sample unit `(mun6, t)`; input window W=8 weeks; target `log1p(total cases at t+2)`.
- Combos: every non-empty subset of {cases, drugs, weather} (7) + a calendar-only baseline. Week-of-year sin/cos in all.
- ~10k samples: random municipalities (with ≥20 cases in 2026, weather + drug data), all their valid weeks.
- Temporal split: train t ≤ 202630 (last 4 train weeks = val for early stopping), test t ≥ 202633 (2-week gap = horizon, no leakage).
- 3 seeds. Metrics: MAE, RMSE, R² (log scale), PR-AUC for *surge* (cases(t+2) ≥ 1.5×mean(t-3..t) and ≥ 5).
- Outputs: `artifacts/results.csv`, `artifacts/summary.csv`, heatmap plots, `artifacts/summary.md`.

## Conventions (match `backend` branch)
- Own folder + `pyproject.toml`, ruff `line-length = 100`.
- Comments, docstrings and notebook markdown in **pt-BR**; identifiers may stay short English/pt.
- Notebooks run headless with `uv run python run_notebook.py <nb>.ipynb`; plots saved as PNG (matplotlib Agg).

## Weekly cadence (user requirement)
Everything is aggregated to **epi weeks**: the model runs once a week and says, per municipality,
whether there is an indication of an epidemic (surge) in the next weeks.
- Hourly/daily INMET → weekly sums (rain) / means / max / min.
- SINAN daily onset dates → weekly counts (`SEM_PRI`).
- ANVISA has only year+month (no day) → each week takes the last month fully closed before it starts
  (this is the real availability; no future leakage).

## v2 — multi-year protocol (user request, supersedes the 2026-only sample)
- Years: **2017, 2018, 2019, 2020, 2021, 2026**, same months each year: target weeks in **Jan–Aug**
  (epi weeks 01..35). Window t-7..t may reach into the previous December.
- **~100k samples** = a FIXED list of ~560 municipalities (`cache/sample_municipalities.csv`, column mun6),
  every valid (mun6, t) of every year. Same municipalities and same samples for all combos.
- Split by year: train 2017–2020, val 2021 (early stopping + F1 threshold), test 2026.
- Weather v2 = **Open-Meteo archive (ERA5)** daily per municipality centroid, all years (INMET only has 2026),
  `cache/weather_om_weekly.parquet` same columns as weather_weekly (station_dist_km = 0).
- Drugs: last fully closed month before the week. Missing months (Dec 2016, Dec 2025) → those windows are
  dropped for all combos (same samples everywhere).
- Target `delta` (y − log1p(cases_t)) and `level` both reported; persistence baseline always.
- Artifacts: `artifacts_v2/` (level) and `artifacts_v2_delta/`.

## v3 — final protocol (supersedes v1/v2 in `01_model_comparison.ipynb`)
- Panel: `uv run --no-sync python build_panel.py v3` → `cache/panel_v3.parquet` (560 sample municipalities ×
  weeks of 2017–2021 + 2026, each from early Nov of the previous year). Weather = NASA POWER
  (`weather_power_weekly.parquet`); population = IBGE SIDRA 6579 (`population.py` → `population.parquet`,
  nearest year); nowcast = `cases_known.parquet` (known_d0..d8).
- Split by target year: train 2017–2019, val 2020 (early stopping + F1 threshold), test 2021; target weeks
  01..35. Extra report: 2026 only for combos without drugs (no 2025 drug data), same trained models.
- Groups: cases (nowcast: week t-k uses known_d{k}; log1p dengue/chik/zika/total, log1p incidence, trend;
  + final-count shares hosp/grave/artralgia/exantema/febre/child/imported/lab_tested), drugs (`drel_*`:
  share / age / log total minus trailing 12-closed-month mean, ≥ 6 months, else window dropped), weather
  (all POWER columns). Context always: week-of-year sin/cos, log pop, macro-region. Assert: no feature of a
  group leaks into a combo without it.
- Task 1 (main): `outbreak(t+2)` = final weekly incidence > max(mean + 2·sd of 2017–2019 weekly incidence,
  10/100k) per municipality; RF/XGB classifiers, GRU/LSTM BCE + pos_weight; PR-AUC, ROC-AUC, F1 (val
  threshold), base rate; persistence = outbreak(t) from known_d0.
- Task 2: regression `delta` = log1p(final cases t+2) − log1p(known_d0 at t); MAE + skill vs persistence;
  relative surge PR-AUC as secondary.
- 3 seeds, XGB gain importance (all combos/tasks) + plots; artifacts in `artifacts_v3/`.
