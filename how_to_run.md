# Como rodar a API de previsões e relatórios

A API (branch `api-relatorio`) usa o modelo e os dados da branch `ml-train`. Os arquivos grandes
(modelos e dados de previsão) ficam no **Git LFS**, então instale-o antes de clonar.

## 1. Baixar o código, o modelo e os dados

```bash
git lfs install                       # uma vez por máquina (https://git-lfs.com)

# duas pastas lado a lado: a API procura o ml-train em ../projeto-ml-train/ml-train
git clone -b api-relatorio https://github.com/epidemologIA/projeto.git projeto-api
git clone -b ml-train      https://github.com/epidemologIA/projeto.git projeto-ml-train
```

Confira se os arquivos do LFS vieram (não podem ser arquivos-texto de poucos bytes):

```bash
ls -lh projeto-ml-train/ml-train/models/xgb_clf.json \
       projeto-ml-train/ml-train/cache/panel_final.parquet \
       projeto-ml-train/ml-train/cache/drugs_monthly.parquet
# se vierem com ~130 bytes: cd projeto-ml-train && git lfs pull
```

O que a API lê da pasta `ml-train/` (`ML_DIR`):

| Arquivo | Para quê |
|---|---|
| `inference.py`, `epiweek.py` | código da previsão |
| `models/manifest.json`, `models/xgb_*.json` | modelo XGBoost (casos + clima) e limiares de alerta |
| `cache/panel_final.parquet` | histórico de casos, clima e população por município |
| `cache/drugs_monthly.parquet` | vendas SNGPC (seção de vendas do relatório) |
| `ref/municipios.csv`, `ref/estados.csv` | códigos IBGE e nomes |

## 2a. Rodar com Docker (mais simples)

```bash
cd projeto-api
docker compose up --build             # Postgres + API em http://localhost:8000
# outra pasta para o ml-train: ML_DIR_HOST=/caminho/ml-train docker compose up --build
```

## 2b. Rodar sem Docker

Requer Python 3.12+ e [uv](https://docs.astral.sh/uv/). O Postgres é necessário para os cadastros
(farmácias, usuários); as previsões funcionam sem ele.

```bash
cd projeto-api/backend
uv sync
cp .env.example .env                  # ajuste DATABASE_URL
export ML_DIR=$(realpath ../../projeto-ml-train/ml-train)
uv run flask --app wsgi init-db
uv run flask --app wsgi run --debug   # http://localhost:5000
```

Para gerar o **PDF** do relatório é preciso um motor LaTeX (`latexmk` ou `tectonic`). Sem ele os
endpoints de PDF respondem `503`; o JSON funciona normalmente. A imagem Docker já traz o LaTeX.

## 3. Testar

Documentação interativa (Swagger): `/api/docs`. Exemplos (troque a porta: 8000 no Docker, 5000
sem Docker):

```bash
# previsão de João Pessoa/PB (código IBGE de 6 dígitos) e do estado da Paraíba
curl localhost:8000/api/previsoes/municipios/250750
curl localhost:8000/api/previsoes/estados/PB

# buscar o código de uma cidade pelo nome
curl "localhost:8000/api/previsoes/municipios?nome=joao%20pessoa&uf=PB"

# cadastrar uma farmácia e gerar o relatório dela
curl -X POST localhost:8000/api/farmacias -H 'Content-Type: application/json' \
  -d '{"cnpj":"11.222.333/0001-81","nome":"Drogaria Teste","email":"teste@exemplo.com","cidade":"João Pessoa","estado":"PB"}'
curl localhost:8000/api/relatorios/farmacias/11222333000181          # JSON
curl -o relatorio.pdf localhost:8000/api/relatorios/farmacias/11222333000181.pdf
```

Testes automatizados (não precisam do modelo nem do Postgres):

```bash
cd projeto-api/backend && uv run pytest
```

## Problemas comuns

| Sintoma | Causa provável |
|---|---|
| `503 Modelo de previsão indisponível` | `ML_DIR` errado ou arquivos do LFS não baixados (`git lfs pull`) |
| `404` no município | código não é IBGE de 6 dígitos ou a cidade não está entre as 2.409 com modelo |
| `422` na previsão | semana sem dados suficientes |
| `503` no PDF | sem `latexmk`/`tectonic` na máquina |

## Limites do modelo

- Previsão de **arboviroses somadas** (dengue + chikungunya + zika), 2 semanas à frente, para os
  2.409 municípios com histórico suficiente; estado = soma dos municípios.
- "Vendas" = só medicamentos **controlados** (ANVISA/SNGPC). Não há Google Trends nem vendas de
  paracetamol, dipirona ou repelentes; o relatório omite essas seções.
- As recomendações de estoque são estimadas a partir da previsão de casos, não de dados de venda.
