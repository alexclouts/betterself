from betterself.core.database import SessionLocal
# Tous les modèles doivent être chargés pour que SQLAlchemy résolve les relations,
# comme dans alembic/env.py.
from betterself.models import (  # noqa: F401
    consumption_models,
    email_verification_models,
    food_models,
    goal_models,
    login_attempt_models,
    measurement_models,
    password_reset_models,
    profile_models,
    recipe_models,
    refresh_token_models,
    target_models,
    user_models,
)
from betterself.repos.login_attempt_repo import LoginAttemptRepository
from betterself.repos.email_verification_repo import EmailVerificationRepository
from betterself.repos.password_reset_repo import PasswordResetRepository
from betterself.repos.refresh_token_repo import RefreshTokenRepository
from betterself.repos.user_repo import UserRepository
from betterself.services.retention_service import RetentionService

"""
Applique les durées de conservation de la politique de confidentialité : supprime
les comptes jamais confirmés depuis 30 jours et les jetons expirés depuis 30 jours
(voir services/retention_service.py).

À planifier au moins une fois par jour (cron, minuterie systemd, tâche planifiée de
l'hébergeur...). Sans planification, la politique n'est pas respectée.

Usage (depuis backend/) :
    uv run python -m betterself.scripts.purge_expired_data
"""


def main() -> None:
    with SessionLocal() as db:
        result = RetentionService(
            user_repository=UserRepository(db),
            email_verification_repository=EmailVerificationRepository(db),
            password_reset_repository=PasswordResetRepository(db),
            refresh_token_repository=RefreshTokenRepository(db),
            login_attempt_repository=LoginAttemptRepository(db),
        ).purge()
        db.commit()
    # Seulement des nombres : aucune adresse courriel dans la sortie (journaux).
    print(
        f"{result.unverified_accounts} comptes non confirmés supprimés, "
        f"{result.email_verification_tokens} jetons de confirmation, "
        f"{result.password_reset_tokens} jetons de réinitialisation, "
        f"{result.refresh_tokens} jetons de session expirés supprimés, "
        f"{result.login_attempts} compteurs de tentatives de connexion supprimés."
    )


if __name__ == "__main__":
    main()
