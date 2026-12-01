# Image de production du frontend : construit l'app, puis la sert avec Caddy,
# qui obtient le certificat HTTPS et relaie /api vers l'API.
# Construite depuis la racine du dépôt (voir deploy/compose.prod.yml).
FROM node:24-trixie-slim AS build

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

# Le client API est généré à partir du schéma OpenAPI du backend.
COPY backend/src/betterself/openapi.json /app/backend/src/betterself/openapi.json
COPY frontend ./
RUN npm run generate:api && VITE_API_URL=/api npm run build


FROM caddy:2.10-alpine
COPY --from=build /app/frontend/dist /srv
COPY deploy/Caddyfile /etc/caddy/Caddyfile
