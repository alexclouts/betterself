# ADR: Choix de l'hébergeur AWS Lightsail à Montréal

## Contexte

Le MVP de BetterSelf est terminé et doit être mis en ligne sous `betterself.cloutierdev.com`. L'application comprend trois composantes à héberger : le frontend React compilé, l'API FastAPI et la base de données PostgreSQL, qui contient aussi le catalogue d'_Open Food Facts_. Le déploiement prévu est le même, peu importe l'hébergeur : `Docker Compose` avec trois services (PostgreSQL, l'API et _Caddy_ pour le HTTPS).

Trois contraintes ont guidé le choix :

- **La Loi 25.** L'application recueille des renseignements personnels (poids, taille, année de naissance, journal alimentaire). Si les données sont hébergées hors Québec, la loi exige une **évaluation des facteurs relatifs à la vie privée** (EFVP) et une mention claire dans la politique de confidentialité.
- **Le budget.** La V1 vise moins de 100 utilisateurs. Les coûts mensuels doivent rester faibles, idéalement sous 15 $ CA.
- **La simplicité.** Je suis seul à maintenir l'application. L'hébergeur doit être fiable et facile à administrer.

Le blogue prévoyait initialement _Railway_ pour le backend et _GitHub Pages_ pour le frontend. Ce choix a été revu avant la mise en ligne.

## Options considérées

- Railway (le choix initialement prévu)
- AWS Lightsail à Montréal (`ca-central-1`)
- OVH VPS (Beauharnois, Gravelines, Vint Hill ou Singapour)
- Patrii Cloud, un hébergeur québécois avec des serveurs à Montréal

## Décision

L'application est hébergée sur un **VPS AWS Lightsail à Montréal** (`ca-central-1`), avec la formule `micro_3_0` : 1 Go de mémoire vive, 2 vCPU, 40 Go de disque SSD et 2 To de transfert, pour **7 $ US par mois**, adresse IPv4 comprise.

- Le serveur est décrit dans un gabarit **CloudFormation** (`infra/lightsail.yaml`), ce qui permet de le recréer à l'identique.
- Un **instantané automatique** du disque est pris chaque jour.
- Un **budget AWS de 20 $ US par mois** envoie des alertes à 50 %, 80 % et 100 %.
- Les courriels transactionnels passent par **Amazon SES** dans la même région, ce qui garde aussi ces données au Canada.

Le coût total estimé, en incluant le nom de domaine et les taxes, est d'environ **9,60 $ US (13 à 14 $ CA) par mois**.

## Avantages

- **Les données restent au Québec.** Aucune EFVP n'est exigée pour un transfert hors Québec, et la politique de confidentialité est simple à compléter.
- **Simplicité et fiabilité.** AWS est un fournisseur mature, sans rupture de stock, avec une très bonne disponibilité. Pendant la comparaison, OVH avait plusieurs incidents signalés en Amérique du Nord et des ruptures de stock sur ses VPS.
- **Tous les services au même endroit.** Le serveur, l'envoi de courriels (SES), la surveillance (CloudWatch) et la facturation sont dans la même région et le même compte.
- **Infrastructure reproductible.** Grâce au gabarit CloudFormation, le serveur peut être recréé ou agrandi sans tout reconfigurer à la main.
- **Administration assistée.** La CLI AWS et l'Agent Toolkit permettent de piloter l'infrastructure directement depuis l'environnement de développement.
- **Coûts prévisibles.** Le transfert est inclus jusqu'à 2 To. Seuls SES et les instantanés varient, de quelques sous.
- **Possibilité de croissance.** Si 1 Go devient insuffisant, la formule `small_3_0` (2 Go, 12 $ US) peut être déployée à partir d'un instantané en quelques minutes.

## Inconvénients

- **Le prix.** À capacité égale, OVH coûtait environ trois fois moins cher. Lightsail `micro_3_0` reste plus cher que les VPS d'entrée de gamme des petits hébergeurs canadiens.
- **Une entreprise américaine.** Le _CLOUD Act_ permet en théorie aux autorités américaines de demander l'accès aux données, même si elles sont hébergées à Montréal. Ce point doit être mentionné dans la politique de confidentialité.
- **Facturation en dollars américains**, donc sensible au taux de change.
- **Mémoire limitée.** 1 Go suffit pour PostgreSQL, l'API et Caddy à ce volume d'utilisateurs, mais demande un fichier d'échange (_swap_) et laisse peu de marge.
- **Complexité du compte AWS.** La configuration de l'organisation, de la région et des droits (le compte _root_ doit être remplacé par un utilisateur dédié) demande un apprentissage.

## Alternatives rejetées

- **Railway.** Le plan gratuit n'existe plus vraiment, et aucune région canadienne n'est offerte. Une EFVP aurait été nécessaire pour un hébergement aux États-Unis.
- **OVH VPS.**
  - _Beauharnois_ aurait été la meilleure option (prix d'OVH, données au Québec, entreprise canadienne), mais elle n'était pas disponible au moment de commander.
  - _Gravelines (France)_ : défendable grâce au RGPD, mais une EFVP aurait été obligatoire, et les utilisateurs québécois auraient pu s'étonner que leurs données soient en Europe.
  - _Vint Hill (Virginie)_ : OVH US est une entreprise américaine soumise au CLOUD Act, dans un pays sans loi fédérale sur la vie privée, et ce centre avait des incidents récents.
  - _Singapour_ : trop loin des utilisateurs (environ 230 ms de latence) et un cadre légal moins familier.
- **Patrii Cloud.** Une option intéressante pour la Loi 25 (entreprise québécoise, données à Montréal, entente de traitement des données) et le prix (environ 11,50 $ CA par mois tout compris). Elle a été écartée parce que l'entreprise est jeune (active depuis 2025, certifications en cours), que le disque inclus est éphémère et demande un volume persistant séparé, et que l'écart de prix avec Lightsail était faible.

## Conclusion

_AWS Lightsail à Montréal_ offre le meilleur compromis entre la conformité à la Loi 25, la fiabilité et la simplicité d'administration. Son coût est un peu plus élevé que celui des alternatives, mais l'écart de quelques dollars par mois est faible comparé au temps qu'aurait demandé la rédaction d'une EFVP ou la gestion d'un fournisseur moins mature. Si l'application grossit, la formule peut être augmentée sans changer d'hébergeur.
