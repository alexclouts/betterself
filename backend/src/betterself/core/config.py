from pydantic_settings import BaseSettings

"""
Ce fichier sert à déclarer les paramètres du projet. 
Il contient :
    1. Les chemins de fichiers ou de dossiers (données, résultats, modèles).
    2. Les paramètres de simulation ou d’analyse : nombre d’itérations, taille de population, probabilités, seuils.
    3. Les identifiants, URLs, adresses IP ou noms d’hôtes utilisés par le programme.
    4. Les options d’exécution : mode débogage, niveau de journalisation, environnement de développement ou de production.
    5. Les variables sensibles, idéalement chargées depuis des variables d’environnement plutôt qu’écrites directement dans le fichier.
"""

class Settings(BaseSettings):
    # Valeur par défaut alignée sur docker-compose.yml (développement local seulement).
    # En production, DATABASE_URL doit être fournie par une variable d'environnement.
    database_url: str = "postgresql+psycopg://betterself:betterself@localhost:5432/betterself"
    secret_key: str = "change-me-in-development"
    algorithm: str = "HS256"
    # Jeton d'accès (JWT) : court, car il ne peut pas être révoqué avant son expiration.
    # Le jeton de rafraîchissement en obtient un nouveau sans redemander le mot de passe.
    access_token_expire_minutes: int = 15
    # Origines du frontend autorisées par CORS, séparées par des virgules.
    # En production : l'adresse du frontend (ex. https://betterself.ca).
    allowed_origins: str = "http://localhost:8080,http://127.0.0.1:8080"

    # Envoi des courriels. Les valeurs par défaut pointent vers Mailpit
    # (docker-compose.yml), qui intercepte les courriels en développement.
    # En production, ces valeurs viennent des variables d'environnement du fournisseur.
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_user: str | None = None
    smtp_password: str | None = None
    # Chiffrement de la connexion. Mailpit n'en demande pas, un vrai fournisseur oui :
    #   - STARTTLS, habituellement sur le port 587;
    #   - TLS dès la connexion (SMTP_SSL), habituellement sur le port 465.
    smtp_starttls: bool = False
    smtp_ssl: bool = False
    mail_from: str = "BetterSelf <no-reply@betterself.local>"
    # Adresse qui reçoit les réponses aux courriels envoyés. Facultative.
    mail_reply_to: str | None = None
    # Adresse du frontend, utilisée pour construire les liens envoyés par courriel.
    frontend_url: str = "http://localhost:8080"
    # Durée de validité d'un lien de vérification du courriel.
    email_verification_expire_hours: int = 24
    # Délai minimal entre deux envois du lien de vérification, contre les abus.
    email_verification_resend_seconds: int = 60
    # Délai minimal entre deux avis « vous avez déjà un compte » envoyés à la même adresse.
    account_notice_cooldown_seconds: int = 3600
    # Durée de validité d'un lien de réinitialisation du mot de passe. Courte, car
    # le lien donne accès au compte.
    password_reset_expire_minutes: int = 60
    # Délai minimal entre deux liens de réinitialisation envoyés au même compte.
    password_reset_resend_seconds: int = 60

    # Jeton de rafraîchissement (cookie HttpOnly). Chaque usage le remplace et repousse
    # son expiration : une personne active reste connectée, une session inutilisée
    # pendant ce nombre de jours se ferme.
    refresh_token_expire_days: int = 60
    # Délai pendant lequel un jeton qui vient d'être remplacé reste accepté (sans en
    # émettre un nouveau) : deux onglets peuvent rafraîchir en même temps. Après ce
    # délai, sa réutilisation est traitée comme un vol et ferme toute la session.
    refresh_token_reuse_grace_seconds: int = 20
    refresh_cookie_name: str = "betterself_refresh"
    # Secure : le cookie ne circule qu'en HTTPS (les navigateurs l'acceptent aussi
    # sur http://localhost). À laisser à true hors d'un cas de test particulier.
    refresh_cookie_secure: bool = True
    # « lax » suffit quand le frontend et l'API partagent le même domaine principal
    # (ex. betterself.ca et api.betterself.ca), et bloque l'envoi depuis d'autres sites.
    refresh_cookie_samesite: str = "lax"

    # Limite des tentatives de connexion par adresse courriel
    # (services/login_throttle_service.py) : ce nombre d'essais libres, puis une attente
    # obligatoire avant chaque essai additionnel, qui double à chaque fois jusqu'au
    # plafond. Le compteur repart à zéro après une connexion réussie ou après
    # login_attempts_reset_minutes sans tentative.
    login_max_attempts: int = 5
    login_retry_delay_seconds: int = 30
    login_retry_delay_max_seconds: int = 900
    login_attempts_reset_minutes: int = 60

    # Durées de conservation (politique de confidentialité, « Où et combien de temps »),
    # appliquées par scripts/purge_expired_data.py :
    #   - compte jamais confirmé : supprimé ce nombre de jours après sa création;
    #   - jeton expiré : supprimé ce nombre de jours après son expiration.
    # Ne pas les allonger sans modifier le texte de la politique.
    unverified_account_retention_days: int = 30
    expired_token_retention_days: int = 30

    model_config = {
        "env_file": ".env",
        "extra": "ignore",
    }


settings = Settings()