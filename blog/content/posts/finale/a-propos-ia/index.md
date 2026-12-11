---
title: "À propos de l'IA"
header: ""
date: 2026-12-10T19:28:00.000Z
description: "Le bilan de mon utilisation de l'IA dans le projet : les tâches que je lui ai confiées, de Claude Code aux agents en parallèle, les moments où elle m'a surpris et les limites qui m'ont déçu."
tags:
  - IA
  - Claude Code
  - Copilot
  - Workflow
  - Agents
  - Bilan
categories:
  - Livraison finale
---

{{< img
src="preview.png"
alt="Preview"
caption=""
width="500">}}

# Fin du parcours

Il y a quelques semaines, j'ai commencé le développement de l'application _BetterSelf_, qui a fait l'objet de nombreuses réflexions portant sur les défis et les enjeux associés au développement logiciel dans le contexte actuel. L'idée était simple au départ : apprendre à utiliser l'IA afin d'accélérer le processus de développement tout en gardant la mainmise sur son évolution. Je suis passé d'une IA externe, dont l'absence de contexte entraînait de nombreuses erreurs importantes, à Claude Code intégré directement au dépôt. Par la suite, un cycle de développement s'est progressivement installé : Claude développe sur une branche et ouvre la _PR_, tandis que j'effectue la révision assisté de Copilot avant de fusionner l'ajout à la branche principale.

Cet article est le bilan de ces dernières semaines. Je nommerai les tâches pour lesquelles l'IA m'a été d'une grande utilité, en débutant par le _backend_ en **TDD** jusqu'à l'adoption d'une infrastructure _AWS_. Je décrirai également les moments où celle-ci m'a surpris, par exemple en apportant des nuances sur mon idée d'intégrer un _Raspberry Pi_ au lieu de simplement se montrer d'accord. Je présenterai également ses limites: des suggestions parfois trop rapides, son incapacité à observer le résultat obtenu et l'ajout de code qui entraîne des régressions.

## Méthode de travail

Dans le cadre de ce travail, j'ai surtout utilisé l'IA afin d'**améliorer les méthodes de travail que j'ai adopté au fil du temps**. Pour réussir à concevoir, seul, une application fonctionnelle et véritablement utile dans les délais pévus du cours, je n'ai pas eu le choix de réfléchir à des manières d'optimiser ma stratégie de développement. Quoi de mieux que l'IA pour m'apprendre à utiliser l'IA plus efficacement?

### Le passage à Claude Code

**16 novembre 2026**

Au début du projet, je consultais une IA externe à partir d'une fenêtre de navigation pour m'aider à écrire les premières composantes du _backend_. D'ailleurs, **Perplexity** a été d'une grande utilité pour m'aider à faire des choix techniques adaptés à mes ambitions. Cependant, l'absence de contexte a fait en sorte que l'IA répondait en fonction de ce qu'elle imaginait de mon application, allant jusqu'à inventer des _endpoints_ qui n'existaient pas. Au bout d'un moment, je passais autant de temps à corriger ses suggestions qu'à les appliquer.

Le changement est venu avec Claude Code, qui travaille dans le projet lui-même. Il analyse le dépôt, connaît les fichiers et les façons de faire, et ses propositions s'appuient sur ce qui existe vraiment. J'en ai tiré une conclusion que le reste du projet a confirmée : le contexte compte davantage que l'outil.

J'ai déjà raconté cette transition en détail dans mon article [Les ramifications du frontend](https://alexcloutier.com/legourmet/posts/développement/ramifications-frontend/). J'en parle ici avant de présenter la suite de cette évolution : le flux de PR avec Copilot, puis les agents en parallèle.

### Flux de PR avec Copilot

**23 novembre 2026**

Alors que j'apprenais encore à me familiariser avec cet outil, je me suis questionné au sujet de la meilleure façon de travailler avec l'IA. C'est d'ailleurs à ce moment que j'ai commencé à utiliser des _PR_ pour effectuer les ajouts qui ont suivi. Ainsi, Claude développait une fonctionnalité sur sa propre branche et ouvrait un _PR_. Je demandais ensuite à Copilot de le réviser, comme le ferait un second regard sur le code. Pendant ce temps, je relisais également les modifications apportées et les résumés écrits par Claude. Ce flux me donne deux IA aux rôles distincts, l'une qui écrit et l'autre qui critique, et je garde la décision finale. Il m'a aussi permis de repérer des problèmes que l'agent qui avait écrit le code n'avait pas vus. Cette approche a d'ailleurs été discuté dans mon article portant sur l'[amélioration du workflow](https://alexcloutier.com/legourmet/posts/développement/meilleur-workflow/).

Malheureusement, cette approche n'a pas duré très longtemps. À un certain moment, quand je demandais à Copilot de réviser le code, j'obtenais cette réponse :

```
Copilot was unable to review this pull request because the user who requested the review has insufficient remaining quota. Try requesting a review at a lower effort level.
```

Par souci d'économie budgétaire, j'ai choisi de renoncer à cette façon de faire et de plutôt m'occuper de la révision moi-même. Je reviendrai sur ce sujet un peu plus loin.

### Les agents en parallèle

**29 novembre 2026**

J'ai posé une question qui a changé ma façon de travailler avec l'IA : « _Comment ferais-je pour donner une autre tâche à un agent pendant que tu règles des correctifs ?_ » Jusque-là, je travaillais en série. Je confiais une tâche à Claude, j'attendais, je révisais, puis je passais à la suivante. Initialement, j'avais l'impression d'être _moins productif_ lorsque j'attendais que Claude ait terminé d'apporter ses correctifs.

La réponse a été d'utiliser des **worktrees git** : Chaque agent reçoit son propre répertoire de travail et sa propre branche, sans qu'ils empiètent sur le travail de l'autre. J'ai donc lancé deux agents en même temps.

**Le premier** devait ajouter le bouton « Afficher le mot de passe » (_représenté par un oeil dans le champ d'écriture_) et nettoyer les variables non utilisées sur la page. Je lui avais demandé de me consulter avant de toucher à toute autre variable que celles qu'on avait convenues initialement. Je gardais ainsi la décision sur les changements plus décisifs.

**Le second** devait rédiger les conditions d'utilisation et la politique de confidentialité, en tenant compte de la **Loi 25**. Certaines informations à mon sujet lui étaient inconnues. Il les a donc marquées `[À COMPLÉTER]` au lieu de les inventer. C'est exactement le comportement que je voulais d'une IA qui rédige un document pouvant avoir des impacts juridiques. La [transcription de session](transcript-agents-paralleles.html) présente cet échange avec Claude.

#### Le revers

Tout n'a pas été aussi fluide que j'espérais. Quand j'ai voulu tester la branche du second agent, git m'a répondu : `fatal: 'feature/conformite-politique' is already used by worktree… `. Une branche occupée par un agent ne peut pas être extraite ailleurs. Je ne pouvais donc pas la tester tant que l'agent la gardait.

J'ai compris que le parallélisme peut me faire gagner du temps, mais le coût à payer est parfois celui d'une complexité de gestion supplémentaire qui ne vaut pas la peine. La révision devient également une tâche plus fastidieuse, car elle nécessite de diviser mon attention entre plusieurs composantes qui ne jouent pas le même rôle au sein du projet. La [transcription de session](transcript-worktree.html) est disponible à ce sujet.

# Les tâches accomplies

Évidemment, apprendre à travailler avec l'IA s'est inscrit dans le contexte où elle avait le mandat de m'assister dans la réalisation du projet _BetterSelf_. Cette section s'attardera sur les tâches qu'elle m'a aidé à accomplir.

### Code backend en TDD

Au fil des semaines, j'ai confié à l'IA des tâches très variées. La conception du _backend_ sous forme de TDD a été la partie la plus importante : la modélisation des recettes, la mise en place du mot de passe oublié, le jeton de rafraîchissement et la confirmation de courriel sont des exemples de tâches que j'ai relégué à l'IA. Ces tâches sont présentées dans de nombreux articles que j'ai rédigé au fil des semaines.

### Itérations rapides du UI

L'IA m'a aussi été d'une grande utilité afin d'apporter des modifications rapides sur l'interface. Une fois le MVP constitué, j'ai effectué près de 80 demandes ciblées afin de modifier certains aspects visuels de l'application (ex: barres de proportion des macronutriments et les couleurs associées, mise en place d'un bouton "Retour" fixe, le sélecteur d'unité `SegmentedControl`, changement du _font_, etc.) En quelques heures, je suis parvenu à accomplir ce qui m'aurait pris plusieurs jours de travail autrefois. D'ailleurs, ce sujet est abordé dans mon article portant sur l'[intégration du Barcode Reader](https://alexcloutier.com/legourmet/posts/développement/scan-code-barres/) à la section `Amélioration du UI/UX`.

### Infrastructure et DevOps

Du côté de l'infrastructure, Claude m'a aidé à configurer le serveur _Lightsail_ avec _CloudFormation_ avant d'effectuer la migration du projet sur celui-ci. Il m'a aussi aidé à configurer le service **SES** avec DKIM, MAIL FROM et DMARC et à faire ma demande pour sortir du _sandbox_ imposé par AWS d'emblée. Avec un accès direct à mon compte, il s'est aussi occupé de fixer un budget AWS et de mettre _CloudWatch_ en place afin de m'envoyer des alertes lorsque c'est nécessaire. Encore une fois, l'économie de temps est le plus grand avantage que l'IA m'a procuré. Puisque je n'avais jamais déployé de site Web auparavant, la plupart de ces étapes m'étaient inconnus.

### Des conseils techniques

Une des tâches les plus importantes, à mon avis, était de me conseiller sur le choix des technologies à mettre en place. À plusieus reprises je lui ai demandé de me décrire les avantages et les inconvénients des stratégies que je voulais implémenter. Ce fût le cas, par exemple, de l'intégration d'un `Raspberry Pi` que je lui ai suggéré. L'idée initiale était d'utiliser le _Pi_ comme serveur pour héberger les données provenant d'**OpenFoodFacts**. Elle allait aussi s'occuper d'effectuer certaines opérations, telles que les mises à jour hebdomadaires des données auxquelles mon application a accès. Cette situation fait d'ailleurs l'objet d'une [transcription de session](transcript-raspberry-pi.html) portant sur ma conversation avec l'IA à ce sujet. De plus, après avoir considéré mes critères pour le choix d'un hébergeur, Claude m'a aidé à trancher entre _Railway_, _OVHCloud_, _AWS_ et _Patrii Cloud_ après avoir évalué le coût mensuel de chaque option. Ce choix fait aussi l'objet d'une [ADR](https://github.com/alexclouts/betterself/blob/main/docs/adr/aws-lightsail-hosting/index.md) et d'une [transcription](transcript-choix-hebergeur.html).

Je vous invite aussi à consulter l'article portant sur l'[envoi de courriels et déploiement](https://alexcloutier.com/legourmet/posts/développement/courriels-deploiement/) pour en savoir davantage sur le choix de l'hébergeur et sur la mise en place de l'infrastructure.

### Écriture de la documentation

À certains moments, j'ai eu recours à l'IA pour me proposer des arguments et une structure lors de la rédaction des **ADR** (choix de la technologie _ZXing_ - lecteur de code-barres, jeton SHA-256 et _PostgreSQL_). Elle a aussi écrit la description des articles de ce blogue et s'est occupé de la **mise en page** des transcriptions de session en retirant les sections non-pertinentes, telles que les appels d'outils par Claude et certains passages superflus. Malgré tout, la documentation est la partie du travail que j'ai le moins relégué à l'IA. Je tenais à ce que le contenu des articles de ce blogue soit de mon cru.

### Débogage sur les appareils

Finalement, l'IA m'a aidé à configurer les environnements de test sur les différentes plateformes utilisées. La particularité du projet est qu'il est conçu pour être majoritairement utilisé sur sa **version mobile**. D'ailleurs, la méthode utilisée n'est pas la même pour iOS que pour Android, ce qui a entraîné des défis supplémentaires impliquant, entre autre, le recours au _port forwarding_ et à une connexion USB pour visualiser l'application en développement. Une [transcription de session](transcript-debogage-mobile.html) décrivant cette partie est disponible. De plus, la section **Premier pas sur mobile** de [mon article](https://alexcloutier.com/legourmet/posts/développement/scan-code-barres/) élabore ce sujet davantage.

# Surprises et déceptions

Plusieurs événements ont suscité des surprises et des réflexions intéressantes durant la conception. Je vous présenterai quelques exemples des situations les plus marquantes.

### La race condition des aliments

**15 novembre 2026**

Cette situation a déjà été abordé au sein de mon compte-rendu du **Jalon 3** et de l'article intitulé [Les ramifications du frontend](https://alexcloutier.com/legourmet/posts/développement/ramifications-frontend/) donc j'en parlerai que brièvement ici. Le problème identifié par Claude est certainement celui qui m'a le plus étonné. Dans un contexte où le temps dédié aux tests est plus limité, ce genre de bogue peut facilement _passer entre les craques du tapis_. J'étais content que l'IA me suggère de passer à **TanStack Query** pour contourner les limitations imposées par mon code. La [transcription de session](https://alexcloutier.com/legourmet/posts/développement/remise-jalon-3/transcript-resultats-melanges.html) est disponible également.

### Les nuances du Raspberry Pi

**17 novembre 2026**

Comme discuté précédemment, j'ai été étonné de la réponse que m'a offert Claude lorsque je lui ai proposé mon idée d'utiliser un **Raspberry Pi** pour héberger les données d'_OpenFoodFacts_.

L'IA ne m'a pas simplement donné raison. Elle l'a **déconseillé pour l'hébergement**, à cause de la latence, des pannes possibles et de l'exposition de mon IP résidentielle. Elle m'a plutôt proposé un autre rôle pour le `Pi` : un poste de traitement qui télécharge la mise à jour, le filtre avec `DuckDB` et fait parvenir un petit fichier au serveur. J'ai surtout apprécié qu'elle nuance mon idée au lieu de l'approuver pour me dire ce que je voulais entendre.

### Correction de ses erreurs

**22 novembre 2026**

Quand j'ai considéré mes options au sujet de l'utilisation des données d'_OpenFoodFacts_, l'IA m'a initialement dit, le 17 novembre dernier, que la recherche par code-barres offerte par l'API était **beaucoup plus permissive** que la recherche par mot-clés. Quelques jours plus tard, durant une conversation portant sur le même sujet, Claude a reconnu son erreur et s'est corrigé lui-même. En réalité, la limite n'était pas si différente : elle permettait seulement 15 requêtes/minute par adresse IP. Cependant, celle-ci est partagée entre tous les utilisateurs de l'application, ce qui signifie qu'elle est très limitée. La [transcription de session](transcript-correction-code-barres.html) est disponible à ce sujet. On y trouve mes 2 questions ainsi que les réponses offertes par Claude.

### La sécurité de SMTP

**1 décembre 2026**

Dans un souci de limiter l'exposition de mes données sensibles dans le dépôt, j'ai demandé à l'IA s'il valait mieux de ne pas publier les mesures de sécurité mises en place au sein de l'application. Il m'a plutôt expliqué que **la sécurité ne repose pas sur le secret de ces réglages**, puisque ces paramètres peuvent tout de même être découverts depuis l'extérieur si quelqu'un tente de s'introduire sur le serveur. Au lieu de le configurer à ma place, j'ai demandé à Claude de m'expliquer les étapes que je devais accomplir afin de configurer mes identifiants SMTP. J'ai été agréablement surpris de la précision des étapes proposées. En quelques minutes, tout avait été complété sans tracas. La [transcription de session](transcript-securite.html) est également offerte dans le dépôt.

## Déceptions et limites

Bien que l'IA soit un outil particulièrement aidant, cette technologie présente certains inconvénients qui méritent une attention particulière dans cet article. Je vous parlerai maintenant des aspects que j'ai moins apprécié en travaillant avec elle.

### Trop rapide

**23 octobre 2026**

C'est un problème que j'ai décrit dans le [premier article](https://alexcloutier.com/legourmet/posts/développement/premiers-pas/) portant sur le développement du projet. Alors que je voulais seulement être renseigné sur les premières étapes à suivre, _Perplexity_ m'a répondu avec 13 étapes à réaliser, allant de l'installation des dépendances jusqu'au test d'authentification. D'ailleurs, l'approche que je souhaitais préconiser, soit le _Test-Driven Development_, n'était pas celle que l'IA a suivi dès le départ. J'ai donc rapidement dû mettre mes intentions au clair pour ne pas perdre le fil de la conversation et ainsi sauter des étapes.

### Rendu visuel inaccessible

**25 novembre 2026**

C'est arrivé plusieurs fois durant le projet que l'IA a précisé qu'elle n'avait pas vérifié le rendu des changements qu'elle venait d'apporter. Elle me demandait alors de le tester sur mon téléphone à la place. Je considère plutôt cet aspect comme étant une limite, bien qu'il existe peut-être des outils permettant à Claude de visualiser le projet dans le navigateur. Selon moi, il est essentiel d'observer soi-même l'évolution du projet à chaque modification avant de passer à la suivante. Après lui avoir demandé de déplacer les 3 boutons de décisions (Scanner, Aliment et Recette) de la page `FoodSearchPage` en bas de l'écran, Claude m'a informé qu'il n'avait pas testé le rendu. Cependant, ce changement a entraîné des comportements indésirés lors du défilement de la page, que Claude aurait pu constaté lui-même afin de trouver une solution. Cette situation fait également l'objet d'une [transcription de session](transcript-regressions-interface.html).

### Les erreurs identifiés par Copilot

**Fin-novembre**

Il ne faut pas compter sur l'IA pour écrire du code sans aucune faille. C'est ce que Copilot m'a permis de démontrer. J'ai apprécié travailler avec Claude, mais les quelques occasions où j'ai demandé à Copilot de réviser les dernières modifications en attente, ce n'est jamais arrivé que celui-ci n'ait pas identifié des _issues_ au sein du PR. À titre d'exemple, elle a identifié un total de 5 problèmes au sein de la branche `/feature/recettes-edition` et 2 d'entre eux étaient catégorisés **Élevé**. Un point positif est qu'on peut utiliser l'IA pour corriger l'IA, mais c'est à ce moment que j'ai rencontré une autre limite importante : **les coûts d'utilisation**.

### Le budget

Finalement, le budget est une limite que j'attribuerais à l'usage de l'IA. Je crois sincèrement que la qualité de production du code généré par une intelligence artificielle dépend de nos moyens financiers. Après tout, les meilleurs modèles sont ceux qui nécessitent un abonnement plus dispendieux. J'ai aussi vécu une grande déception lorsque Copilot a annoncé que mon quota n'était plus suffisant pour réviser les prochaines PR. Ma stratégie a dû être changé, ce qui a probablement entraîné une baisse de qualité du code produit à compter de ce moment.

## À venir

Dans le prochain article, je ferai un bilan des problèmes que j'ai rencontré au courant de la session. Je présenterai également les 3 situations qui m'ont ouvert les yeux sur ce que j'aurais dû faire autrement.

## Transcriptions de session

Voici la liste condensée des transcriptions présentées ci-haut.

| Transcription                                                                                                                             | Date                             | Description                                                                                                                                      |
| ----------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| [Les agents en parallèle](transcript-agents-paralleles.html)                                                                              | 29-30 novembre 2026              | Je confie des tâches à deux agents en parallèle, chacun dans son worktree, puis je décide à partir de leurs rapports.                            |
| [La branche bloquée par un worktree](transcript-worktree.html)                                                                            | 29-30 novembre 2026              | Les worktrees des agents gardent leurs branches occupées, ce qui m'empêche de les tester dans mon dossier principal.                             |
| [Open Food Facts et le Raspberry Pi](transcript-raspberry-pi.html)                                                                        | 17 novembre 2026                 | Claude nuance mon idée d'héberger les données d'_OpenFoodFacts_ sur un _Raspberry Pi_ et lui propose plutôt un rôle de traitement.               |
| [Le choix de l'hébergeur](transcript-choix-hebergeur.html)                                                                                | 30 novembre au 1er décembre 2026 | La comparaison entre _Railway_, _OVHCloud_, _Patrii Cloud_ et _AWS Lightsail_, selon le coût, la fiabilité et la Loi 25.                         |
| [Le débogage Android et iOS](transcript-debogage-mobile.html)                                                                             | 25 novembre et 1er décembre 2026 | Le test du lecteur de code-barres sur Android et sur iPad, puis la barre de navigation Android restée claire en mode sombre.                     |
| [Le bug des résultats mélangés](https://alexcloutier.com/legourmet/posts/développement/remise-jalon-3/transcript-resultats-melanges.html) | 15-16 novembre 2026              | Les réponses de la recherche arrivent dans le désordre, ce qui mène à la migration vers _TanStack Query_.                                        |
| [Claude se corrige](transcript-correction-code-barres.html)                                                                               | 17-22 novembre 2026              | Claude revient de lui-même sur son affirmation au sujet des limites de l'API d'_OpenFoodFacts_ pour la recherche par code-barres.                |
| [La sécurité du serveur et des secrets](transcript-securite.html)                                                                         | 1er décembre 2026                | La publication des mesures de sécurité dans un dépôt public, les secrets à changer avant le déploiement et la création de mes identifiants SMTP. |
| [Les régressions dans l'interface](transcript-regressions-interface.html)                                                                 | 26 novembre 2026                 | Le déplacement des boutons en bas de l'écran fait bouger l'interface au défilement, jusqu'au retour à l'ancienne disposition.                    |

[Retour]({{< relref "/posts" >}})
