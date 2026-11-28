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

Listagens são paginadas (`?page=1&per_page=20`, máx. 100). Usuários e farmácias aceitam
filtros `?estado=PB&cidade=...&macro_regiao=...`; medicamentos aceitam `?nome=` (busca parcial).

## Regras de validação

- **Número**: aceita `(83) 99999-0000` ou `+55 83 99999-0000`; é salvo como `5583999990000`.
- **CNPJ**: aceita com ou sem pontuação; dígitos verificadores são conferidos.
- **Estado**: sigla de UF válida (maiúsculas ou minúsculas).
- **E-mail** da farmácia: único e salvo em minúsculas.
- A chave primária (número / CNPJ) não é alterada por `PUT`/`PATCH`.

Respostas de erro: `400` dados inválidos (`{"message", "errors": {campo: [...]}}`),
`404` não encontrado, `409` registro duplicado.
