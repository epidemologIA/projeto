# epidemIA · Vigilância antecipada de arboviroses

Sinais antecipados de surtos de dengue, chikungunya e zika a partir de vendas de medicamentos,
buscas no Google Trends e dados climáticos.

| Pasta | Conteúdo |
|---|---|
| [`backend/`](backend) | API Flask + PostgreSQL (CRUD de usuários, farmácias, doenças e medicamentos) |
| [`frontend/`](frontend) | React + Vite + Tailwind + Leaflet (mapa, cadastro WhatsApp, farmácias) |
| [`docker-compose.yml`](docker-compose.yml) | Sobe tudo: `db`, `api`, `web` e o serviço de testes |

## Rodando com Docker

```bash
docker compose up -d --build
```

- Site: http://localhost:8080
- API / Swagger: http://localhost:8000/api/docs
- Postgres: `localhost:5433` (usuário/senha `postgres`)

As portas podem ser trocadas com `WEB_PORT` e `DB_PORT`.

## Testes

```bash
docker compose run --rm tests
```

Roda o pytest do backend contra um banco Postgres separado (`vigilancia_test`).

## Desenvolvimento do front-end

```bash
docker compose up -d api      # backend + banco
cd frontend && npm install && npm run dev
```

O Vite encaminha `/api` para `localhost:8000`.

> Os índices de risco exibidos no mapa ainda são **simulados** (`frontend/src/lib/risco.ts`)
> até o modelo ser ligado à API.
