---
title: "Jalon 3: Évolution du projet"
header: ""
date: 2026-12-03T12:44:00.000Z
description: "La remise du Jalon 3 présente un résumé des défis que j'ai rencontré durant la conception. J'explique ce que je ferais différemment si j'avais à recommencer le projet."
tags:
  - Github
  - Fusion
  - Défi
  - Problème
  - IA
categories:
  - Développement
---

{{< img
src="preview.png"
alt="Preview"
caption=""
width="500">}}

# L'évolution du projet

Cet article vise à offrir un récapitulatif des phases de développement depuis la réalisation du Jalon 2. Je ferai le point sur les grandes lignes du projet, en partageant les problèmes que j'ai rencontré en cours de route. De plus, je joindrai deux transcriptions de session qui démontrent bien, à mon avis, de quelle façon j'utilise l'IA à chaque étape du développement. Finalement, je décrirai les façons de faire qui ont bien fonctionné, les défis qui m'ont poussé à changer ma méthode de travail en cours de route et ce que j'ai fait pour les surmonter efficacement.

## La gestion des fusions

Au début du projet, j'avais encore très peu d'expérience avec le fonctionnement de _Github_. Je ne voyais pas l'intérêt de créer des nouvelles branches et de faire des **PR** plutôt que de simplement mettre à jour ma branche principale à chaque modification. Cependant, plus le projet évoluait, plus je me retrouvais à gérer différents aspects du travail en parallèles. C'est à partir de ce moment, vers la semaine 7 de la session, que j'ai commencé à travailler avec ces outils. J'ai compris que leur usage aidait à mieux organiser mon code, bien que je travaille seul sur ce projet. Cependant, cela m'a aussi occasionné des défis supplémentaires auxquels je n'avais pas pensé.

## Un problème en cascade

Pendant le développement, la gestion des _pull requests_ est devenu un défi à quelques occasions. C'est d'ailleurs possible de voir, sur la page du **Source Control**, que j'ai souvent travaillé sur plusieurs branches simultanément. Effectivement, les questions que je posais à l'IA apportaient des changements au code sans que ceux-ci aient un lien avec la fonctionnalité en soi, ce qui menait à la création de plusieurs branches distincts.

{{< img
src="screenshot1.png"
alt="Screenshot 1"
caption=""
width="500">}}

### La migration des données de Open Food Facts

En écrivant l'ADR portant sur mon choix de base de données `PostgreSQL`, une conversation avec Claude a suscité un questionnement au sujet de la façon de traiter les données provenant d'_OpenFoodFacts_.

J'utilise effectivement _PostgreSQL_ pour gérer les données de mon application, mais l'extraction des données provenant d'_OFF_ générait encore un fichier _SQLite_. Cela faisait en sorte que la recherche était répartie sur deux technologies de bases de données différentes, entraînant ainsi une complexité supplémentaire. Cette complexité est surtout liée à la gestion des doublons : Pour afficher les résultats d'une recherche, l'application doit combiner les résultats obtenus lors de la recherche à _OpenFoodFacts_ à ceux contenus dans la banque de données de l'application. Cette fusion peut être source de conflit, ce qui n'est pas idéal. J'ai donc questionné Claude à ce sujet :

#### _Question :_ L'inconvénient ne pourrait-il pas être réglé en adaptant les données de OFF avec PostgreSQL plutôt que SQLite?

Claude m'a expliqué que la migration du catalogue d'_OFF_ vers **PostgreSQL** serait préférable. Elle permettrait de rendre l'architecture plus cohérente avec les choix déjà adoptés et de simplifier le code associé à la recherche d'un aliment en retirant une technologie de l'équation.

## Source de conflit

Ces changements ont mené à la création d'une nouvelle branche `feature/catalogue-postgresql`. Par contre, je n'avais désormais plus aucun accès aux données d'_OFF_ pendant les tests. Seules les données sauvegardées dans ma banque de données étaient disponibles. Je me suis alors dit que le problème se trouvait peut-être dans la migration Alembic qui n'avait pas été fait depuis le changement. J'ai donc essayé de faire un _upgrade_ avec la commande `uv run alembic upgrade head` dans ma console, mais un message d'erreur est apparu :

```
FAILED: Can't locate revision identified by 'b4d8e2f6a913'
```

Dans la hâte, je n'avais toujours pas expliqué à Claude la source de mon problème. Quand je lui ai mentionné que la migration Alembic échouait, Claude m'a expliqué que la migration n'était pas nécessaire, puisque les données d'_OFF_ ne sont pas gérées par Alembic étant donné leur mise à jour récurrente. Ici, mon erreur était de ne pas avoir pris le temps de lire jusqu'au bout la solution proposée par l'IA. Il m'a expliqué comment construire le catalogue, ce qui aurait aussitôt régler mon problème.

Je me suis plutôt rendu sur Github, en me disant que la fusion était certainement la cause de l'erreur. J'ai regardé le statut du _pull request_ et j'ai vu qu'il y avait un conflit entre mes versions, ce qui empêchait la fusion avec la branche principale. J'ai donc apporté les correctifs en supprimant une ligne qui causait le conflit, ce qui m'a permis de la fusionner par la suite.

Cependant, l'exécution de mon pipeline CI échouait, mais je n'arrivais pas à comprendre pourquoi en lisant l'erreur généré :

```
ERROR tests/test_users.py::test_get_user_unauthorized - NameError: name 'get_email_sender' is not defined
ERROR tests/test_users.py::test_get_user_invalid_token - NameError: name 'get_email_sender' is not defined
================== 96 passed, 3 warnings, 345 errors in 4.58s ==================

```

### Réponse de Claude

**Cause :** Tu as fait le merge de main sur GitHub. Le conflit se trouvait dans backend/tests/conftest.py, sur deux imports :

- la branche ajoutait `from models.catalog_models import ...` ;
- main ajoutait `from betterself.core.email import get_email_sender`.

En résolvant le conflit, tu as gardé le premier et supprimé le second. Les deux sont nécessaires. Sans le second, les fixtures plantent avec `NameError: name 'get_email_sender' is not defined`, et c'est pour ça que le CI de la PR #45 échoue.

### Analyse

Claude m'a fait un nouveau _commit_ avec la modification apportée. Par contre, ça ne réglait toujours pas le problème d'accès aux données d'_OFF_. C'est seulement à ce moment que j'ai compris quelle était la cause : le script `build_catalog`, qui est responsable de construire la base de données, n'avait pas encore été appelé depuis la migration vers _PostgreSQL_.

Une fois la correction apportée, j'ai réintégré `main` et j'ai remis de l'ordre en fusionnant toutes les branches actives pour simplifier les prochaines étapes.

Peu de temps après ce conflit, j'ai décidé de mettre en place des règles de protection sur ma branche principale. D'abord, il n'est plus possible de _commit_ des modifications directement : celles-ci doivent obligatoirement passées par un _pull request_ pour être intégrés au projet. Ensuite, les **checks** doivent tous être réussis avant que la fusion soit permise. Dans mon cas, cette protection aurait évité que la nouvelle version de _main_ échoue les tests dû au dernier _PR_.

Le transcript de cette situation est accessible en cliquant sur [ce lien](transcript-conflit-merge.html).

# La solution TanStack Query

Cette solution a été abordée dans l'article portant sur les [ramifications du frontend]({{< relref "/posts/développement/ramifications-frontend" >}}). Peu de temps après avoir commencé à utiliser Claude comme IA principal, il m'a suggéré de mettre en place un nouvel outil afin de gérer les données venant du serveur dans mon application. Cette technologie s'occupe de la mise en cache, du rafraîchissement et de la synchronisation lorsqu'une modification est apportée par l'utilisateur. Elle s'offre également comme solution au _bug_ des résultats mélangés.

Cette solution est particulièrement utile lorsqu'on désire effecter une recherche dynamique des éléments dans une liste. Dans mon cas, ce sont les aliments que l'utilisateur veut manger qui me concernent.

## `useJournalDay`

En prenant connaissance du code généré par Claude, j'ai vu qu'un nouveau répertoire `hooks` était apparu suite aux dernières modifications. J'ai donc cherché à comprendre le rôle occupé par la classe `useJournalDay` dans le code.

Après m'avoir expliqué le rôle d'une composante **hook** dans le frontend d'une application, Claude me suggérait de passer à une bibliothèque `TanStack Query` afin surmonter les limites de l'approche que j'avais adopté jusqu'à ce moment.

### Le rôle d'un hook

En me renseignant sur le sujet, j'ai découvert que le rôle d'un `hook` était de **suivre** le cycle de vie d'une composante et d'y ajouter une logique réutilisable.

## La découverte d'un bug

Après avoir demandé à Claude de configurer le chargement de composantes partagées avec TanStack Query, sa réponse mentionnait également que les autres chargements de l'application utilisent **encore** la méthode de `useEffect`. Je me suis demandé si c'était nécessaire de l'implémenter égalment au sein de ces méthodes et j'ai demandé quels étaient les avantages de faire la migration.

### Les résultats mélangés

Ce problème est dû au temps de réception qui varient après chaque requête. La recherche dynamique (qui affiche les résultats en cours d'écriture) envoie plusieurs requêtes au serveur pendant ce temps. Par la nature des choses, il se peut que la réponse du serveur arrive dans le désordre. La manière de faire jusqu'à présent était d'afficher de la dernière donnée reçue à l'écran, qui peut aussi bien être celle de la première recherche effectuée par l'application. La solution proposée par _TanStack Query_ consistait à créer une nouvelle entrée dans le cache par terme saisi. De cette manière, on annule les requêtes inutiles si l'entrée en cache n'est plus valide.

Par conséquent, j'ai demandé à l'IA d'effectuer la migration de _TanStack Query_ pour les autres composantes. Sa mise en place a aussi eu pour effet d'améliorer la structure du code et la performance du mécanisme de recherche.

### Ajouter un délai

Le _timeout_ était déjà en place avant d'ajouter cette bibliothèque au sein du projet. Pour reproduire ce comportement, elle m'a suggéré de créer un _hook_ qui suivra le cycle de vie de la recherche. Il s'interpose entre la dernière entrée saisie par l'utilisateur et le moment où l'application lance une requête au serveur. Cette fonction cherchait à configurer un délai de `300 ms` entre les deux étapes.

## Analyse

C'est souvent grâce à l'IA que j'en apprends davantage sur les possibilités d'optimisation de mon architecture. Je m'intéresse à une technologie abordée lors d'une conversation, ce qui débouche vers une découverte parfois surprenante.

Le transcript lié à ce problème est accessible via [ce lien](transcript-resultats-melanges.html).

# Si j'avais à recommencer

J'ai fait beaucoup d'apprentissages au sujet de ma méthode de travail depuis le début du projet. En commençant par l'utilisation des outils, j'ai compris que le **contexte** est une notion importante lorsqu'on utilise l'IA pour accomplir des tâches plus complexes. J'ai observé une énorme différence quand j'ai changé de modèle pour m'assister à concevoir ce projet. _Pour connaître mon raisonnement derrière ce changement, [consultez cette publication]({{< relref "/posts/développement/ramifications-frontend" >}})_.

Par conséquent, si j'avais à recommencer ce projet, j'aurais aimé prendre le temps d'apprendre à être efficace en utilisant l'IA. J'aurais d'abord fait mes recherches pour connaître quel IA allait le mieux répondre à mes besoins. C'est, selon moi, le choix le plus important lorsqu'on réalise un projet qui dépend autant de l'IA.

Ensuite, je me serais obligé à recourir aux _branches_ pour ajouter des modifications au dépôt et ce, dès les premières étapes du projet. Cette façon de faire permet de regrouper les _commits_ ensemble afin de structurer l'évolution du projet. Elle permet aussi de mettre en place des règles afin de garantir que la version _officielle_ répond à nos critères. Si j'avais su tout cela dès les premiers jours, ma méthode de travail aurait été bien différente.

## Les points positifs

Malgré les défis posés par l'utilisation de l'IA, je suis satisfait de la manière dont les choses ont progressé jusqu'à présent. Étant de nature perfectionniste, j'ai tendance à m'attarder longuement à chaque étape afin que la version actuelle corresponde à la version finale avant de passer à la prochaine fonctionnalité. Par expérience, je sais que c'est rarement le cas une fois que le projet évolue : je finis toujours par oublier quelque chose qui change ma conception initiale et ma méthode de travail. J'ai dû apprendre à reconnaître lorsque c'est le temps de _lâcher le morçeau et de continuer d'avancer_, et je trouve que j'ai réussi à atteindre cet équilibre lors du développement.

### Étape par étape

D'abord, je me suis contenté de concevoir un **backend fonctionnel** qui aborde toutes les fonctionnalités principales. J'ai ensuite développé le _MVP_ afin d'adresser les principales composantes de navigation (boutons de redirection, champs d'écriture, dialogues, etc.). À ce stade, le défi était de ne pas me soucier de l'apparence de ces composantes, mais plutôt de l'aspect **fonctionnel** de l'application en général.

Lorsque j'ai terminé de construire le _MVP_ , c'est alors que je me suis attardé au _UI/UX_. Comme je l'ai mentionné dans [l'article de cette semaine]({{< relref "/posts/développement/scan-code-barres" >}}), c'est définitivement ma partie préférée du développement. J'ai donc passé quelques heures à améliorer l'aspect visuel de l'application afin d'offrir une expérience de navigation intuitive et agréable pour l'utilisateur.

# Conclusion

Cet article marque la fin du processus de développement de l'application. Cette publication est dédié spécifiquement au livrable du **Jalon 3**, mais la plupart des sujets abordés ici font l'objet d'une réflexion plus détaillée dans un article publié précédemment.

À l'heure actuelle, le projet arrive à terme. Bien que le _Jalon 4_ ne soit pas encore remis, l'application est déjà disponible sur [mon site](https://betterself.cloutierdev.com/). Plusieurs fonctionnalités visant à améliorer l'expérience de l'utilisateur seront adressées dans la _V2_. Ce sont principalement des aspects auxquels j'ai réfléchi en testant l'application au fil du temps, mais leur implémentation n'est pas indispensable au bon déroulement de l'application.

[Retour]({{< relref "/posts" >}})
