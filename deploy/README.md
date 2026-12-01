# Production : serveur Lightsail à Montréal

BetterSelf tourne sur un seul serveur AWS Lightsail en `ca-central-1` : les données restent au Canada (Loi 25).
Trois conteneurs Docker, décrits dans `compose.prod.yml` :

| Service | Rôle |
|---|---|
| `db` | PostgreSQL 17. Aucun port publié, données dans le volume `betterself_pgdata`. |
| `api` | FastAPI. Applique les migrations Alembic (`alembic upgrade head`) à chaque démarrage. |
| `web` | Caddy : sert le frontend construit, relaie `/api` vers l'API, obtient le certificat HTTPS. |

- Site : <https://betterself.cloutierdev.com>
- Serveur : `ssh ubuntu@15.175.96.96`
- Code sur le serveur : `~/betterself`, une copie de `main` **sans** `.git`.
- Secrets : `~/betterself/deploy/.env` (permissions 600). Ce fichier n'existe que sur le serveur, jamais dans le dépôt.

Toutes les commandes ci-dessous se lancent **depuis le poste de développement**, à la racine du dépôt, sauf indication contraire.

## Mettre à jour la production

À faire après la fusion des PR dans `main`.

### 1. Partir de `main` à jour

```bash
git checkout main && git pull
```

### 2. Vérifier s'il y a de nouvelles migrations

```bash
diff <(ssh ubuntu@15.175.96.96 'ls ~/betterself/backend/alembic/versions') \
     <(git ls-tree --name-only main backend/alembic/versions/ | xargs -n1 basename)
```

Si une migration apparaît, la relire : elle s'appliquera seule au redémarrage de l'API. La sauvegarde de l'étape suivante est alors indispensable.

### 3. Sauvegarder la base

```bash
ssh ubuntu@15.175.96.96 'mkdir -p ~/sauvegardes && chmod 700 ~/sauvegardes
  f=~/sauvegardes/avant-deploiement-$(date -u +%Y%m%dT%H%M%SZ).sql.gz
  docker exec betterself-db-1 pg_dump -U betterself betterself | gzip > "$f" && chmod 600 "$f" && ls -la "$f"'
```

Lightsail prend aussi un instantané complet du serveur chaque jour à 7 h UTC (`infra/lightsail.yaml`). Cette sauvegarde-ci capture l'état juste avant la mise à jour.

### 4. Copier le code

Le code va dans un dossier neuf, qui remplace l'ancien. L'ancien est gardé dans `~/betterself.prev` pour un retour en arrière, et `deploy/.env` est recopié.

```bash
git archive --prefix=betterself.new/ main | ssh ubuntu@15.175.96.96 'set -e
  rm -rf ~/betterself.new && tar -x -C ~
  cp -p ~/betterself/deploy/.env ~/betterself.new/deploy/.env
  rm -rf ~/betterself.prev && mv ~/betterself ~/betterself.prev && mv ~/betterself.new ~/betterself'
```

Un dossier neuf, plutôt qu'une copie par-dessus, fait disparaître les fichiers supprimés du dépôt.

### 5. Reconstruire et redémarrer

```bash
ssh ubuntu@15.175.96.96 'cd ~/betterself && docker compose -f deploy/compose.prod.yml --env-file deploy/.env up -d --build'
```

La construction prend quelques minutes : le serveur n'a que 1 Go de mémoire, plus 2 Go d'espace d'échange. La base n'est pas recréée, et le site est indisponible quelques secondes au redémarrage.

### 6. Vérifier

```bash
ssh ubuntu@15.175.96.96 'docker ps --format "{{.Names}} {{.Status}}"; docker logs --since 5m betterself-api-1 2>&1 | tail -20'
curl -s -w ' %{http_code}\n' https://betterself.cloutierdev.com/api/health   # {"status":"ok"} 200
curl -s -o /dev/null -w '%{http_code}\n' https://betterself.cloutierdev.com/  # 200
```

`api-1` passe à `(healthy)` environ 30 secondes après le démarrage.

### Faire de la place (de temps en temps)

Chaque construction laisse d'anciennes images Docker :

```bash
ssh ubuntu@15.175.96.96 'docker image prune -f && docker builder prune -f && df -h /'
```

## Revenir en arrière

**Code seulement** (aucune migration dans la mise à jour) :

```bash
ssh ubuntu@15.175.96.96 'set -e
  mv ~/betterself ~/betterself.rate && mv ~/betterself.prev ~/betterself
  cd ~/betterself && docker compose -f deploy/compose.prod.yml --env-file deploy/.env up -d --build'
```

**Avec une migration** : Alembic ne revient pas en arrière tout seul. Il faut restaurer la sauvegarde de l'étape 3, qui efface ce qui a été saisi depuis :

```bash
ssh ubuntu@15.175.96.96 'cd ~/betterself && c="docker compose -f deploy/compose.prod.yml --env-file deploy/.env"
  $c stop api web
  docker exec betterself-db-1 psql -U betterself -d postgres -c "DROP DATABASE betterself WITH (FORCE)" -c "CREATE DATABASE betterself OWNER betterself"
  gunzip -c ~/sauvegardes/<fichier>.sql.gz | docker exec -i betterself-db-1 psql -q -U betterself -d betterself
  $c up -d'
```

Revenir ensuite au code précédent comme ci-dessus.

## Première installation

Cette procédure a servi à créer le serveur. Elle n'est à refaire que pour un nouveau serveur.

1. **Serveur** : pile CloudFormation `betterself`, à partir de `infra/lightsail.yaml`, en `ca-central-1` avec le profil AWS `betterself`. La clé SSH `betterself-ssh` doit être importée dans Lightsail avant, et `SshAllowedCidr` doit contenir l'adresse IP de l'administrateur.
2. **DNS** : un enregistrement A `betterself.cloutierdev.com` vers l'IP fixe (sortie `PublicIp` de la pile).
3. **Sécurisation et Docker** :
   ```bash
   ssh ubuntu@<ip> 'bash -s' < infra/securiser-serveur.sh
   ```
   Se reconnecter ensuite pour que le groupe `docker` prenne effet.
4. **Code** : étape 4 ci-dessus, sans les lignes `cp` et `mv` de l'ancien dossier (renommer simplement `~/betterself.new` en `~/betterself`).
5. **Secrets** : sur le serveur, `~/betterself/deploy/init-env.sh`, puis saisir `SMTP_USER` et `SMTP_PASSWORD` dans `deploy/.env`. Ce sont des identifiants SMTP d'Amazon SES (console SES → *SMTP settings*), pas des clés d'accès AWS. Le domaine doit être vérifié dans SES à Montréal.
6. **Démarrage** : étape 5 ci-dessus. Caddy obtient le certificat HTTPS au premier démarrage, une fois le DNS en place.
7. **Catalogue Open Food Facts** : il n'est pas géré par Alembic. Le plus simple est de le copier depuis la base de développement :
   ```bash
   (cd backend && uv run python -m betterself.scripts.catalog_transfer export ../catalogue.jsonl.gz)
   scp catalogue.jsonl.gz ubuntu@<ip>:~
   ssh ubuntu@<ip> 'cd ~/betterself && c="docker compose -f deploy/compose.prod.yml --env-file deploy/.env"
     $c cp ~/catalogue.jsonl.gz api:/tmp/catalogue.jsonl.gz
     $c exec api python -m betterself.scripts.catalog_transfer import /tmp/catalogue.jsonl.gz'
   ```
   Même procédure pour mettre à jour le catalogue plus tard : le nouveau remplace l'ancien d'un seul coup, sans interrompre l'application.

## Si l'adresse IP de l'administrateur change

Le SSH n'est ouvert qu'à une adresse IP. Si elle change, mettre à jour la pile avec la nouvelle :

```bash
aws cloudformation update-stack --stack-name betterself --use-previous-template \
  --parameters ParameterKey=KeyPairName,UsePreviousValue=true \
               ParameterKey=SshAllowedCidr,ParameterValue=$(curl -s https://checkip.amazonaws.com)/32 \
  --region ca-central-1 --profile betterself
```

En attendant, la console SSH du navigateur de Lightsail reste accessible.

## Alertes sur les courriels (SES)

La pile CloudFormation `betterself-ses` (`infra/alertes-ses.yaml`) envoie un courriel à `AlertEmail` quand le taux de rebonds atteint 4 % ou le taux de plaintes 0,08 %. Ces seuils sont un peu sous ceux où AWS met le compte en observation (environ 5 % et 0,1 %). Un second courriel arrive quand le taux redescend.

```bash
aws cloudformation deploy --stack-name betterself-ses --template-file infra/alertes-ses.yaml \
  --parameter-overrides AlertEmail=info@cloutierdev.com --region ca-central-1 --profile betterself
```

À la création, l'adresse reçoit un courriel « AWS Notification - Subscription Confirmation » : il faut cliquer sur le lien, sinon aucune alerte n'est envoyée.

En cas d'alerte : console SES → *Reputation metrics* pour les taux, et *Suppression list* pour les adresses rejetées.
