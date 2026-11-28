# Backend — Vigilância de Arboviroses

API REST (Flask + flask-restx + SQLAlchemy + PostgreSQL) com o CRUD das entidades do sistema.

## Como rodar

```bash
cd backend
uv sync
cp .env.example .env          # ajuste DATABASE_URL
uv run flask --app wsgi init-db
uv run flask --app wsgi run --debug
```

Documentação interativa (Swagger): http://localhost:5000/api/docs

Testes: `uv run pytest` (usam SQLite em memória, não precisam do Postgres).

## Endpoints

| Recurso | Rotas |
|---|---|
| Usuários (PK = número WhatsApp) | `GET/POST /api/usuarios` · `GET/PUT/PATCH/DELETE /api/usuarios/{numero}` |
| Farmácias (PK = CNPJ) | `GET/POST /api/farmacias` · `GET/PUT/PATCH/DELETE /api/farmacias/{cnpj}` |
| Doenças | `GET/POST /api/doencas` · `GET/PUT/PATCH/DELETE /api/doencas/{id}` |
| Medicamentos | `GET/POST /api/medicamentos` · `GET/PUT/PATCH/DELETE /api/medicamentos/{id}` |
| Doença ↔ Medicamento | `GET /api/doencas/{id}/medicamentos` · `PUT/DELETE /api/doencas/{id}/medicamentos/{medicamento_id}` |
| Previsões | `GET /api/previsoes/municipios/{mun6}?semana=YYYYWW` · `GET /api/previsoes/estados/{uf}?semana=` · `GET /api/previsoes/municipios?nome=&uf=` (busca o código IBGE) |
| Relatórios | `GET /api/relatorios/farmacias/{cnpj}` (JSON) · `GET /api/relatorios/farmacias/{cnpj}.pdf` (ou `?formato=pdf`) · `POST /api/relatorios/pdf` (JSON completo → PDF) |

Listagens são paginadas (`?page=1&per_page=20`, máx. 100). Usuários e farmácias aceitam
filtros `?estado=PB&cidade=...&macro_regiao=...`; medicamentos aceitam `?nome=` (busca parcial).

## Regras de validação

- **Número**: aceita `(83) 99999-0000` ou `+55 83 99999-0000`; é salvo como `5583999990000`.
- **CNPJ**: aceita com ou sem pontuação; dígitos verificadores são conferidos.
- **Estado**: sigla de UF válida (maiúsculas ou minúsculas).
- **E-mail** da farmácia: único e salvo em minúsculas.
- A chave primária (número / CNPJ) não é alterada por `PUT`/`PATCH`.

Respostas de erro: `400` dados inválidos (`{"message", "errors": {campo: [...]}}`),
`404` não encontrado, `409` registro duplicado, `422` dados insuficientes para a previsão,
`503` modelo ou compilador de PDF indisponível.

## Previsões e relatórios

- **Modelo**: a API importa `inference.py` da pasta `ML_DIR` (variável de ambiente; padrão
  o caminho do ml-train em `app/config.py`) e carrega modelos e dados uma vez
  por processo, na primeira requisição (alguns segundos). Após retreinar, reinicie a API.
- **Arquivos necessários em `ML_DIR`**: `inference.py`, `epiweek.py`, `models/manifest.json`,
  `models/xgb_*.json`, `cache/panel_final.parquet`, `cache/drugs_monthly.parquet`,
  `ref/municipios.csv` e `ref/estados.csv`. Sem eles a previsão responde `503`.
- **Docker**: o `docker-compose.yml` monta a pasta do host `ML_DIR_HOST` (padrão
  `../projeto-ml-train/ml-train`, relativo ao compose) em `/ml`, só leitura, com `ML_DIR=/ml`.
  Ex.: `ML_DIR_HOST=/dados/ml-train docker compose up`.
- **Municípios**: código IBGE de 6 dígitos (`mun6`), lido de `ML_DIR/ref/municipios.csv`. O
  relatório da farmácia acha o município pelo nome da cidade + UF cadastrados (sem acento/caixa).
- **Relatório**: `app/relatorios/montagem.py` converte a previsão no contrato
  `RelatorioFarmaciaSchema`. Nível de alerta pela probabilidade de surto comparada aos
  limiares que o modelo envia em `limiares_alerta` (escolhidos na validação; se faltarem, usa
  0,7 / 0,5 / 0,3 para surto / alerta / atenção); abaixo disso "baixo" se ≥ 10% abaixo da média histórica, senão
  "estável"); doenças pela variação vs. média (≥ 100%, ≥ 50%, ≥ 20%). PDF via
  tectonic/latexmk/olcli (sem motor → `503`).
- **Limites dos dados**: não há Google Trends (`buscas` sempre vazio) nem vendas de
  medicamentos isentos de prescrição. `vendas` vem do SNGPC (só controlados: antimicrobianos,
  tramadol/codeína…, mensal). As recomendações de estoque são regras sobre a variação prevista
  de casos, não dados de venda. Todas as previsões são estimativas do modelo.
