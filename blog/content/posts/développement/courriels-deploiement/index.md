---
title: "Envoi de courriels et déploiement"
header: ""
date: 2026-12-08T13:52:00.000Z
description: "La confirmation du courriel et le mot de passe oublié avec Mailpit et Amazon SES, le choix d'un hébergement conforme à la Loi 25 et la mise en production de la V1 sur AWS."
tags:
  - Architecture
  - Hébergement
  - Mailpit
  - Amazon SES
  - SHA-256
  - AWS

categories:
  - Développement
---

{{< img
src="preview.png"
alt="Preview"
caption=""
width="500">}}

# Envoi de courriels et déploiement

Cet article décrit les dernières étapes qui précèdent le déploiement de la première version de BetterSelf. J'aborderai la mise en place du mécanisme permettant de confirmer le courriel de l'utilisation lors de la création de son compte et les décisions que j'ai dû prendre en lien avec cette étape. Le deuxième sujet important porte sur le choix de la solution d'hébergement de l'application. Il est important de mentionner que la décision finale n'a pas été celle qui était prévue initialement durant l'étape de l'élaboration des choix techniques. Ce changement sera d'ailleurs expliqué en détails. Je conclus finalement en élaborant davantage sur ma vision future de l'application.

{{< youtube-card id="I0WJ_cGlqkE" title="Envoi de courriels et politique de confidentialité" >}}

## Confirmation du courriel

Une bonne pratique à mettre en place est de confirmer l'adresse courriel d'un utilisateur. Sans cela, n'importe qui pourrait se créer un nouveau compte associé au courriel d'un inconnu. Cette confirmation est aussi importante pour des raisons de sécurité.

### Suggestion de Claude

En discutant avec Claude, il m'a d'abord suggéré de créer une nouvelle table SQL afin de gérer et stocker l'envoi des _tokens_, avec les colonnes :

- `id`: UUID
- `user_id`: FK vers _users_
- `token_hash`: hash SHA-256 du jeton
- `expires_at`: date d'expiration (24 h après la création)
- `used_at`: assurer l'usage unique

Le jeton se génère avec `secrets.token_urlsafe(32)`. On envoie la version en clair par courriel et on ne stocke que son hash, comme pour un mot de passe. Pas besoin d'Argon2 ici : `SHA-256` suffit parce que le jeton est déjà aléatoire et long.

### Analyse

Cette méthode me semble simple, efficace et parfaitement adaptée à mes besoins. J'aurais aussi eu la possibilité d'utiliser un _JWT_ comme jeton d'accès. D'ailleurs, cette situation a d'ailleurs fait l'objet d'un ADR pour expliquer mes choix pour cette technologie.

## L'envoi des courriels

Voici le plan que Claude m'a proposé pour mettre en place cette fonction :

1. Une **abstraction** `EmailSender` dans `core/email.py`, avec une méthode `send(to, subject, body)`.

2. Implémenter **SMTP** avec `smtplib` ou `fastapi-mail`. Les paramètres vont dans **Settings** : `smtp_host`, `smtp_port`, `smtp_user`, `smtp_password`, `mail_from`, `frontend_url` (pour construire le lien).

3. Utiliser **Mailpit** dans `docker-compose.yml` en développement et en production, un fournisseur comme _Postmark, Resend, Brevo ou Amazon SES_.

### Analyse

Un des points qu'il me restait à décider était : **À quoi aura accès un utilisateur qui n'a pas confirmé son adresse courriel?** Avant de prendre ma décision, j'ai voulu connaître les conséquences de chaque option.

#### Réponse de Claude

Claude m'a expliqué que, ce que la vérification protège dans mon cas, c'est :

- **La récupération du compte**. Si quelqu'un fait une faute de frappe dans son courriel et entre des semaines de données, il ne pourra jamais réinitialiser son mot de passe. Bloquer tout de suite détecte l'erreur avant qu'il ait investi quoi que ce soit.
- **Les comptes au nom d'une autre personne**. Sans vérification, quelqu'un peut occuper l'adresse d'un autre.

## Mon choix: Une période de grâce

J'ai donc opté pour l'option qui offrait à l'utilisateur une **période de grâce** avant que son accès à l'application soit limité. Cela évite qu'il y ait de la friction à l'inscription, tout en réglant également certains enjeux liés à la confidentialité et à la gestion des données.

### Background Tasks

Une découverte que j'ai fait en révisant le code du _commit_ **Préparer la validation du courriel: envoi SMTP et jetons** est l'utilité de la classe `Background Tasks` au sein du processus de création d'un compte. Celle-ci laisse un _endpoint_ s'exécuter après que la fonction ait envoyer sa réponse. Cette tâche permet d'envoyer un courriel de confirmation à l'utilisateur depuis le routeur d'authentification (`routers/auth_router.py/`, fonction `register_user`). Elle est idéale pour les tâches légères comme c'est le cas ici : elle envoie un courriel automatisé à l'utilisateur lorsque celui-ci appuie sur le bouton qui confirme la création du compte avec les informations fournies.

## Tester l'envoi de courriel

Afin de mettre en place un mécanisme d'envoi de courriel automatisé, j'ai décidé de configurer une boîte courriel associée à mon nom de domaine. Le serveur mail _Zoho Cloud_ a été choisie puisque c'était l'option clé en main la plus abordable et qui répondait bien à mes besoins.

J'ai donc configuré mon environnement et j'ai testé cette fonctionnalité en production avec mon adresse courriel personnel. J'ai confirmé que le processus d'envoi de courriel était bien fonctionnel en exécutant le script `send_test_email.py` qui se trouve dans l'onglet `scripts` du backend. J'ai ensuite poursuivi la suite des tests en développement avec _Mailpit_.

Après avoir configuré l'environnement _Docker_ proprement, Mailpit me permet d'accéder simplement à l'endpoint `http://localhost:8025` pour simuler une boîte courriel que je peux utiliser afin de réaliser mes tests associés à la création du compte et au mot de passe oublié.

# Mot de passe oublié

Avec le mécanisme d'envoi de courriels en place, il ne reste plus qu'à répéter le même principe lorsqu'un utilisateur oublie son mot de passe. Pour cette fonctionnalité, Claude me propose de restreindre la durée de validité du _token_ puisqu'il donne directement accès au compte. Après avoir pris connaissance des changements qu'il allait apporté au projet, les modifications ont été apportées au _backend_.

## Déconnecter les sessions actives

Je n'avais pas réfléchi à cette option dans le processus de changement du mot de passe. Claude m'explique que l'ajout du champ `password_changed_at`, qui est vérifié lorsque l'application récupère l'utilisateur, pourrait avoir l'avantage de déconnecter les sessions ouvertes associé à cet utilisateur. C'est un aspect intéressant que j'ai décidé d'ajouter au fonctionnement de l'application. En cas d'accès non autorisé au compte, la réinitilisation du mot de passe est une mesure efficace pour y mettre fin.

# Le choix d'hébergement

Les prochaines étapes portaient sur l'ajout d'une politique de confidentialité, d'un bouton permettant la suppression du compte et la récupération des données associées au compte de l'utilisateur. J'étais ensuite prêt à entâmer les démarches pour que la V1 de mon application soit hébergée sur mon site.

### Railway

Ma décision initiale était d'utiliser _Railway_ pour héberger le **backend** de mon site, tandis que _Github Pages_ allait contenir mon **frontend**. Ce choix est expliqué dans une [publication](https://alexcloutier.com/legourmet/posts/choix_techniques/choix-sql-hebergement/) que j'ai écrit précédemment en date du 25 septembre dernier. Cependant, pour être conforme avec la [Loi 25 au Québec](https://loi25quebec.ca/guide-loi-25/), la gestion des données est importante et doit être expliquée clairement. Selon Claude, il faut faire une **évaluation des facteurs relatifs à la vie privée (EFVP)** si les données ne sont pas hébergées au Canada, ce qui est le cas de _Railway_ et ce, peu importe sa configuration. J'ai donc décidé de trouver une autre solution.

### OVHCloud

**OVHCloud** s'est présentée comme une alternative intéressante et économique permettant d'héberger un VPS avec **4 Gbits de RAM et 2 vCPU**. La branche canadienne de l'entreprise permet de choisir un centre de données situé à _Beauharnois_, ce qui aurait également eu pour effet de diminuer le temps de latence étant situé à proximité de ses utilisateurs. Par contre, quand j'ai commencer à préparer l'environnement, ce choix n'était pas disponible. On me proposait plutôt une option à _Singapoure_, ce qui est loin de l'idéal que j'espérais. L'IA ignorait aussi si la situation était dû à un problème temporaire ou plutôt à un manque de ressources. De plus, j'ai rapidement rencontré certaines difficultés, telles que l'incapacité de mettre à jour les informations de mon profile nouvellement créé. Pour toutes ces raisons, j'ai préféré continuer mes recherches.

### Patrii Cloud vs. AWS

J'ai beaucoup hésité entre Amazon AWS, qui offre un centre de données à Montréal, et une entreprise instaurée en 2025 que Claude m'a fait découvrir. **Patrii Cloud**, qui prône la souveraineté numérique et le caractère _open source_ de ses produits, est particulièrement adapté pour le Québec. Elle permet de sélectionner les besoins à l'unité en terme de stockage et de services offerts par l'environnement pour déterminer le prix hebdomadaire à payer. Par exemple, l'ajout unitaire d'un _Gbit_ de stockage pour 0,10$/mois.

En comparant ces deux options, j'ai choisi AWS pour :

1. Sa réputation mieux établie
2. Sa facilité d'implémentation grâce à la possibilité d'intégrer un agent IA à AWS pour aider à configurer l'environnement.
3. Le coût d'implémentation. Pour des ressources comparables, AWS était légèrement moins cher que _Patrii Cloud_, avec la possibilité de configurer une alerte si le budget dépasse au-delà d'un certain seuil.

## Des besoins adaptés

J'ai fait part à Claude de mes prédictions en terme de traffic attendu et du nombre d'utilisateurs. Il m'a ensuite aidé à cibler les besoins estimés de l'environnement et il m'a énuméré ses recommandations.

### Réponse de Claude

Bon choix pour la simplicité. J'ai vérifié ton compte AWS à Montréal (ca-central-1) : la connexion fonctionne, et il n'y a encore aucun serveur, aucune adresse IP fixe ni aucune clé SSH. On part de zéro.

1. **Pourquoi 1 Go suffit** : pour moins de 100 utilisateurs, PostgreSQL, l'API et Caddy tiennent dans 1 Go si j'ajoute 2 Go d'espace d'échange (swap). Le disque de 40 Go est persistant : pas besoin de volume séparé comme chez Patrii. Si ça devient serré, tu pourras passer au forfait 2 Go (12 $ US) à partir d'un instantané.

2. **Comment je le créerais** : les règles de ton CLAUDE.md demandent de décrire l'infrastructure dans un fichier plutôt que de taper les commandes à la main. J'écrirais donc un gabarit CloudFormation, infra/lightsail.yaml, sur une nouvelle branche créée à partir de main à jour. Je le validerais, puis je le déploierais. Tu pourras recréer exactement le même serveur au besoin.

3. **Un point de sécurité** : ta session AWS actuelle utilise le compte `root`. Ça passe pour démarrer, mais on devrait ensuite créer un utilisateur dédié (IAM Identity Center) et réserver le `root` aux urgences. Je peux te guider là-dessus après.

### Analyse

J'ai donné le feu vert à Claude afin de créer le serveur sur AWS avec les paramètres suggérés. Une fois configuré, j'ai vérifié que je pouvais accéder au serveur depuis mon Terminal. J'ai également validé que j'avais les accès `root`.

Claude s'est ensuite occupé de le sécuriser et de préparer le déploiement. Pour ma part, je me suis rendu sur Cloudflare afin de créer un enregistrement `A` sur mon nom de domaine ainsi que les enregistrements `CNAME` associés à AWS. Afin d'acheminer les courriels automatisés aux utilisateurs, j'ai décidé d'ajouter le **Email Service Provider (SES)** d'Amazon plutôt que d'utiliser celui qui est natif à Zoho. Cette option était plus facile à intégrer et je préférais avoir une gestion centralisée des ressources associées à mon projet dans AWS.

## La sécurité selon l'IA

En ce qui concerne la sécurité du serveur, je crois que le recours à l'IA sera de plus en plus répandu afin de trouver des vecteurs d'attaque sur le Web. Pour cette raison, j'ai naturellement confiance que l'IA saura mettre en place les protections nécessaires pour contrer ces attaques.

L'ensemble des mesures mises en place se trouvent dans le dépôt du projet.

### Le sous-domaine bounce

C'est une découverte que j'ai fait, puisque je ne pensais pas qu'il était nécessaire avant sa mise en place. Pendant la configuration de mes enregistrements DNS, Claude m'a conseillé d'ajouter une adresse `bounce.betterself` en tant qu'adresse de retour pour recevoir les courriels d'avis de non-livraison. Il semble que la gestion de ce cas d'usage est nécessaire afin de sortir du _sandbox_ imposé par **Amazon SES**. J'ai sauvé beaucoup de temps grâce à Claude, puisque je n'ai pas eu à passer plusieurs heures à fouiller parmi la documentation d'AWS pour apprendre tout cela par moi-même. En contrepartie, le désavantage de cette pratique est que j'apprends seulement ce qui m'est utile pour mes besoins actuels, tandis qu'une recherche plus traditionnelle m'aurait peut-être permis d'en apprendre davantage sur les diverses possibilités offertes.

Au bout de quelques minutes, j'avais une application fonctionnelle sur [mon site](https://betterself.cloutierdev.com). En lui accédant, nous sommes aussitôt redirigé vers la page de connexion.

Il me restait seulement quelques démarches à faire pour me conformer à la promesse du `README` :

1. Faire une demande à AWS pour sortir du _sandbox_ afin de pouvoir envoyer des courriels aux nouveaux utilisateurs lorsqu'ils se créent un compte ou si besoin de réinitialiser le mot de passe.
2. Personnaliser les courriels en ajoutant des boutons et le logo de l'application pour lui donner une allure plus professionnelle.
3. Configurer **PWA** afin de permettre d'installer l'application sur les téléphones mobiles.
4. Changer le nom et le logo affiché dans l'onglet du navigateur quand l'utilisateur visite la page.

## V1 en production

Quelques itérations ont été nécessaires pour configurer ces derniers ajustements. En moins de 24 heures, j'ai reçu la confirmation d'AWS que ma demande d'accès au service de production **SES** était acceptée. J'ai à présent un quota suffisant pour répondre aux besoins de l'infrastructure. L'envoi de courriel automatisé fonctionne désormais sur les fournisseurs populaires que j'ai testé, soit **Gmail et Outlook**.

En utilisant le navigateur _Chrome_, le site offre désormais l'option d'installer l'application avec _PWA_. Sous Android, la barre de navigation est constamment en mode sombre, tandis que la couleur de la barre d'état est adaptée au mode du système.

### Conclusion

Cet article du blogue marque la fin du projet tel qu'il sera remis dans le cadre du cours de _Génie Logiciel_. L'application est 100% opérationnelle et accessible sur le [site du projet](https://betterself.cloutierdev.com). Au travers de ce travail, j'ai vu l'opportunité de créer une application que j'allais utiliser au quotidien et allait répondre à un réel besoin.

Plusieurs alternatives de suivi nutritionnel existent déjà sur le marché actuellement. Par contre, les fonctionnalités gratuites sont souvent limitées et les publicités nuisent à l'expérience de l'utilisateur. Les coûts associés à l'entretien et au déploiement de ma propre solution (ce qui comprend aussi l'achat du nom de domaine, le serveur _mail_ et l'abonnement à l'IA générative) sont actuellement **moins élevés** que celui d'un abonnement mensuel sur la plateforme que j'utilisais auparavant, ce que je considère une réussite. En plus, j'ai dorénavant la possibilité d'ajouter mes propres fonctionnalités avec une interface à mon image.

#### À présent

La prochaine étape est de développer la _V2_ de l'application. Bien que la promesse du `README` ait été répondue, plusieurs lacunes du UX sont toujours présentes et devront être corrigées prochainement. Celles-ci sont déjà documentées sous forme de nouveaux **Issues** dans le dépôt du projet. À plus grande échelle, j'aimerais possiblement héberger un écosystème plus complet sur mon serveur. Il regrouperait également une application axée sur l'adoption de saines habitudes de vie selon la philosophie du livre _Atomic Habits_ par James Clear, et une autre sur le suivi des entraînements musculaires. J'ai aussi envisagé les avantages offerts par le partage d'informations entre ces applications afin d'améliorer l'expérience de l'utilisateur et de mieux s'adapter à son train de vie. Par exemple, une séance d'entraînement pourrait entraîner une hausse du nombre de calories que la personne doit consommer durant la journée pour atteindre son objectif.

Bref, la multitude de directions possibles est précisément ce qui alimente mon intérêt pour le développement des applications informatiques.

[Retour]({{< relref "/posts" >}})
