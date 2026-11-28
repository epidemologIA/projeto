# Treino final — ablação A/B/C + deploy (gerado automaticamente)

Painel `cache/panel_final.parquet` · 2409 municípios · 1230999 janelas · seeds [0, 1, 2] · smoke False. Validação 2023; teste 2021, 2024, 2025, 2026 (por ano e agregado). Limiar de surto ajustado em 2017–2019.

Rótulo de surto: incidência > max(média + 2·dp, 10/100 mil) **e** ≥ 5 casos em t+2. Taxa-base 2017–2026: 9.37% sem a exigência de casos → **8.02%** com ela.

Variantes: **A** = amostra, treino 2017, 2018, 2019; **B** = todos, treino 2017, 2018, 2019; **C** = todos, treino 2017, 2018, 2019, 2020, 2022.

Janelas por ano do alvo:

| ano | amostra (560) | demais |
|---|---|---|
| 2017 | 28560 | 94299 |
| 2018 | 29120 | 96148 |
| 2019 | 29120 | 96148 |
| 2020 | 29680 | 97997 |
| 2021 | 29120 | 96148 |
| 2022 | 29120 | 96148 |
| 2023 | 29120 | 96148 |
| 2024 | 29120 | 96148 |
| 2025 | 29680 | 97997 |
| 2026 | 23520 | 77658 |

## Ablação — surto t+2 (agregado dos anos de teste)

Colunas: PR-AUC (todos / onset / continuação), ROC-AUC, F1 e MCC no limiar da validação, recall no top-k (k = taxa-base), Brier. Média ± dp de 3 seeds.

### (i) teste dos 560 municípios da amostra

| variante | modelo | treino | pr_auc (todos) | pr_auc (onset) | pr_auc (continuacao) | roc_auc (todos) | f1@val (todos) | mcc@val (todos) | recall@topk (todos) | brier (todos) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | Persistence | — | 0.535 | 0.027 | 0.843 | 0.776 | 0.682 | 0.673 | 0.578 | 0.055 |
| A | XGB | 86800 | 0.704 ± 0.002 | 0.179 ± 0.001 | 0.908 ± 0.001 | 0.935 ± 0.001 | 0.640 ± 0.009 | 0.601 ± 0.006 | 0.644 ± 0.002 | 0.060 ± 0.001 |
| A | GRU | 86800 | 0.719 ± 0.005 | 0.179 ± 0.002 | 0.916 ± 0.004 | 0.933 ± 0.004 | 0.654 ± 0.005 | 0.615 ± 0.005 | 0.655 ± 0.004 | 0.116 ± 0.001 |
| B | XGB | 373395 | 0.711 ± 0.004 | 0.181 ± 0.004 | 0.910 ± 0.001 | 0.932 ± 0.003 | 0.644 ± 0.002 | 0.603 ± 0.001 | 0.644 ± 0.001 | 0.056 ± 0.000 |
| B | GRU | 373395 | 0.725 ± 0.004 | 0.175 ± 0.002 | 0.918 ± 0.003 | 0.935 ± 0.001 | 0.660 ± 0.003 | 0.620 ± 0.004 | 0.659 ± 0.004 | 0.119 ± 0.005 |
| C | XGB | 626340 | 0.773 ± 0.001 | 0.210 ± 0.004 | 0.925 ± 0.000 | 0.954 ± 0.000 | 0.686 ± 0.002 | 0.653 ± 0.002 | 0.691 ± 0.001 | 0.047 ± 0.000 |
| C | GRU | 626340 | 0.756 ± 0.007 | 0.191 ± 0.009 | 0.923 ± 0.002 | 0.947 ± 0.002 | 0.671 ± 0.003 | 0.639 ± 0.004 | 0.680 ± 0.005 | 0.093 ± 0.001 |

### (ii) teste dos 2.409 municípios

| variante | modelo | treino | pr_auc (todos) | pr_auc (onset) | pr_auc (continuacao) | roc_auc (todos) | f1@val (todos) | mcc@val (todos) | recall@topk (todos) | brier (todos) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | Persistence | — | 0.520 | 0.027 | 0.838 | 0.768 | 0.671 | 0.663 | 0.563 | 0.055 |
| A | XGB | 86800 | 0.695 ± 0.002 | 0.176 ± 0.000 | 0.905 ± 0.001 | 0.935 ± 0.001 | 0.635 ± 0.009 | 0.596 ± 0.007 | 0.639 ± 0.003 | 0.059 ± 0.000 |
| A | GRU | 86800 | 0.708 ± 0.004 | 0.174 ± 0.001 | 0.912 ± 0.004 | 0.931 ± 0.004 | 0.647 ± 0.004 | 0.608 ± 0.004 | 0.648 ± 0.003 | 0.118 ± 0.002 |
| B | XGB | 373395 | 0.703 ± 0.003 | 0.176 ± 0.004 | 0.907 ± 0.001 | 0.932 ± 0.003 | 0.640 ± 0.003 | 0.599 ± 0.003 | 0.640 ± 0.003 | 0.055 ± 0.000 |
| B | GRU | 373395 | 0.717 ± 0.003 | 0.174 ± 0.000 | 0.913 ± 0.003 | 0.935 ± 0.001 | 0.654 ± 0.003 | 0.614 ± 0.003 | 0.654 ± 0.002 | 0.120 ± 0.005 |
| C | XGB | 626340 | 0.762 ± 0.002 | 0.203 ± 0.002 | 0.921 ± 0.001 | 0.952 ± 0.001 | 0.680 ± 0.002 | 0.647 ± 0.002 | 0.684 ± 0.002 | 0.046 ± 0.000 |
| C | GRU | 626340 | 0.748 ± 0.008 | 0.187 ± 0.008 | 0.921 ± 0.002 | 0.946 ± 0.002 | 0.668 ± 0.003 | 0.635 ± 0.006 | 0.674 ± 0.006 | 0.095 ± 0.001 |

## Ablação — regressão delta (MAE log1p, skill vs persistência)

### (i) amostra

| variante | modelo | treino | mae (todos) | skill (todos) |
|---|---|---|---|---|
| P | Persistence | — | 0.439 | 0.000 |
| A | XGB | 86800 | 0.393 ± 0.000 | 0.105 ± 0.001 |
| A | GRU | 86800 | 0.396 ± 0.003 | 0.098 ± 0.008 |
| B | XGB | 373395 | 0.388 ± 0.000 | 0.116 ± 0.001 |
| B | GRU | 373395 | 0.390 ± 0.000 | 0.111 ± 0.001 |
| C | XGB | 626340 | 0.383 ± 0.000 | 0.126 ± 0.001 |
| C | GRU | 626340 | 0.389 ± 0.004 | 0.114 ± 0.009 |

### (ii) todos

| variante | modelo | treino | mae (todos) | skill (todos) |
|---|---|---|---|---|
| P | Persistence | — | 0.445 | 0.000 |
| A | XGB | 86800 | 0.397 ± 0.000 | 0.107 ± 0.001 |
| A | GRU | 86800 | 0.400 ± 0.004 | 0.101 ± 0.008 |
| B | XGB | 373395 | 0.391 ± 0.000 | 0.121 ± 0.001 |
| B | GRU | 373395 | 0.394 ± 0.001 | 0.115 ± 0.001 |
| C | XGB | 626340 | 0.387 ± 0.000 | 0.131 ± 0.000 |
| C | GRU | 626340 | 0.392 ± 0.004 | 0.119 ± 0.008 |

### PR-AUC onset por ano — XGB, teste (i)

| variante | 2021 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| A | 0.177 ± 0.002 | 0.232 ± 0.002 | 0.158 ± 0.002 | 0.123 ± 0.003 |
| B | 0.181 ± 0.004 | 0.223 ± 0.003 | 0.166 ± 0.007 | 0.129 ± 0.003 |
| C | 0.195 ± 0.004 | 0.260 ± 0.004 | 0.195 ± 0.004 | 0.144 ± 0.003 |

## Decisão

Critério: PR-AUC de onset agregado no teste (i), XGB; uma variante maior só vence se for melhor por mais de 1 dp das seeds (regra do usuário).

- A é a referência (menor).
- B vs A: +0.001 (≤ 1 dp = 0.004) → fica A.
- C supera A em +0.030 (> 1 dp = 0.004) → C.

**Escolhida: variante C** (todos, treino 2017, 2018, 2019, 2020, 2022). Deploy = XGB re-treinado em treino + validação 2023.

Limiares de alerta (prob. de surto t+2, validação): atencao = 0.189, alerta = 0.303, surto = 0.561.

## Horizontes (variante escolhida, XGB, teste (i) agregado, seed 0)

| h | PR-AUC | PR-AUC onset | ROC-AUC | taxa-base | MAE | skill | cobertura 80% | iter clf/reg |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.806 | 0.177 | 0.964 | 10.5% | 0.348 | +0.151 | 80% | 1169/1351 |
| 2 | 0.774 | 0.208 | 0.954 | 10.5% | 0.383 | +0.127 | 80% | 740/1173 |
| 3 | 0.741 | 0.238 | 0.945 | 10.5% | 0.414 | +0.113 | 80% | 624/967 |
| 4 | 0.707 | 0.264 | 0.934 | 10.5% | 0.443 | +0.110 | 80% | 651/874 |

## Tempo e memória

| tarefa | variante | modelo | iter (mediana) | treino | s (média) | pico RSS GB |
|---|---|---|---|---|---|---|
| clf | A | GRU | 4 | 86800 | 8 | 5.1 |
| clf | A | XGB | 100 | 86800 | 6 | 5.0 |
| clf | B | GRU | 1 | 373395 | 19 | 5.1 |
| clf | B | XGB | 264 | 373395 | 21 | 5.1 |
| clf | C | GRU | 7 | 626340 | 40 | 5.4 |
| clf | C | XGB | 740 | 626340 | 84 | 5.4 |
| reg | A | GRU | 12 | 86800 | 10 | 5.4 |
| reg | A | XGB | 364 | 86800 | 9 | 5.4 |
| reg | B | GRU | 9 | 373395 | 29 | 5.4 |
| reg | B | XGB | 737 | 373395 | 43 | 5.4 |
| reg | C | GRU | 7 | 626340 | 31 | 5.4 |
| reg | C | XGB | 1087 | 626340 | 74 | 5.4 |

## Importância (XGBoost, ganho)

### Top 10 features — XGB C `clf`

| feature | grupo | ganho |
|---|---|---|
| l_incidence | casos | 0.290 ± 0.016 |
| l_cases_total | casos | 0.090 ± 0.015 |
| woy_cos | contexto | 0.063 ± 0.005 |
| sh_n_febre | casos | 0.040 ± 0.002 |
| dewpoint_mean | clima | 0.036 ± 0.003 |
| woy_sin | contexto | 0.031 ± 0.001 |
| sh_n_exantema | casos | 0.030 ± 0.002 |
| sh_n_lab_tested | casos | 0.027 ± 0.001 |
| reg_2 | contexto | 0.027 ± 0.006 |
| log_pop | contexto | 0.026 ± 0.001 |

### Top 10 features — XGB C `reg`

| feature | grupo | ganho |
|---|---|---|
| woy_cos | contexto | 0.151 ± 0.007 |
| trend | casos | 0.101 ± 0.003 |
| l_incidence | casos | 0.071 ± 0.001 |
| sh_n_lab_tested | casos | 0.062 ± 0.002 |
| sh_n_febre | casos | 0.049 ± 0.006 |
| log_pop | contexto | 0.048 ± 0.002 |
| dewpoint_mean | clima | 0.047 ± 0.002 |
| l_cases_total | casos | 0.036 ± 0.002 |
| sh_n_exantema | casos | 0.033 ± 0.001 |
| woy_sin | contexto | 0.029 ± 0.000 |

## Previsão por município (deploy)

Hoje = SE 202642. Intervalos 10–90% por horizonte (quantis dos resíduos na validação 2023); cobertura no teste: h1 80%, h2 80%, h3 80%, h4 80%.

### João Pessoa (250750) — `previsao_250750.png`

| semana | horizonte | previsto | intervalo | media_hist | variacao_vs_media_% | prob_surto_t+2 |
|---|---|---|---|---|---|---|
| 202643 | 1 | 96.3 | 58.5–184.8 | 85.8 | 12.0 | 2% |
| 202644 | 2 | 85.0 | 49.9–175.3 | 91.6 | -7.0 | 2% |
| 202645 | 3 | 81.8 | 46.5–182.6 | 68.6 | 19.0 | 2% |
| 202646 | 4 | 74.7 | 41.2–180.1 | 72.0 | 4.0 | 2% |

### Caldas Novas (520450) — `previsao_520450.png`

| semana | horizonte | previsto | intervalo | media_hist | variacao_vs_media_% | prob_surto_t+2 |
|---|---|---|---|---|---|---|
| 202643 | 1 | 2.9 | 1.4–6.5 | 3.4 | -15.0 | 1% |
| 202644 | 2 | 3.4 | 1.6–8.0 | 3.6 | -6.0 | 1% |
| 202645 | 3 | 3.6 | 1.6–9.2 | 3.5 | 3.0 | 1% |
| 202646 | 4 | 4.1 | 1.8–11.2 | 4.5 | -9.0 | 1% |

### Jataí (521190) — `previsao_521190.png`

| semana | horizonte | previsto | intervalo | media_hist | variacao_vs_media_% | prob_surto_t+2 |
|---|---|---|---|---|---|---|
| 202643 | 1 | 16.9 | 10.0–33.3 | 25.1 | -33.0 | 2% |
| 202644 | 2 | 18.8 | 10.7–39.6 | 23.9 | -21.0 | 2% |
| 202645 | 3 | 21.5 | 11.9–48.9 | 23.3 | -8.0 | 2% |
| 202646 | 4 | 20.9 | 11.2–51.4 | 23.0 | -9.0 | 2% |

Predições do teste salvas em `preds/` (`test_meta.npz`: mun6, epiweek, y, ob_now, ob_t, in_sample; `clf__<variante>__<modelo>__s<seed>.npy` alinhado).
