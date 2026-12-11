---
title: "Les bons outils"
header: ""
date: 2026-12-11T18:36:00.000Z
description: "Les bibliothèques et outils utilisés pour concevoir BetterSelf, classés par catégorie avec la raison de chaque choix, suivis des dix apprentissages tirés du projet."
tags:
  - Bilan
  - Outils
  - Open Source
  - Apprentissages
  - IA
categories:
  - Livraison finale
---

{{< img
src="preview.png"
alt="Preview"
caption=""
width="500">}}

# Choix des outils

Ce projet a été rendu possible grâce à de nombreuses bibliothèques _open source_ dont je me suis servi afin de faciliter la réalisation des différentes étapes du projet. Voici un résumé des outils utilisés, séparés par catégories qui leur correspond.

_NB: Tableau construit par l'IA_.

## Backend

| Technologie               | Rôle                      | Pourquoi ce choix                                                                                                                                            |
| ------------------------- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **FastAPI + Pydantic**    | API et validation         | Rapide à écrire, typé. Génère automatiquement la spec OpenAPI, ce qui alimente Orval côté frontend. Pydantic valide les données entrantes et sortantes.      |
| **SQLAlchemy + Alembic**  | ORM et migrations         | ORM Python de référence. Alembic versionne le schéma de la base et permet de le faire évoluer sans perte de données.                                         |
| **psycopg**               | Pilote PostgreSQL         | Pilote PostgreSQL standard et maintenu, compatible avec SQLAlchemy.                                                                                          |
| **argon2-cffi / passlib** | Hachage des mots de passe | Argon2 est l'algorithme recommandé aujourd'hui (gagnant de la Password Hashing Competition). passlib simplifie la vérification et la migration des hachages. |
| **python-jose**           | Jetons JWT                | Authentification sans état entre le frontend et l'API.                                                                                                       |
| **pytest**                | Tests                     | Framework de test Python standard : concis, avec des fixtures pratiques pour la base de données et le client API.                                            |

## Données

| Technologie         | Rôle                 | Pourquoi ce choix                                                                                                                                                         |
| ------------------- | -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **PostgreSQL 17**   | Base de données      | Remplace SQLite. Les index GIN permettent une recherche performante dans le catalogue Open Food Facts, et une seule base sert toute l'application. Voir l'ADR PostgreSQL. |
| **Open Food Facts** | Catalogue d'aliments | Base de données libre et ouverte, avec les valeurs nutritives et les codes-barres.                                                                                        |
| **DuckDB**          | Filtrage de l'export | Traite le très gros export d'Open Food Facts localement et rapidement en SQL, sans serveur, pour ne garder que les produits utiles.                                       |

## Frontend

| Technologie                        | Rôle                     | Pourquoi ce choix                                                                                                                                                       |
| ---------------------------------- | ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **React + Vite + TypeScript**      | Base de l'application    | Écosystème mature. Vite offre un démarrage et un rechargement quasi instantanés, et TypeScript détecte les erreurs avant l'exécution.                                   |
| **Tailwind 4**                     | Style                    | Style écrit directement dans les composants, cohérent et sans CSS mort.                                                                                                 |
| **TanStack Query**                 | Données serveur          | Découvert grâce à l'IA. Gère le cache, le rechargement et les états de chargement et d'erreur des appels à l'API.                                                       |
| **Zustand**                        | État partagé             | Gestion d'état minimaliste, avec beaucoup moins de code répétitif que Redux.                                                                                            |
| **React Router**                   | Navigation               | Solution standard pour les routes d'une application React.                                                                                                              |
| **Orval**                          | Client API généré        | Génère le client à partir de l'OpenAPI de FastAPI. Règle directement le problème des endpoints inventés par l'IA : si l'endpoint n'existe pas, le code ne compile pas.  |
| **zxing-wasm**                     | Lecture des codes-barres | Préféré au BarcodeDetector natif (absent de certains navigateurs) et à son polyfill seul, après la question « pourquoi pas seulement le polyfill ? ». Voir l'ADR ZXing. |
| **vite-plugin-pwa**                | Application installable  | Rend l'application installable sur téléphone sans passer par un magasin d'applications.                                                                                 |
| **Figtree / Poppins (Fontsource)** | Polices                  | Polices hébergées avec l'application, sans appel à Google Fonts, ce qui est mieux pour la vie privée et le fonctionnement hors ligne.                                   |

## Outillage

| Technologie        | Rôle                       | Pourquoi ce choix                                                                                                                       |
| ------------------ | -------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| **uv**             | Environnement Python       | Gestionnaire de paquets et d'environnements très rapide, qui remplace pip, venv et pip-tools.                                           |
| **ESLint**         | Qualité du code frontend   | Détecte les erreurs et les mauvaises pratiques en JS/TS.                                                                                |
| **jscpd**          | Code dupliqué              | Repère les copier-coller, un problème fréquent dans le code généré par l'IA.                                                            |
| **Mailpit**        | Courriels en développement | Intercepte les courriels (vérification de compte, etc.) en local, sans jamais les envoyer pour vrai.                                    |
| **Caddy**          | HTTPS en production        | Serveur web qui obtient et renouvelle automatiquement les certificats HTTPS, avec une configuration minimale.                           |
| **Docker Compose** | Lancement de l'application | Lance tous les services (API, base de données, frontend) avec une seule commande, de façon identique en développement et en production. |
| **Hugo**           | Blogue                     | Générateur de site statique rapide : le blogue est fait de simples fichiers Markdown, sans base de données.                             |

## Pourquoi ces choix

Certaines bibliothèques m'ont été suggérées par l'IA, tandis que d'autres viennent de mon propre cru. C'est le cas, par exemple, de `jscpd` pour la détection du code dupliqué, **OpenFoodFacts** comme source de données et la technologie **PWA** pour l'installation sur les appareils mobiles. Il serait difficile de décrire précisément les raisons derrière l'usage de chaque outil utilisé (ils sont très nombreux), mais les décisions les plus importantes ont été documentés au sein des [ADR](https://github.com/alexclouts/betterself/blob/main/docs/adr/) présents sur le dépôt.

# Les apprentissages

La réalisation d'un projet de cet envergure m'a fait apprendre beaucoup de choses. Je présenterai donc **10 apprentissages** que j'ai pu faire tout au long de cette expérience.

1. **Utiliser l'IA efficacement.** Le simple fait d'utiliser l'IA ne suffit pas à concevoir un projet complexe en claquant des doigts. Il faut savoir l'utiliser de la bonne manière pour être efficace et obtenir le résultat attendu.

2. **Le contexte et les skills sont importants.** Le contexte compte souvent plus que le choix de l'outil. _Perplexity_ a été délaissé pour cette raison. C'est aussi grâce à ma curiosité que j'ai découvert l'existence des `skills` et du `context` que je pouvais ajouter dans le répertoire `.claude`, bien que je n'ai pas eu recours à cette méthode durant le projet, c'est quelque chose que je vais employer dans le futur.

3. **Le rôle du développeur se transforme.** J'ai appris à jouer un nouveau rôle lors de la conception du projet. Pour reprendre l'analogie, je suis devenu un _chef d'orchestre_ : je m'assure que ma vision soit comprise, tandis que l'IA est le musicien qui opère sa magie.

4. **Utiliser les outils de GitHub.** Avant ce projet, mon utilisation de GitHub était rudimentaire. J'utilisais cette plateforme comme un simple gestionnaire de versions pour mon projet. À chaque semaine, je téléversais la nouvelle version de l'application sur mon répertoire : sans _branche_, sans _commit_, sans _issues_. Grâce au cours, j'ai appris à l'utiliser d'une manière **propre et professionnelle**. Visual Studio m'a aussi permis de mettre ces connaissances en application.

5. **La gestion d'une infrastructure réelle.** Comme je l'ai mentionné, c'est la première fois que je déploie un site Web. J'ai donc appris à connaître les étapes à suivre : configuration du DNS, DKIM et DMARC, demande de sortie du _sandbox_ SES, gestion de budget lié au coût de déploiement et de maintenance.

6. **Les enjeux liés à l'hébergement des données.** Au Québec, la _Loi 25_ s'applique au contenu informatique aussitôt que des données personnelles doivent être hébergées. Puisque c'est le cas de mon application, il a fallu que je me renseigne à ce sujet afin de connaître les implications d'une telle démarche et pour m'assurer que la politique de confidentialité répondait aux exigences.

7. **La résolution des problèmes.** Évidemment, tous les problèmes que j'ai nommé en cours de développement sont des leçons que j'ai apprises. Allant d'un simple _bug_ technique aux mesures de sécurité, les questions que j'ai posé à Claude sont des éléments que j'ignorais auparavant et qui m'ont aidé à comprendre ce que je fais.

8. **Les besoins de l'application évoluent rapidement.** Effectivement, aussitôt que la _V1_ a été produite et publiée, la _V2_ se faisait déjà attendre. Quand j'ai rédigé le `README` il y a quelques mois, je croyais que ces idées seraient amplement suffisantes pour marquer le projet comme étant "**Terminé**". Je réalise maintenant que j'ai encore autant d'_Issues_ ouverts que ceux qui sont résolues. J'ai dû apprendre à **tracer une ligne** entre ce qui sera livré dans le cadre de ce cours et ce qui sera ajouté par la suite lorsque l'évaluation sera terminée.

9. **Les tests unitaires, pipeline CI et protection de la branche.** Ces 3 composantes servent de remparts afin de protéger les lignes de code intégrés au dépôt. Avant ce projet, j'ignorais l'existence même du _pipeline CI_ et des mesures permettant de protéger la branche principale. Quant aux tests unitaires, je ne connaissais pas leur utilité réelle et je les voyais plutôt comme une _étape futile_ exigée par les entreprises, qui ralentit le développement au lieu de l'optimiser. Cette application m'a permis de comprendre leur valeur et leur bien-fondé.

10. **La protection des secrets.** Finalement, ce dernier point est particulièrement important. J'ai appris à faire attention à ne pas révéler mes **clés d'API**, mes identifiants SMTP et à gérer les fichiers que je devais conserver dans le `.gitignore` puisqu'ils sont sensibles ou trop volumineux. Pour un projet hébergé localement sur un réseau privé, les répercussions sont moindres. Par contre, l'exposition à Internet change la donne et nécessite d'être plus vigilant à chacune des étapes.

# Mot de la fin

Voilà qui met fin au développement de l'application _BetterSelf_. Au total, **27 articles** ont été publiés sur mon blogue, chacun décrivant l'évolution du projet au fur et à mesure. J'ai particulièrement apprécié la liberté offerte pour les choix de technologie utilisée et le fait qu'il soit bien adapté à la réalité d'aujourd'hui. Selon moi, il faut que les institutions académiques puissent reconnaître le potentiel de l'IA, surtout dans le domaine du génie logiciel. Ce projet est une excellente opportunité de nous apprendre à l'utiliser.

Pour ma part, je ne m'attendais pas à devoir y consacrer autant d'heures à chaque jour, comme je l'ai fait tout au long de la session. Ça a représenté un défi de taille pour moi : j'ai aussi dû apprendre à jongler avec un travail à temps plein et un deuxième cours universitaire durant cette période. Malgré cela, je crois être parvenu à relever le défi.

Je tiens également à remercier la ressource à l'encadrement pour cette opportunité. J'ai eu beaucoup de plaisir à sa réalisation.

[Retour]({{< relref "/posts" >}})
