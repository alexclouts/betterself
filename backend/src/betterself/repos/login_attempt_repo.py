from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from betterself.models.login_attempt_models import LoginAttempt


class LoginAttemptRepository:
    def __init__(self, db: Session):
        self.db = db


    # Récupère la ligne d'une adresse et la verrouille jusqu'à la fin de la transaction,
    # en la créant au besoin. Deux tentatives simultanées pour la même adresse passent
    # donc l'une après l'autre : elles ne peuvent pas contourner la limite ensemble.
    def get_or_create_for_update(self, email_hash: str) -> LoginAttempt:
        self.db.execute(
            insert(LoginAttempt)
            .values(email_hash=email_hash, attempt_count=0)
            .on_conflict_do_nothing(index_elements=[LoginAttempt.email_hash])
        )
        query = select(LoginAttempt).where(
            LoginAttempt.email_hash == email_hash,
        ).with_for_update().execution_options(populate_existing=True)
        return self.db.scalar(query)


    # Efface le compteur d'une adresse (connexion réussie).
    def delete(self, email_hash: str) -> None:
        self.db.execute(
            delete(LoginAttempt).where(LoginAttempt.email_hash == email_hash)
        )


    # Supprime les lignes sans tentative depuis `cutoff`. Retourne le nombre supprimé.
    def delete_inactive_before(self, cutoff: datetime) -> int:
        result = self.db.execute(
            delete(LoginAttempt).where(
                (LoginAttempt.last_attempt_at.is_(None))
                | (LoginAttempt.last_attempt_at < cutoff)
            )
        )
        return result.rowcount
