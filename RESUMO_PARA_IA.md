# epidemIA — resumo do projeto (contexto para outra IA)

> Situação em 28/11/2026. Repositório: `epidemIA/projeto` (GitHub). Idioma do código e da interface: português.

## 1. O que é

Plataforma de **vigilância antecipada de arboviroses** (dengue, chikungunya, zika) no Brasil. A ideia é cruzar
**vendas de medicamentos (ANVISA/SNGPC)**, **buscas no Google Trends** e **clima (INMET)** com o histórico de
notificações (**SINAN**) e treinar um modelo (LSTM) que sinalize aumento de casos **antes** dos boletins oficiais.

Públicos:
- **População:** mapa interativo e alertas pelo WhatsApp (chatbot).
- **Farmácias:** cadastro e relatório em PDF com a previsão de demanda de medicamentos da região.

> ⚠️ **O modelo ainda não existe/está desligado.** Todos os índices de risco, buscas, vendas e clima mostrados no
> site são **simulados** (`frontend/src/lib/risco.ts`). Não há integração real com Google Trends, ANVISA, INMET
> ou SINAN. Só são reais: as malhas/nomes do IBGE e os cadastros salvos no Postgres.

## 2. Stack

| Parte | Tecnologia |
|---|---|
| Backend | Python 3.12, **uv**, Flask 3, flask-restx (Swagger), Flask-SQLAlchemy 2.x, marshmallow 4, gunicorn |
| Banco | PostgreSQL 17 |
| Frontend | React 19 + Vite 8 + TypeScript + Tailwind v4 + react-router 7 + Leaflet/react-leaflet 5 |
| Relatório PDF | Jinja2 + LaTeX (pdflatex/latexmk no container; opção de compilar no Overleaf via `olcli`) |
| Infra | Docker Compose: `db`, `api`, `web` (nginx), `tests` (profile `test`) |

## 3. Branches (o código está dividido)

| Branch | Conteúdo | No GitHub |
|---|---|---|
| `backend` | API CRUD + Docker + testes + `.gitignore` (node_modules/dist) | igual ao local (`9df5cc2`) |
| `frontend` | `backend` (até `bbb2348`) + app React + serviço `web` no compose | remoto em `e2c73ff`; **local tem 1 commit a mais (`b82f0f0`) não enviado** |
| `relatorio-farmacias` | `backend` (até `bbb2348`) + gerador de relatório PDF + TeX Live na imagem da API | igual ao local (`3653e9c`) |
| `main` | só um commit inicial do remoto (`b086959`) | — |

**As branches ainda não foram unidas.** `frontend` e `relatorio-farmacias` divergem a partir de `bbb2348` e ambas
mexem em `docker-compose.yml`, `backend/Dockerfile` e `.gitignore` — esperar conflitos pequenos ao juntar.
Existe um `stash@{0}` antigo e descartável (cópias já recuperadas).

## 4. Backend (`backend/`)

Estrutura: `app/__init__.py` (factory `create_app`, comandos CLI), `config.py`, `models.py`, `schemas.py`,
`validators.py`, `api/` (um namespace flask-restx por recurso + `common.py`), `tests/`, `wsgi.py`.

### Modelos
- **Usuario** — PK `numero` (WhatsApp, só dígitos com 55: `5583999990000`), `nome`, `cidade`, `estado` (UF), `macro_regiao`, timestamps.
- **Farmacia** — PK `cnpj` (14 dígitos, dígitos verificadores validados), `nome`, `email` (único, minúsculo), `cidade`, `estado`, `macro_regiao`, timestamps.
- **Doenca** / **Medicamento** — `id`, `nome` (único).
- **doenca_medicamento** — tabela N:N (por IDs).

### Endpoints (prefixo `/api`, Swagger em `/api/docs`)
- `GET/POST /usuarios`, `GET/PUT/PATCH/DELETE /usuarios/{numero}` — filtros `?estado=&cidade=&macro_regiao=`, paginação `?page=&per_page=` (máx. 100).
- `GET/POST /farmacias`, `GET/PUT/PATCH/DELETE /farmacias/{cnpj}` (aceita CNPJ com pontuação).
- `GET/POST /doencas`, `GET/PUT/PATCH/DELETE /doencas/{id}`, `GET /doencas/{id}/medicamentos`, `PUT/DELETE /doencas/{id}/medicamentos/{med_id}` (associação idempotente).
- `GET/POST /medicamentos` (`?nome=` busca parcial), `GET/PUT/PATCH/DELETE /medicamentos/{id}`.
- `GET /health`.
- Erros: `400 {message, errors:{campo:[...]}}`, `404`, `409` (duplicado). PK (número/CNPJ) não muda em PUT/PATCH.
- Detalhe: erros de validação usam `DadosInvalidosError` próprio porque o flask-restx sobrescreve a resposta com o `.data` do `ValidationError` do marshmallow.

### Testes
`pytest` (9 de CRUD + 5 do relatório na branch `relatorio-farmacias`). Usam `TEST_DATABASE_URL` (Postgres
`vigilancia_test` no Docker) ou SQLite em memória localmente. Cobertura ~98%. Lint com ruff.

## 5. Docker

```bash
docker compose up -d --build          # db (porta 5433), api (8000), web (8080; só na branch frontend)
docker compose run --rm tests         # pytest contra o Postgres de testes
```
- `api`: cria as tabelas no start (`flask --app wsgi init-db`) e roda gunicorn.
- `web`: nginx servindo o build do React e fazendo proxy de `/api` → `api:8000`.
- Postgres exposto em `5433` no host porque a 5432 estava ocupada (`DB_PORT`/`WEB_PORT` configuráveis).
- Sem migrações (Alembic) ainda — só `db.create_all()`.

## 6. Frontend (`frontend/`, branch `frontend`)

Visual inspirado no iara.earth: tema escuro (`#090c0a`), painéis translúcidos, destaque **azul da logo**
(`#1E76E1`, hover/texto `#2490FC`, secundária verde-água `#7CE8C4`). Tokens em `src/index.css` espelhados em
`src/tema.ts` (Leaflet/SVG não leem variáveis CSS). Nome da marca em `src/config.ts` (`MARCA`).
Logo oficial (opção 3 do pacote de identidade: mapa do Brasil em rede + "epidemIA") em `public/logo.png`, sem
fundo e com "epidem" clareado para o fundo escuro; favicon = símbolo.

### Páginas
- **Início (`/`)** — três cartões (Dengue, Chikungunya, Zika) que expandem no hover; "Explorar" abre o mapa.
- **Mapa (`/mapa?doenca=&uf=`)** — Leaflet com:
  - malhas do IBGE (estados → municípios ao clicar), renderizadas em **canvas** (performance);
  - mapa restrito ao Brasil (maxBounds + máscara escura no resto do mundo);
  - base **Satélite** (Esri World Imagery, resolução reduzida: tiles 512 com `zoomOffset -1`) ou **Simples** (sem tiles), lembrada no localStorage;
  - **abre no estado do visitante** via geolocalização por IP (`ipwho.is`, timeout 2,5 s, 1x por sessão; fora do Brasil/erro → Brasil inteiro);
  - painel lateral (Visão geral / Série / Ranking), linha do tempo por semana epidemiológica com play, seletor de ano e "comparar com" (ano anterior ou média de 2/3/5 anos);
  - níveis de perigo: verde pastel (abaixo do esperado) → azul mais escuro (surto), cores esmaecidas.
- **Farmácias (`/farmacias`)** — cadastro e consulta/edição/remoção (consome a API).
- **Sobre (`/sobre`)** — problema, solução, fontes de dados.
- **Gerenciar (`/gerenciar`)** — CRUD de doenças e medicamentos e associação entre eles.
- **WhatsApp:** o botão **"Receber alertas"** (cabeçalho e página Sobre) abre `https://wa.me/5512991123125`.
  As páginas `/whatsapp/cadastro` e `/whatsapp/consulta` ainda existem no código, mas não têm mais link.

## 7. Relatório para farmácias (`backend/app/relatorios/`, branch `relatorio-farmacias`)

- `schemas.py` — **contrato do JSON que o modelo deve enviar** (farmácia, semana/ano, nível, confiança, série
  histórica, previsão com intervalo, doenças, buscas, vendas, clima, histórico SINAN, recomendações de estoque).
  Exemplo completo em `exemplo.json`.
- `templates/relatorio_farmacia.tex.j2` — template Jinja2+LaTeX (delimitadores `\VAR{}` / `\BLOCK{}`), estilo
  inspirado num datasheet: capa com corte diagonal e "mapa de calor" de pontos, resumo com cartões de KPI,
  gráfico TikZ (observado/previsto/intervalo/média), tabelas com cabeçalho azul e linhas alternadas,
  recomendações de estoque com selos de prioridade, metodologia. Logo real em `imagens/logo-claro.png` e `logo-escuro.png`.
- `gerador.py` — `renderizar_tex(dados)` (valida, escapa LaTeX, formata pt-BR, calcula KPIs e geometria do
  gráfico) e `compilar_pdf(tex, motor="auto"|"tectonic"|"latexmk"|"olcli")`.
  - `olcli` (CLI do Overleaf, npm `@aloth/olcli`) precisa de `OVERLEAF_SESSION` e `OLCLI_PROJETO`; reutiliza um projeto, então as compilações devem ser enfileiradas.
- A imagem `api` instala TeX Live (pacotes Debian) e compila sozinha (~1 GB de imagem).
- Teste: `docker compose run --rm --no-deps api flask --app wsgi relatorio-exemplo --saida /tmp/r.pdf` → PDF de 5 páginas (cópia em `exemplo.pdf`).
- Contatos do rodapé são provisórios (`EPIDEMIA_SITE`, `EPIDEMIA_EMAIL`, `EPIDEMIA_WHATSAPP`).

## 8. O que falta / próximos passos

1. **Unir as branches** (`frontend` + `relatorio-farmacias` → `backend`/`main`) e enviar o commit `b82f0f0` da `frontend`.
2. **Dados reais:** ingestão de Google Trends (API oficial em alpha só por inscrição; `pytrends` foi arquivado e
   sofre 429 — normalização 0–100 por consulta exige janelas sobrepostas/termo âncora; granularidade mínima = estado),
   vendas ANVISA/SNGPC, INMET e SINAN; armazenar séries no Postgres.
3. **Modelo:** treinar o LSTM e criar endpoint para ele enviar previsões (ex.: `POST /api/previsoes` no formato de `schemas.py`) e para o mapa ler riscos reais (substituir `risco.ts`).
4. **Envio dos relatórios** por e-mail às farmácias cadastradas (agendamento, fila de compilação).
5. **Chatbot do WhatsApp** (o site só linka para `wa.me`; o bot em si não está neste repositório).
6. Alembic (migrações), autenticação na área "Gerenciar", política de privacidade (o IP do visitante vai para o `ipwho.is`), responsividade do mapa no celular.
