from datetime import datetime, timedelta, timezone

from betterself.core.config import settings
from betterself.core.email import Email
from betterself.core.email_template import Button, compose_email
from betterself.core.exceptions import InvalidPasswordResetToken
from betterself.core.security import (
    generate_email_token,
    hash_email_token,
    hash_password,
    password_changed_now,
)
from betterself.models.password_reset_models import PasswordResetToken
from betterself.models.user_models import User
from betterself.repos.password_reset_repo import PasswordResetRepository
from betterself.repos.user_repo import UserRepository

"""
Mot de passe oublié.

Même fonctionnement que EmailVerificationService : le service crée et valide les
jetons, et retourne le courriel à envoyer. Le routeur enregistre les changements,
puis envoie le courriel en arrière-plan.

La demande de lien ne révèle jamais si une adresse a un compte : la réponse de
l'API est toujours la même, et rien n'est envoyé à une adresse inconnue.
"""


class PasswordResetService:
    def __init__(
        self,
        token_repository: PasswordResetRepository,
        user_repository: UserRepository,
    ):
        self.token_repository = token_repository
        self.user_repository = user_repository


    # Crée un lien de réinitialisation si c'est pertinent. Retourne None sinon :
    # adresse inconnue, compte désactivé, ou lien envoyé il y a trop peu de temps.
    def request_reset(self, email: str) -> Email | None:
        # Le verrou empêche deux demandes simultanées de passer toutes les deux le délai minimal.
        user = self.user_repository.get_by_email_for_update(email)
        if user is None or not user.is_active:
            return None

        now = datetime.now(timezone.utc)
        latest = self.token_repository.get_latest_for_user(user.id)
        min_delay = timedelta(seconds=settings.password_reset_resend_seconds)
        if latest is not None and now - latest.created_at < min_delay:
            return None

        token, token_hash = generate_email_token()
        # Seul le dernier lien envoyé fonctionne.
        self.token_repository.invalidate_for_user(user.id, now)
        self.token_repository.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=token_hash,
                created_at=now,
                expires_at=now + timedelta(minutes=settings.password_reset_expire_minutes),
            )
        )
        return build_password_reset_email(user.email, token)


    # Valide le jeton reçu et remplace le mot de passe du compte.
    # Recevoir le lien prouve que la personne contrôle l'adresse : un compte encore
    # non vérifié devient donc vérifié. Le mot de passe choisi par quiconque aurait
    # inscrit cette adresse avant son propriétaire cesse aussi de fonctionner.
    # Toutes les sessions ouvertes sont fermées : seul le jeton d'accès retourné
    # par le routeur, émis après le changement, reste valide.
    # Lève InvalidPasswordResetToken si le jeton est inconnu, expiré ou déjà utilisé.
    def reset_password(self, token: str, new_password: str) -> User:
        now = datetime.now(timezone.utc)
        record = self.token_repository.get_by_hash_for_update(hash_email_token(token))

        if record is None or record.used_at is not None or record.expires_at <= now:
            raise InvalidPasswordResetToken()

        user = self.user_repository.get_by_id(record.user_id)
        if user is None or not user.is_active:
            raise InvalidPasswordResetToken()

        user.pwd_hash = hash_password(new_password)
        # Les sessions ouvertes avec l'ancien mot de passe sont fermées.
        user.password_changed_at = password_changed_now()
        if user.email_verified_at is None:
            user.email_verified_at = now
        # Annule ce jeton et tout autre lien encore valide.
        self.token_repository.invalidate_for_user(user.id, now)
        return user


def build_password_reset_email(to: str, token: str) -> Email:
    link = f"{settings.frontend_url}/reset-password?token={token}"
    minutes = settings.password_reset_expire_minutes
    return compose_email(
        to,
        "Réinitialisez votre mot de passe",
        heading="Nouveau mot de passe",
        paragraphs=[
            "Nous avons reçu une demande de réinitialisation du mot de passe de votre "
            "compte BetterSelf. Choisissez un nouveau mot de passe avec ce lien :",
        ],
        button=Button("Choisir un nouveau mot de passe", link),
        closing=[
            f"Ce lien est valide pendant {minutes} minutes et ne peut servir qu'une fois.",
            "Si vous n'avez pas fait cette demande, ignorez ce courriel : "
            "votre mot de passe ne changera pas.",
        ],
    )
