# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# ---------- produção ----------
FROM base AS prod

# TeX Live (pdflatex + latexmk) para compilar os relatórios em PDF das farmácias.
# São só os pacotes que o template usa: tikz, titlesec, enumitem, lastpage, helvet, babel-pt…
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        latexmk texlive-latex-base texlive-latex-recommended texlive-latex-extra \
        texlive-fonts-recommended texlive-lang-portuguese texlive-pictures \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

COPY app ./app
COPY wsgi.py ./

RUN useradd --create-home --uid 1000 appuser
USER appuser

EXPOSE 8000
CMD ["sh", "-c", "flask --app wsgi init-db && gunicorn --bind 0.0.0.0:8000 --workers 2 --access-logfile - wsgi:app"]

# ---------- testes ----------
FROM base AS test

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project

COPY . .

CMD ["pytest", "-v", "--cov=app", "--cov-report=term-missing"]
