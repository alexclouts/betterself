import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from betterself.core.config import settings
from betterself.core.exceptions import InvalidRefreshToken
from betterself.core.security import generate_email_token, hash_email_token
from betterself.models.refresh_token_models import RefreshToken
from betterself.models.user_models import User
from betterself.repos.refresh_token_repo import RefreshTokenRepository
from betterself.repos.user_repo import UserRepository

"""
Sessions de longue durée par jeton de rafraîchissement.

Le jeton d'accès (JWT) est court et ne peut pas être révoqué. Le jeton de
rafraîchissement, lui, est conservé en base (son hash seulement) : il peut être
révoqué, et il en obtient un nouveau jeton d'accès sans redemander le mot de passe.

À chaque rafraîchissement, le jeton est remplacé par un nouveau de la même famille,
qui expire refresh_token_expire_days plus tard. Une personne active reste donc
connectée; une session inutilisée pendant ce délai se ferme.

Un jeton déjà remplacé qui revient signifie qu'il a été copié : la famille entière
est révoquée, pour le voleur comme pour la personne. Exception : pendant un court
délai de grâce, il donne encore un jeton d'accès (sans nouveau jeton de
rafraîchissement), car deux onglets peuvent rafraîchir au même moment. Le navigateur
a déjà reçu le nouveau cookie par la première réponse.
"""


@dataclass
class RefreshResult:
    user: User
    # Nouveau jeton à placer dans le cookie, ou None pendant le délai de grâce.
    refresh_token: str | None


class RefreshTokenService:
    def __init__(
        self,
        token_repository: RefreshTokenRepository,
        user_repository: UserRepository,
    ):
        self.token_repository = token_repository
        self.user_repository = user_repository


    # Ouvre une nouvelle session (nouvelle famille) et retourne le jeton en clair.
    def issue(self, user: User) -> str:
        return self._add(user.id, uuid.uuid4(), datetime.now(timezone.utc))


    # Remplace le jeton reçu par un nouveau, et retourne l'utilisateur.
    # Lève InvalidRefreshToken si la session ne peut pas continuer. Une révocation
    # faite ici (vol détecté) doit être enregistrée par l'appelant avant de répondre.
    def rotate(self, token: str | None) -> RefreshResult:
        if not token:
            raise InvalidRefreshToken()

        now = datetime.now(timezone.utc)
        record = self.token_repository.get_by_hash_for_update(hash_email_token(token))
        if record is None or record.revoked_at is not None or record.expires_at <= now:
            raise InvalidRefreshToken()

        user = self.user_repository.get_by_id(record.user_id)
        if (
            user is None
            or not user.is_active
            or user.email_verified_at is None
            # Défense en plus de la révocation faite au changement de mot de passe.
            or (user.password_changed_at is not None and record.created_at < user.password_changed_at)
        ):
            self.token_repository.revoke_family(record.family_id, now)
            raise InvalidRefreshToken()

        if record.used_at is not None:
            grace = timedelta(seconds=settings.refresh_token_reuse_grace_seconds)
            if now - record.used_at <= grace:
                return RefreshResult(user=user, refresh_token=None)
            # Jeton remplacé depuis longtemps et présenté de nouveau : il a été copié.
            self.token_repository.revoke_family(record.family_id, now)
            raise InvalidRefreshToken()

        record.used_at = now
        new_token = self._add(user.id, record.family_id, now)
        return RefreshResult(user=user, refresh_token=new_token)


    # Ferme la session du jeton reçu (déconnexion). Sans effet si le jeton est inconnu.
    def revoke(self, token: str | None) -> None:
        if not token:
            return
        record = self.token_repository.get_by_hash_for_update(hash_email_token(token))
        if record is not None:
            self.token_repository.revoke_family(record.family_id, datetime.now(timezone.utc))


    # Ferme toutes les sessions d'un utilisateur.
    def revoke_all(self, user_id: uuid.UUID) -> None:
        self.token_repository.revoke_for_user(user_id, datetime.now(timezone.utc))


    def _add(self, user_id: uuid.UUID, family_id: uuid.UUID, now: datetime) -> str:
        token, token_hash = generate_email_token()
        self.token_repository.add(
            RefreshToken(
                user_id=user_id,
                family_id=family_id,
                token_hash=token_hash,
                created_at=now,
                expires_at=now + timedelta(days=settings.refresh_token_expire_days),
            )
        )
        return token
