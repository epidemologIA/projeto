# Treino final — 3 modelos (gerado automaticamente)

Painel `cache/panel_final.parquet` · 2409 municípios · 852786 janelas · seeds [0, 1, 2] · smoke False. Treino 2017–2019, val 2020, teste 2021 (ano inteiro, t = 202052..202150), extra 2026 (alvo ≤ 202642).

Janelas por conjunto (com/sem remédio — o RF só usa as com remédio):

| conjunto | sem remédio | com remédio |
|---|---|---|
| treino | 113609 | 259786 |
| val | 12317 | 115360 |
| teste 2021 | 13668 | 111600 |
| 2025 (deploy) | 125268 | 0 |
| 2026 | 85955 | 15223 |

## Tarefa 1 — outbreak(t+2) (principal)

### (b) teste comum 2021 — janelas com remédio (comparação justa)

| modelo | combo | pr_auc | roc_auc | f1 | base_rate | n |
|---|---|---|---|---|---|---|
| Persistence | — | 0.375 | 0.701 | 0.546 | 0.065 | 111600 |
| RF | cases+drugs+weather | 0.559 ± 0.000 | 0.925 | 0.519 | 0.065 | 111600 |
| GRU | cases+weather | 0.584 ± 0.004 | 0.927 | 0.551 | 0.065 | 111600 |
| XGB | cases+weather | 0.584 ± 0.001 | 0.930 | 0.555 | 0.065 | 111600 |

### (a) cada modelo no seu teste 2021 completo

| modelo | combo | pr_auc | roc_auc | f1 | base_rate | n |
|---|---|---|---|---|---|---|
| Persistence | — | 0.370 | 0.700 | 0.542 | 0.064 | 125268 |
| RF | cases+drugs+weather | 0.559 ± 0.000 | 0.925 | 0.519 | 0.065 | 111600 |
| GRU | cases+weather | 0.576 ± 0.004 | 0.925 | 0.545 | 0.064 | 125268 |
| XGB | cases+weather | 0.578 ± 0.001 | 0.929 | 0.551 | 0.064 | 125268 |

### (c) 2026 — GRU/XGB (mesmos modelos)

| modelo | combo | pr_auc | roc_auc | f1 | base_rate | n |
|---|---|---|---|---|---|---|
| Persistence | — | 0.308 | 0.680 | 0.488 | 0.067 | 101178 |
| GRU | cases+weather | 0.475 ± 0.011 | 0.882 | 0.481 | 0.067 | 101178 |
| XGB | cases+weather | 0.471 ± 0.002 | 0.885 | 0.477 | 0.067 | 101178 |

## Tarefa 2 — regressão delta

### (b) teste comum 2021 — janelas com remédio (comparação justa)

| modelo | combo | mae | skill | n |
|---|---|---|---|---|
| Persistence | — | 0.362 | 0.000 | 111600 |
| RF | cases+drugs+weather | 0.360 ± 0.000 | 0.007 | 111600 |
| GRU | cases+weather | 0.339 ± 0.006 | 0.064 | 111600 |
| XGB | cases+weather | 0.340 ± 0.000 | 0.062 | 111600 |

### (a) cada modelo no seu teste 2021 completo

| modelo | combo | mae | skill | n |
|---|---|---|---|---|
| Persistence | — | 0.352 | 0.000 | 125268 |
| RF | cases+drugs+weather | 0.360 ± 0.000 | 0.007 | 111600 |
| GRU | cases+weather | 0.336 ± 0.007 | 0.045 | 125268 |
| XGB | cases+weather | 0.335 ± 0.000 | 0.046 | 125268 |

### (c) 2026 — GRU/XGB (mesmos modelos)

| modelo | combo | mae | skill | n |
|---|---|---|---|---|
| Persistence | — | 0.423 | 0.000 | 101178 |
| GRU | cases+weather | 0.397 ± 0.004 | 0.063 | 101178 |
| XGB | cases+weather | 0.393 ± 0.000 | 0.072 | 101178 |

## Tempo e memória por run

| tarefa | modelo | iter/épocas (mediana) | treino | s (média) | pico RSS GB |
|---|---|---|---|---|---|
| clf | GRU | 2 | 373395 | 14 | 5.5 |
| clf | RF | 300 | 259786 | 60 | 5.5 |
| clf | XGB | 148 | 373395 | 15 | 5.5 |
| reg | GRU | 7 | 373395 | 20 | 5.7 |
| reg | RF | 300 | 259786 | 44 | 5.6 |
| reg | XGB | 746 | 373395 | 29 | 5.7 |

## Modelos de deploy (`models/`)

| tarefa | modelo | arquivo | MB | iter/épocas | janelas |
|---|---|---|---|---|---|
| clf | RF | `models/rf_clf.joblib` | 24.2 | 300 | 501969 |
| clf | GRU | `models/gru_clf.pt` | 0.2 | 2 | 852786 |
| clf | XGB | `models/xgb_clf.json` | 1.2 | 148 | 852786 |
| reg | RF | `models/rf_reg.joblib` | 67.7 | 300 | 501969 |
| reg | GRU | `models/gru_reg.pt` | 0.2 | 7 | 852786 |
| reg | XGB | `models/xgb_reg.json` | 5.4 | 746 | 852786 |

## Importância (XGBoost, ganho)

### Top 10 features — XGB `clf`

| feature | grupo | ganho |
|---|---|---|
| l_incidence | casos | 0.239 ± 0.012 |
| woy_sin | contexto | 0.076 ± 0.004 |
| l_cases_total | casos | 0.062 ± 0.017 |
| woy_cos | contexto | 0.059 ± 0.007 |
| dewpoint_mean | clima | 0.057 ± 0.001 |
| trend | casos | 0.046 ± 0.004 |
| sh_n_exantema | casos | 0.043 ± 0.002 |
| log_pop | contexto | 0.041 ± 0.003 |
| sh_n_febre | casos | 0.037 ± 0.003 |
| sh_n_lab_tested | casos | 0.033 ± 0.002 |

### Top 10 features — XGB `reg`

| feature | grupo | ganho |
|---|---|---|
| woy_cos | contexto | 0.153 ± 0.006 |
| trend | casos | 0.107 ± 0.008 |
| sh_n_febre | casos | 0.056 ± 0.014 |
| l_incidence | casos | 0.056 ± 0.001 |
| sh_n_lab_tested | casos | 0.049 ± 0.005 |
| dewpoint_mean | clima | 0.045 ± 0.003 |
| log_pop | contexto | 0.042 ± 0.002 |
| sh_n_exantema | casos | 0.042 ± 0.001 |
| l_cases_total | casos | 0.041 ± 0.006 |
| reg_3 | contexto | 0.031 ± 0.003 |

## Previsão por município (deploy)

Intervalo 10–90% = quantis dos resíduos do XGB delta na validação 2020 (log1p [-0.520, +0.660]); cobertura empírica no teste 2021: **83.1%** (nominal 80%). Hoje = SE 202642; previsão para t+2.

### 250750 — `previsao_250750.png`

| semana | tipo | casos | intervalo | media_hist | variacao_vs_media_% | prob_surto_t+2 |
|---|---|---|---|---|---|---|
| 202642 | observado (hoje) | 100.0 |  | 98.66666666666667 | 1.0 |  |
| 202644 | previsto t+2 | 81.9 | 48.3–159.4 | 92.5 | -11.0 | 11% |

### 520450 — `previsao_520450.png`

| semana | tipo | casos | intervalo | media_hist | variacao_vs_media_% | prob_surto_t+2 |
|---|---|---|---|---|---|---|
| 202642 | observado (hoje) | 3.0 |  | 2.3333333333333335 | 29.0 |  |
| 202644 | previsto t+2 | 3.1 | 1.4–6.9 | 3.0 | 3.0 | 1% |

### 521190 — `previsao_521190.png`

| semana | tipo | casos | intervalo | media_hist | variacao_vs_media_% | prob_surto_t+2 |
|---|---|---|---|---|---|---|
| 202642 | observado (hoje) | 15.0 |  | 14.833333333333334 | 1.0 |  |
| 202644 | previsto t+2 | 17.0 | 9.7–33.8 | 20.5 | -17.0 | 6% |

## Recomendação

No teste comum 2021 o melhor alerta de surto é **GRU** (`cases+weather`, PR-AUC 0.584 vs persistência 0.375). Ver também (a) e (c): GRU/XGB rodam em toda semana/município (não dependem do remédio), o RF só onde há 6+ meses de dados de remédio.
