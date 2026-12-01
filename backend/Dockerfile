# Image de production de l'API. Construite depuis la racine du dépôt
# (voir deploy/compose.prod.yml).
FROM python:3.14-slim-trixie

COPY --from=astral/uv:0.12.21 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dépendances d'abord : cette couche est réutilisée tant que uv.lock ne change pas.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY backend/src ./src
RUN uv sync --frozen --no-dev

RUN useradd --system --uid 1000 betterself
USER betterself

EXPOSE 8000

# Applique les migrations, puis démarre l'API. Seul Caddy la joint (réseau Docker).
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn betterself.main:app --host 0.0.0.0 --port 8000 --workers 2 --proxy-headers --forwarded-allow-ips '*'"]
