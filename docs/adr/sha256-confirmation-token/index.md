# ADR: Jeton de confirmation du courriel

## Contexte

La création d'un compte par l'utilisateur nécessite un mécanisme pour vérifier que l'adresse courriel utilisé par celui-ci lui appartient et qu'il existe réellement. Cette fonctionnalité permet d'éviter que n'importe qui puisse utiliser l'adresse courriel de quelqu'un d'autre pour s'authentifier. Cet ADR décrit le choix de la méthode pour générer, transmettre, stocker et valider le jeton envoyé à l'utilisateur durant cette étape.

**Le jeton doit**:

1. Être impossible à deviner.
2. Être à usage unique.
3. Avoir une durée de vie limitée.
4. Être protégé des fuites de données.
5. Pouvoir être invalidé si un nouveau lien est généré.

Cet ADR est distinct du choix de technologie pour **l'authentification JWT Token** et doit faire l'objet d'une nouvelle évaluation pour ce besoin précis.

## Options considérées

- **JWT signé**, sans état (même mécanisme que pour l'authentification).
- **Jeton aléatoire** stocké sous forme de hash `SHA-256`.
- **Jeton aléatoire** haché avec `bcrypt` ou `Argon2`.
- **Code numérique court OTP** à 6 chiffres, saisi par l'utilisateur.

## Décision

Le jeton généré sous forme de hash `SHA-256` est l'option retenue pour ce mécanisme. Pour ce faire, on utilise la fonction `secrets.token_urlsafe(32)` qui se construit à partir de 256 bits aléatoires. Le jeton est ensuite envoyé en clair dans le lien, mais il est conservé sous forme de _hash_ au sein de la table SQL.

## Avantages

- **Prévient les fuites de données**. Le hash conservé dans l'application ne permet pas de reconstruire le lien envoyé à l'utilisateur.

- **Encryption SHA-256 robuste**. Ce choix de méthode d'encryption rend les attaques de _bruteforcing_ irréalistes, idéal pour ce genre d'utilisation.

- **Validation facile**. Une simple fonction `get_by_hash` suffit à valider le jeton associé à l'utilisateur, puisque le hash `SHA-256` est déterministe, ce qui ne serait pas possible si on ajoute un sel à l'algorithme (comme `bcrypt` par exemple).

- **Gestion simple de l'expiration et de l'historique**. La sauvegarde de la date de création et d'expiration du jeton permet de limiter le nombre de renvois du jeton à l'utilisateur. De plus, on peut facilement voir si le jeton est expiré au moment de sa validation.

## Inconvénients

- **Gestion des états du jeton**. L'infrastructure est plus lourde à gérer. Elle nécessite une nouvelle table au sein de la base de données et une requête à chaque validation.

- **Nettoyage périodique**. Les jetons expirés ou utilisés sont conservés dans la base de données, alors qu'ils n'ont aucune utilité après avoir accompli leur rôle. Un mécanisme de _purge_ devrait permettre de nettoyer la table périodiquement.

- **Jeton en clair dans l'URL**. Ce risque est mitigé par une protection supplémentaire qui a été ajoutée : lorsque l'utilisateur clique sur le lien, il doit saisir son mot de passe à nouveau pour rendre la confirmation effective.

## Alternatves rejetées

- **Jeton JWT**. Pour faire le suivi de l'état du jeton, nous devrions ici aussi ajouter une table SQL supplémentaire, ce qui lui enlève son avantage en terme de simplicité. Sinon, il serait impossible de garantir l'usage unique du jeton ou d'invalider un lien transmis à l'utilisateur. En résumé, aucun avantage important si on le compare à la solution choisie.

- **Encryption du jeton avec bcrypt ou Argon2**. L'ajout du sel empêche la recherche par _hash_ au sein de la base de données. Cette méthode ajoute une couche de complexité qui n'est pas nécessaire pour ce besoin.

- **OTP à 6 chiffres**. Cette méthode entraîne des enjeux de sécurité qui nécessite la mise en place de mesures supplémentaires, tel qu'un contrôle strict du nombre de tentatives autorisées pour éviter qu'il soit deviner. Elle pourrait être une alternative intéressante, mais il est tout de même _plus simple_ de simplement cliquer sur un lien.

## Conclusion

Un jeton aléatoire long, stocké seulement sous forme de hash `SHA-256`, combine la **sécurité** (fuite de la base sans conséquence, usage unique, expiration) et la **simplicité** (bibliothèque standard, recherche indexée). Le JWT reste réservé à la session, où le fait d'être sans état est son avantage principal. Ici, il serait une limite, ce qui explique aussi pourquoi ce choix fait l'objet d'une décision à part de l'authentification.
