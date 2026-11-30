from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from betterself.core.config import settings
from betterself.repos.login_attempt_repo import LoginAttemptRepository
from betterself.repos.email_verification_repo import EmailVerificationRepository
from betterself.repos.password_reset_repo import PasswordResetRepository
from betterself.repos.refresh_token_repo import RefreshTokenRepository
from betterself.repos.user_repo import UserRepository

"""
Durées de conservation promises par la politique de confidentialité
(« Où et combien de temps ») :
  - un compte jamais confirmé est supprimé 30 jours après sa création;
  - un jeton expiré (confirmation du courriel, réinitialisation du mot de passe,
    session) est supprimé au plus tard 30 jours après son expiration;
  - un compteur de tentatives de connexion est supprimé après un jour sans tentative.

Les comptes confirmés, même inactifs, ne sont jamais supprimés ici.

La purge doit être lancée régulièrement (une fois par jour, par exemple) avec le
script scripts/purge_expired_data.py : la promesse « au plus tard 30 jours » n'est
tenue que si ce script est planifié.
"""


@dataclass
class PurgeResult:
    unverified_accounts: int
    email_verification_tokens: int
    password_reset_tokens: int
    refresh_tokens: int
    login_attempts: int


class RetentionService:
    def __init__(
        self,
        user_repository: UserRepository,
        email_verification_repository: EmailVerificationRepository,
        password_reset_repository: PasswordResetRepository,
        refresh_token_repository: RefreshTokenRepository,
        login_attempt_repository: LoginAttemptRepository,
    ):
        self.user_repository = user_repository
        self.email_verification_repository = email_verification_repository
        self.password_reset_repository = password_reset_repository
        self.refresh_token_repository = refresh_token_repository
        self.login_attempt_repository = login_attempt_repository


    # Supprime ce qui a dépassé sa durée de conservation. `now` sert aux tests.
    def purge(self, now: datetime | None = None) -> PurgeResult:
        now = now or datetime.now(timezone.utc)
        account_cutoff = now - timedelta(days=settings.unverified_account_retention_days)
        token_cutoff = now - timedelta(days=settings.expired_token_retention_days)

        # Compteurs de tentatives de connexion : sans effet une fois remis à zéro,
        # ils sont supprimés après un jour sans tentative.
        login_attempts = self.login_attempt_repository.delete_inactive_before(
            now - timedelta(days=1)
        )

        # Les comptes d'abord : leurs jetons partent avec eux (ON DELETE CASCADE).
        return PurgeResult(
            unverified_accounts=self.user_repository.delete_unverified_created_before(account_cutoff),
            email_verification_tokens=self.email_verification_repository.delete_expired_before(token_cutoff),
            password_reset_tokens=self.password_reset_repository.delete_expired_before(token_cutoff),
            refresh_tokens=self.refresh_token_repository.delete_expired_before(token_cutoff),
            login_attempts=login_attempts,
        )
