#!/usr/bin/env bash
# Crée deploy/.env à partir de deploy/.env.example, avec des secrets aléatoires.
# Ne remplace jamais un deploy/.env existant : changer POSTGRES_PASSWORD après
# l'initialisation de la base la rendrait inaccessible.
# Les secrets ne sont jamais affichés.
set -euo pipefail
cd "$(dirname "$0")"

if [ -e .env ]; then
  echo "deploy/.env existe déjà : rien à faire."
  exit 0
fi

umask 077
postgres_password=$(openssl rand -hex 32)
secret_key=$(openssl rand -base64 64 | tr -d '\n')

sed -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=${postgres_password}|" \
    -e "s|^SECRET_KEY=.*|SECRET_KEY=${secret_key}|" \
    .env.example > .env
chmod 600 .env

echo "deploy/.env créé. Reste à saisir SMTP_USER et SMTP_PASSWORD :"
echo "  nano $(pwd)/.env"
