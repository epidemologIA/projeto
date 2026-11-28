# epidemIA · Vigilância antecipada de arboviroses

Sinais antecipados de surtos de dengue, chikungunya e zika: um modelo XGBoost treinado com casos
(SINAN) e clima prevê, por município, a incidência das próximas semanas e a chance de surto.

| Pasta | Conteúdo |
|---|---|
| [`backend/`](backend) | API Flask + PostgreSQL: cadastros, **previsões** (usa o modelo do `ml-train/`) e **relatório PDF** das farmácias |
| [`frontend/`](frontend) | Site React + Vite + Tailwind + Leaflet (mapa, farmácias, alertas pelo WhatsApp) |
| [`ml-train/`](ml-train) | ETL, notebooks de treino, **modelo** (`models/`), dados (`cache/`) e gráficos (`artifacts_*`) — ver [`ml-train/PLAN.md`](ml-train/PLAN.md) |
| [`docker-compose.yml`](docker-compose.yml) | Sobe tudo: `db`, `api`, `web` e o serviço de testes |

## Antes de começar: Git LFS

Os modelos e os dados do `ml-train/` (~150 MB) ficam no **Git LFS**:

```bash
git lfs install      # uma vez por máquina
git lfs pull         # se ml-train/models/*.json vierem com ~130 bytes
```

## Rodando com Docker

```bash
docker compose up -d --build
```

- Site: http://localhost:8080
- API / Swagger: http://localhost:8000/api/docs
- Postgres: `localhost:5433` (usuário/senha `postgres`)
- E-mails dos relatórios (simulado): http://localhost:8025 — o Mailpit guarda as mensagens e
  não entrega nada. Ao cadastrar uma farmácia, ela "recebe" o relatório de exemplo em PDF.

A API monta `ml-train/` (só leitura) em `/ml`. Portas configuráveis com `WEB_PORT` e `DB_PORT`;
outra pasta de modelo com `ML_DIR_HOST`.

Exemplos da API do modelo:

```bash
curl localhost:8000/api/previsoes/estados/PB            # previsão da Paraíba
curl localhost:8000/api/previsoes/municipios/250750     # João Pessoa (IBGE 6 dígitos)
curl "localhost:8000/api/previsoes/municipios?nome=joao%20pessoa&uf=PB"
```

Passo a passo completo (inclusive sem Docker) em [`how_to_run.md`](how_to_run.md).

## Testes

```bash
docker compose run --rm tests
```

Roda o pytest do backend contra um banco Postgres separado (`vigilancia_test`). Os testes de
previsão usam um modelo falso e não precisam do `ml-train/`.

## Desenvolvimento do front-end

```bash
docker compose up -d api      # backend + banco + modelo
cd frontend && npm install && npm run dev
```

O Vite encaminha `/api` para `localhost:8000`.

> O mapa do site ainda mostra índices **simulados** (`frontend/src/lib/risco.ts`); a ligação com
> `/api/previsoes` é o próximo passo.

## Limites do modelo

- Prevê **arboviroses somadas** (dengue + chikungunya + zika), 1 a 4 semanas à frente, para os
  2.409 municípios com histórico suficiente; o estado é a soma dos municípios.
- Usa casos e clima. **Não usa Google Trends** nem vendas de medicamentos isentos de prescrição.
