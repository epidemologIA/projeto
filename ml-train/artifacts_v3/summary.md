# Resumo — comparação de modelos v3 (gerado automaticamente)

Painel `cache/panel_v3.parquet` · seeds [0, 1, 2] · smoke False · 87753 amostras de 560 municípios — treino 33478 (alvos 2018–2019; 2017 sem 6 meses de histórico de remédios), val 16912 (2020), teste 17763 (2021), extra 19600 (2026).

Semanas de teste: t = 202052..202133 (alvo t+2 nas semanas 01...35 de 2021). Amostras por ano do alvo: 2018: 16692, 2019: 16786, 2020: 16912, 2021: 17763, 2026: 19600.

Features de casos são *nowcast* (conhecidas em t: a semana t-k usa `known_d{k}`); alvo e rótulos usam a contagem final. Janelas sem dado de remédio (ex. 2017 sem 6 meses de histórico) caem para todos os combos.

## Tarefa 1 — surto epidêmico `outbreak(t+2)` (principal)

Limiar por município = max(média + 2·dp da incidência semanal em 2017–2019, 10/100 mil). Taxa-base no teste: 8.3%.

- **Melhor**: `cases+drugs+weather` + **RF** — PR-AUC 0.618 ± 0.002, ROC-AUC 0.917, F1 0.553
- Persistência (outbreak(t) com casos conhecidos): PR-AUC 0.394, ROC-AUC 0.704, F1 0.554

Δpr_auc = combo − `cases` (positivo = melhor).

| combo | RF | XGB | GRU | LSTM |
|---|---|---|---|---|
| cases+drugs | +0.020 | +0.009 | +0.004 | -0.002 |
| cases+weather | +0.047 | +0.055 | +0.032 | +0.035 |
| cases+drugs+weather | +0.060 | +0.054 | +0.027 | +0.022 |

| combo | modelo | PR-AUC | ROC-AUC | F1 |
|---|---|---|---|---|
| cases+drugs+weather | RF | 0.618 ± 0.002 | 0.917 | 0.553 |
| cases+weather | GRU | 0.614 ± 0.006 | 0.917 | 0.566 |
| cases+drugs+weather | GRU | 0.610 ± 0.001 | 0.916 | 0.548 |
| cases+weather | XGB | 0.610 ± 0.005 | 0.917 | 0.566 |
| cases+drugs+weather | XGB | 0.608 ± 0.001 | 0.919 | 0.558 |
| cases+weather | RF | 0.605 ± 0.001 | 0.916 | 0.566 |
| cases+weather | LSTM | 0.605 ± 0.009 | 0.906 | 0.553 |
| cases+drugs+weather | LSTM | 0.592 ± 0.012 | 0.909 | 0.515 |
| cases+drugs | GRU | 0.586 ± 0.012 | 0.908 | 0.558 |
| cases | GRU | 0.582 ± 0.003 | 0.908 | 0.564 |
| cases+drugs | RF | 0.578 ± 0.001 | 0.914 | 0.553 |
| cases | LSTM | 0.570 ± 0.002 | 0.907 | 0.543 |
| cases+drugs | LSTM | 0.569 ± 0.003 | 0.905 | 0.513 |
| cases+drugs | XGB | 0.564 ± 0.003 | 0.915 | 0.553 |
| cases | RF | 0.558 ± 0.001 | 0.911 | 0.557 |
| cases | XGB | 0.555 ± 0.001 | 0.912 | 0.550 |
| naive | Persistence | 0.394 ± 0.000 | 0.704 | 0.554 |
| weather | LSTM | 0.136 ± 0.003 | 0.686 | 0.225 |
| weather | GRU | 0.135 ± 0.004 | 0.682 | 0.222 |
| drugs+weather | GRU | 0.134 ± 0.001 | 0.686 | 0.221 |
| drugs+weather | LSTM | 0.131 ± 0.002 | 0.686 | 0.216 |
| weather | XGB | 0.131 ± 0.000 | 0.682 | 0.214 |
| drugs+weather | XGB | 0.129 ± 0.001 | 0.681 | 0.212 |
| calendar | LSTM | 0.128 ± 0.003 | 0.668 | 0.216 |
| drugs+weather | RF | 0.128 ± 0.000 | 0.668 | 0.211 |
| drugs | RF | 0.127 ± 0.001 | 0.653 | 0.208 |
| weather | RF | 0.126 ± 0.001 | 0.660 | 0.204 |
| calendar | GRU | 0.126 ± 0.004 | 0.665 | 0.211 |
| drugs | GRU | 0.124 ± 0.004 | 0.663 | 0.206 |
| calendar | XGB | 0.124 ± 0.002 | 0.660 | 0.202 |
| calendar | RF | 0.121 ± 0.000 | 0.633 | 0.187 |
| drugs | XGB | 0.120 ± 0.002 | 0.641 | 0.196 |
| drugs | LSTM | 0.119 ± 0.002 | 0.649 | 0.202 |

## Tarefa 2 — regressão `delta` (escala log1p)

- **Melhor**: `cases+drugs+weather` + **XGB** — MAE 0.371 ± 0.000 (skill +0.074)
- Persistência (casos conhecidos em t): MAE 0.401, PR-AUC surto relativo 0.104

Skill = 1 − MAE/MAE_persistência (melhor combo de cada modelo):

- **RF** (`cases`): +0.043
- **XGB** (`cases+drugs+weather`): +0.074
- **GRU** (`cases+weather`): +0.061
- **LSTM** (`cases`): +0.069

Δmae = combo − `cases` (negativo = melhor).

| combo | RF | XGB | GRU | LSTM |
|---|---|---|---|---|
| cases+drugs | +0.008 | +0.002 | +0.001 | +0.008 |
| cases+weather | +0.006 | -0.001 | -0.001 | +0.006 |
| cases+drugs+weather | +0.008 | -0.001 | +0.008 | +0.005 |

Obs.: log1p(casos conhecidos em t) é somado de volta em todo combo; nos combos sem `cases` o modelo vira "persistência + correção por remédios/clima".

| combo | modelo | MAE | skill | PR-AUC surto | F1 surto |
|---|---|---|---|---|---|
| cases+drugs+weather | XGB | 0.371 ± 0.000 | +0.074 | 0.334 | 0.395 |
| cases+weather | XGB | 0.371 ± 0.000 | +0.074 | 0.340 | 0.399 |
| cases | XGB | 0.372 ± 0.000 | +0.071 | 0.349 | 0.409 |
| cases | LSTM | 0.373 ± 0.010 | +0.069 | 0.290 | 0.365 |
| cases+drugs | XGB | 0.374 ± 0.001 | +0.066 | 0.328 | 0.395 |
| cases+weather | GRU | 0.376 ± 0.010 | +0.061 | 0.296 | 0.366 |
| cases | GRU | 0.378 ± 0.011 | +0.058 | 0.304 | 0.366 |
| cases+drugs+weather | LSTM | 0.379 ± 0.003 | +0.055 | 0.290 | 0.348 |
| cases+weather | LSTM | 0.379 ± 0.005 | +0.055 | 0.266 | 0.335 |
| cases+drugs | GRU | 0.379 ± 0.010 | +0.054 | 0.270 | 0.337 |
| cases+drugs | LSTM | 0.381 ± 0.001 | +0.049 | 0.259 | 0.338 |
| cases | RF | 0.384 ± 0.000 | +0.043 | 0.325 | 0.371 |
| cases+drugs+weather | GRU | 0.386 ± 0.008 | +0.037 | 0.286 | 0.356 |
| cases+weather | RF | 0.389 ± 0.000 | +0.028 | 0.316 | 0.383 |
| cases+drugs | RF | 0.391 ± 0.000 | +0.023 | 0.297 | 0.351 |
| cases+drugs+weather | RF | 0.392 ± 0.001 | +0.022 | 0.308 | 0.370 |
| naive | Persistence | 0.401 ± 0.000 | +0.000 | 0.104 | 0.240 |
| drugs+weather | LSTM | 0.441 ± 0.010 | -0.101 | 0.167 | 0.240 |
| weather | LSTM | 0.444 ± 0.006 | -0.107 | 0.168 | 0.243 |
| drugs+weather | GRU | 0.446 ± 0.012 | -0.113 | 0.162 | 0.237 |
| drugs | LSTM | 0.449 ± 0.005 | -0.120 | 0.153 | 0.236 |
| weather | GRU | 0.449 ± 0.004 | -0.121 | 0.165 | 0.241 |
| weather | XGB | 0.450 ± 0.001 | -0.124 | 0.153 | 0.234 |
| drugs+weather | RF | 0.451 ± 0.001 | -0.124 | 0.150 | 0.229 |
| drugs+weather | XGB | 0.451 ± 0.003 | -0.125 | 0.148 | 0.220 |
| calendar | LSTM | 0.451 ± 0.004 | -0.126 | 0.160 | 0.231 |
| weather | RF | 0.452 ± 0.000 | -0.128 | 0.154 | 0.218 |
| drugs | RF | 0.452 ± 0.000 | -0.129 | 0.143 | 0.222 |
| drugs | GRU | 0.453 ± 0.002 | -0.131 | 0.152 | 0.227 |
| calendar | XGB | 0.458 ± 0.001 | -0.142 | 0.145 | 0.224 |
| calendar | GRU | 0.461 ± 0.002 | -0.151 | 0.158 | 0.224 |
| drugs | XGB | 0.462 ± 0.002 | -0.152 | 0.137 | 0.219 |
| calendar | RF | 0.472 ± 0.000 | -0.177 | 0.127 | 0.204 |

## Extra — 2026 (sem remédios; mesmos modelos)

19600 amostras, t = 202552..202633, taxa-base outbreak 7.4%.

| combo | modelo | PR-AUC outbreak | ROC-AUC | MAE delta | skill |
|---|---|---|---|---|---|
| cases+weather | GRU | 0.476 | 0.867 | 0.421 | +0.002 |
| cases | GRU | 0.462 | 0.863 | 0.415 | +0.015 |
| cases+weather | RF | 0.456 | 0.872 | 0.424 | -0.006 |
| cases+weather | XGB | 0.449 | 0.872 | 0.409 | +0.031 |
| cases+weather | LSTM | 0.447 | 0.859 | 0.425 | -0.007 |
| cases | RF | 0.445 | 0.867 | 0.417 | +0.012 |
| cases | XGB | 0.442 | 0.869 | 0.408 | +0.033 |
| cases | LSTM | 0.440 | 0.864 | 0.412 | +0.024 |
| naive | Persistence | 0.329 | 0.691 | 0.422 | +0.000 |
| weather | XGB | 0.115 | 0.653 | 0.469 | -0.111 |
| weather | RF | 0.108 | 0.634 | 0.471 | -0.118 |
| calendar | LSTM | 0.106 | 0.649 | 0.465 | -0.103 |
| calendar | GRU | 0.105 | 0.642 | 0.475 | -0.126 |
| weather | LSTM | 0.104 | 0.651 | 0.467 | -0.106 |
| weather | GRU | 0.104 | 0.650 | 0.473 | -0.122 |
| calendar | XGB | 0.103 | 0.636 | 0.472 | -0.120 |
| calendar | RF | 0.097 | 0.603 | 0.484 | -0.149 |

## Importância de features (XGBoost, ganho)

### Top 10 features — XGBoost, tarefa `clf`, combo `cases+drugs+weather`

Fração do ganho somada nas 8 defasagens, média ± dp entre seeds.

| feature | grupo | ganho |
|---|---|---|
| l_incidence | casos | 0.125 ± 0.011 |
| woy_sin | contexto | 0.058 ± 0.002 |
| dewpoint_mean | clima | 0.058 ± 0.005 |
| l_cases_total | casos | 0.049 ± 0.029 |
| trend | casos | 0.035 ± 0.000 |
| sh_n_exantema | casos | 0.035 ± 0.001 |
| sh_n_lab_tested | casos | 0.032 ± 0.004 |
| sh_n_febre | casos | 0.031 ± 0.001 |
| log_pop | contexto | 0.027 ± 0.002 |
| l_dengue | casos | 0.026 ± 0.005 |

### Top 10 features — XGBoost, tarefa `reg`, combo `cases+drugs+weather`

Fração do ganho somada nas 8 defasagens, média ± dp entre seeds.

| feature | grupo | ganho |
|---|---|---|
| woy_cos | contexto | 0.098 ± 0.013 |
| l_incidence | casos | 0.049 ± 0.002 |
| dewpoint_mean | clima | 0.048 ± 0.001 |
| trend | casos | 0.046 ± 0.002 |
| sh_n_lab_tested | casos | 0.045 ± 0.004 |
| sh_n_febre | casos | 0.035 ± 0.002 |
| log_pop | contexto | 0.035 ± 0.003 |
| sh_n_exantema | casos | 0.034 ± 0.001 |
| l_cases_total | casos | 0.032 ± 0.004 |
| temp_mean | clima | 0.024 ± 0.001 |

## Recomendação

Seguir **RF + `cases+drugs+weather`** para o alerta semanal de surto (PR-AUC 0.618 vs persistência 0.394; taxa-base 8.3%). Na regressão o melhor é **XGB + `cases+drugs+weather`** (skill +0.074 vs persistência).
