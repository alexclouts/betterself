# ADR: Choix d'une base de données PostgreSQL

## Contexte

Nous avons besoin d'une technologie afin de conserver les données de l'application (compte, profils, mesures, objectifs, aliments, recettes, etc). La plupart de ces données sont relationnelles et comprennent des clés étrangères et des contraintes. Nous avons eu recours à _SQLite_ pour le MVP, mais l'intégration d'**Open Food Facts** a entraîné la migration vers un nouveau choix de technologie.

Un choix technologique a également dû être fait pour importer et traiter les données en provenance d'_OpenFoodFacts_. Avant d'écrire cet ADR, elle utilisait _SQLite_, mais les pistes envisagées pendant la rédaction a entraîné une migration vers PostgreSQL, qui se trouve sous la branche `feature/catalogue-postgresql`.

## Options considérées

- SQLite (le choix initialement adopté)
- PostgreSQL
- MySQL / MariaDB
- MongoDB (solution NoSQL)

## Décision

La base de données principale en développement, en production et en tests sera **PostgreSQL**. Elle fait suite à des choix architecturaux déjà établis pour l'accès (`SQLAlchemy` et `psycopg`), la gestion des migrations (`Alembic`) et l'hébergement (`Docker Compose`).

Le catalogue **Open Food Facts** utilise _DuckDB_ pour filtrer le fichier `CSV` exporté et charger les produits dans un schéma temporaire. Il n'est pas géré par _Alembic_ puisque ses données seront régulièrement mises à jour.

## Avantages

- **Intégrité des données**. Le moteur vérifie les contraintes `CHECK` du modèle, les clés étrangères et les types `ENUM` et `UUID`.
- **Accès concurrent: nécessaire pour une application multi-utilisateurs**. PostgreSQL peut gérer plusieurs utilisateurs à la fois grâce au verrouillage de lignes. _SQLite verrouille toute la base de données pendant l'écriture, ce qui est un enjeu d'efficacité considérable_.
- **Mise à jour sans interruption**. Comme PostgreSQL permet de créer et de supprimer des schémas à l'intérieur d'une transaction, l'échange est immédiat: une recherche en cours voit l'ancien ou le nouveau catalogue, jamais un catalogue à moitié chargé.
- **Aucune dépendance à l'API externe**. Ni la limite de requêtes ni une panne d'OpenFoodFacts ne touchent la recherche.
- **Écosystème robuste et répandu**. PostgreSQL est open source, très répandu et offert chez la plupart des hébergeurs. Il offre des fonctionnalités plus poussées que les besoins actuels (`pg_trgm` et `JSONB`), ce qui laisse une porte ouverte pour l'optimisation.

## Inconvénients

- **Infrastructure plus complexe**. SQLite nécessitait un seul fichier, tandis que l'environnement de _PostgreSQL_ nécessite un serveur, l'utilisateur de `Docker` et l'ajout d'un service dans la CI.
- **Accès du Raspberry Pi**. Le _cronjob_ devra pouvoir écrire dans la base de production, alors qu'un fichier _SQLite_ n'entraînait pas ces recours. Il faudra d'ailleurs lui attribuer un rôle dédié. Cette embûche sera traité lors de la configuration du Raspberry Pi.
- **Mise à jour des données du catalogue**. Ce point est lié à _OpenFoodFacts_. L'usage de PostgreSQL nous contraint à une version statique des données, qui se met à jour uniquement lorsque les données sont exportées.

## Alternatives rejetées

- **SQLite comme base principale** dû à sa concurrence limitée et à son _typage_ permissif. Une base hybride pour le catalogue et les données de l'application entraînait aussi une complexité de gestion : 2 technologies de stockage, et deux gestion des pannes.
- **MySQL / MariaDB** : pas d'index partiels, et les schémas ne peuvent pas être modifiés à l'intérieur d'une transaction. La mise à jour du catalogue serait plus difficile, surtout lorsqu'elle est utilisée activement.
- **MongoDB**. Les données sont fortement relationnelles, ce qui rend cette technologie beaucoup moins adaptée aux besoins actuels.
- **API OpenFoodFacts** (pour la gestion du catalogue uniquement). Cette solution impose un _rate limit_ beaucoup trop serré, ce qui rend impossible son utilisation à plusieurs utilisateurs.

## Conclusion

_PostgreSQL_ est la solution privilégiée pour les données fortement relationnelles, la possibilité d'accéder aux données de manière concurrente et pour la protection de leur intégrité grâce aux validations de contraintes.
