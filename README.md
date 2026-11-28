# epidemIA · Vigilância antecipada de arboviroses

Sinais antecipados de surtos de dengue, chikungunya e zika: um modelo XGBoost treinado com casos
(SINAN) e clima prevê, por município, a incidência das próximas semanas e a chance de surto.

**Dashboard no ar: <https://epidemia-hackathon.vercel.app/>**

| Pasta | Conteúdo |
|---|---|
| [`backend/`](backend) | API Flask + PostgreSQL: cadastros, **previsões** (usa o modelo do `ml-train/`) e **relatório PDF** das farmácias |
| [`frontend/`](frontend) | Site React + Vite + Tailwind + Leaflet (mapa, farmácias, alertas pelo WhatsApp) |
| [`ml-train/`](ml-train) | ETL, notebooks de treino, **modelo** (`models/`), dados (`cache/`) e gráficos (`artifacts_*`) — ver [`ml-train/PLAN.md`](ml-train/PLAN.md) |
| [`chatbot/`](chatbot) | **Chatbot de WhatsApp** (n8n + Evolution API + workflows + banco do bot): cadastro, previsão por mensagem e relatório por e-mail — ver [`chatbot/README.md`](chatbot/README.md) |
| [`docker-compose.yml`](docker-compose.yml) | Sobe o site e a API: `db`, `api`, `web`, `mailpit` e o serviço de testes (o chatbot entra pelo [`.env.example`](.env.example)) |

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

## Rodando com o chatbot de WhatsApp

O chatbot é uma camada opcional do mesmo `docker compose`: n8n (com os workflows já importados), Evolution API
(WhatsApp) e um Postgres só dele, falando com a `api` pela rede do compose. Com o `.env` abaixo, o mesmo
`docker compose up -d --build` sobe tudo (site, API, caixa de e-mail de teste e chatbot).

```bash
cp .env.example .env     # preencha os segredos e as chaves GEMINI_API_KEY e TYPESAFE_API_KEY
docker compose up -d --build
```

- n8n: http://localhost:5678 (crie a conta de dono; ative o workflow **EpidemologIA**)
- Evolution API (QR code do WhatsApp): http://localhost:8081/manager

Além de criar a conta de dono no n8n, faltam dois passos manuais (ativar o workflow e criar a instância do WhatsApp com o
webhook para o n8n), descritos em [`chatbot/README.md`](chatbot/README.md#rodando). Sem o `.env`, o `docker compose up` continua subindo só o site e a API.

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

## Limites do modelo

- Prevê **arboviroses somadas** (dengue + chikungunya + zika), 1 a 4 semanas à frente (mais um modelo
  de 26 semanas, de baixa confiança: só supera de leve a média histórica), para os 2.409 municípios com
  histórico suficiente; o estado é a soma dos municípios.
- Usa casos e clima. **Não usa Google Trends** nem vendas de medicamentos isentos de prescrição.
