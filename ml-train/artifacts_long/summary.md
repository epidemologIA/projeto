# Horizonte longo (26 e 52 semanas) — gerado automaticamente

Painel `cache/panel_final.parquet` · 2409 municípios · seeds [0, 1, 2] · smoke False. Treino alvo ≤ 2022, val 2023, teste 2024, 2025, 2026 (alvo ≤ 202642). Alvo = bloco de 4 semanas centrado em t+h.

Baselines: `b_ano` = mesmo bloco ano anterior; `b_hist` = média histórica do bloco; `b_pers` = persistência (bloco atual). No clf o score do baseline é incidência/limiar. Obs.: p/ h=52 o bloco do ano anterior inclui t+1 (uma semana ainda não observada em t) — favorece o baseline.

## h = 26 semanas

### Surto no bloco (agregado do teste)

| modelo | pr_auc (todos) | pr_auc (onset) | pr_auc (continuacao) | roc_auc (todos) | f1@val (todos) | mcc@val (todos) | brier (todos) |
|---|---|---|---|---|---|---|---|
| mesmo bloco ano anterior | 0.341 | 0.339 | 0.374 | 0.708 | 0.402 | 0.251 | 0.213 |
| média histórica do bloco | 0.367 | 0.363 | 0.433 | 0.751 | 0.426 | 0.286 | 0.134 |
| persistência (bloco atual) | 0.171 | 0.190 | 0.132 | 0.521 | 0.291 | 0.000 | 0.261 |
| XGBoost | 0.380 ± 0.002 | 0.383 ± 0.002 | 0.409 ± 0.001 | 0.764 ± 0.002 | 0.425 ± 0.008 | 0.296 ± 0.004 | 0.128 ± 0.000 |
| MLP (rede simples) | 0.371 ± 0.006 | 0.372 ± 0.007 | 0.401 ± 0.004 | 0.744 ± 0.005 | 0.398 ± 0.010 | 0.273 ± 0.009 | 0.180 ± 0.003 |

### Incidência do bloco (MAE log1p; skill vs cada baseline)

| modelo | mae (todos) | skill_vs_b_ano (todos) | skill_vs_b_hist (todos) | skill_vs_b_pers (todos) |
|---|---|---|---|---|
| mesmo bloco ano anterior | 1.369 | 0.000 | -0.177 | 0.198 |
| média histórica do bloco | 1.164 | 0.150 | 0.000 | 0.318 |
| persistência (bloco atual) | 1.708 | -0.247 | -0.467 | 0.000 |
| XGBoost | 1.103 ± 0.001 | 0.194 ± 0.001 | 0.052 ± 0.001 | 0.354 ± 0.000 |
| MLP (rede simples) | 1.109 ± 0.016 | 0.190 ± 0.012 | 0.047 ± 0.014 | 0.351 ± 0.010 |

PR-AUC por ano (todos):

| modelo | 2024 | 2025 | 2026 |
|---|---|---|---|
| mesmo bloco ano anterior | 0.507 | 0.395 | 0.138 |
| média histórica do bloco | 0.565 | 0.461 | 0.173 |
| persistência (bloco atual) | 0.218 | 0.167 | 0.128 |
| XGBoost | 0.606 ± 0.008 | 0.380 ± 0.003 | 0.155 ± 0.004 |
| MLP (rede simples) | 0.599 ± 0.014 | 0.356 ± 0.016 | 0.147 ± 0.005 |

## h = 52 semanas

### Surto no bloco (agregado do teste)

| modelo | pr_auc (todos) | pr_auc (onset) | pr_auc (continuacao) | roc_auc (todos) | f1@val (todos) | mcc@val (todos) | brier (todos) |
|---|---|---|---|---|---|---|---|
| mesmo bloco ano anterior | 0.341 | 0.230 | 0.479 | 0.708 | 0.402 | 0.251 | 0.213 |
| média histórica do bloco | 0.367 | 0.279 | 0.502 | 0.751 | 0.426 | 0.286 | 0.134 |
| persistência (bloco atual) | 0.333 | 0.217 | 0.477 | 0.696 | 0.390 | 0.233 | 0.207 |
| XGBoost | 0.327 ± 0.003 | 0.266 ± 0.004 | 0.519 ± 0.003 | 0.726 ± 0.004 | 0.374 ± 0.008 | 0.227 ± 0.006 | 0.134 ± 0.001 |
| MLP (rede simples) | 0.302 ± 0.008 | 0.255 ± 0.004 | 0.497 ± 0.007 | 0.708 ± 0.006 | 0.365 ± 0.006 | 0.216 ± 0.010 | 0.182 ± 0.003 |

### Incidência do bloco (MAE log1p; skill vs cada baseline)

| modelo | mae (todos) | skill_vs_b_ano (todos) | skill_vs_b_hist (todos) | skill_vs_b_pers (todos) |
|---|---|---|---|---|
| mesmo bloco ano anterior | 1.369 | 0.000 | -0.177 | -0.002 |
| média histórica do bloco | 1.164 | 0.150 | 0.000 | 0.148 |
| persistência (bloco atual) | 1.366 | 0.002 | -0.174 | 0.000 |
| XGBoost | 1.171 ± 0.000 | 0.145 ± 0.000 | -0.006 ± 0.000 | 0.143 ± 0.000 |
| MLP (rede simples) | 1.189 ± 0.014 | 0.132 ± 0.011 | -0.021 ± 0.012 | 0.130 ± 0.011 |

PR-AUC por ano (todos):

| modelo | 2024 | 2025 | 2026 |
|---|---|---|---|
| mesmo bloco ano anterior | 0.507 | 0.395 | 0.138 |
| média histórica do bloco | 0.565 | 0.461 | 0.173 |
| persistência (bloco atual) | 0.500 | 0.384 | 0.134 |
| XGBoost | 0.496 ± 0.010 | 0.357 ± 0.008 | 0.139 ± 0.001 |
| MLP (rede simples) | 0.454 ± 0.018 | 0.350 ± 0.011 | 0.133 ± 0.003 |

## Decisão

Um modelo só conta como melhor se superar o MELHOR baseline por mais de 1 dp das seeds (agregado do teste).

| h | tarefa | modelo | métrica | modelo | melhor baseline | baseline | ganho | bate? |
|---|---|---|---|---|---|---|---|---|
| 26 | clf | XGB | pr_auc | 0.380 ± 0.002 | b_hist | 0.367 | +0.013 | sim |
| 26 | clf | MLP | pr_auc | 0.371 ± 0.006 | b_hist | 0.367 | +0.003 | não |
| 26 | reg | XGB | mae | 1.103 ± 0.001 | b_hist | 1.164 | +0.061 | sim |
| 26 | reg | MLP | mae | 1.109 ± 0.016 | b_hist | 1.164 | +0.055 | sim |
| 52 | clf | XGB | pr_auc | 0.327 ± 0.003 | b_hist | 0.367 | -0.041 | não |
| 52 | clf | MLP | pr_auc | 0.302 ± 0.008 | b_hist | 0.367 | -0.065 | não |
| 52 | reg | XGB | mae | 1.171 ± 0.000 | b_hist | 1.164 | -0.007 | não |
| 52 | reg | MLP | mae | 1.189 ± 0.014 | b_hist | 1.164 | -0.025 | não |
- h=26: XGB clf, XGB reg, MLP reg bate o melhor baseline.
- h=52: nenhum modelo bate o melhor baseline — a perspectiva de 52 semanas deve mostrar só o padrão histórico (média/faixa do bloco).

Deploy: {"26": {"reg": "long_h26_reg.json", "clf": "long_h26_clf.json", "q10": -1.221382737159729, "q90": 1.9938393831253052, "coverage_test": 0.7593158077301444}}
