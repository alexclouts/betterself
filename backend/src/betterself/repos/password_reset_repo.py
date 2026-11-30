import uuid
from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from betterself.models.password_reset_models import PasswordResetToken


class PasswordResetRepository:
    def __init__(self, db: Session):
        self.db = db


    # Ajoute un nouveau jeton à la base de données.
    def add(self, token: PasswordResetToken) -> PasswordResetToken:
        self.db.add(token)
        self.db.flush()
        return token


    # Récupère un jeton par son hash et verrouille la ligne jusqu'à la fin de la
    # transaction : deux requêtes simultanées ne peuvent pas utiliser le même jeton.
    # Retourne None si le jeton n'existe pas.
    def get_by_hash_for_update(self, token_hash: str) -> PasswordResetToken | None:
        query = select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
        ).with_for_update()
        return self.db.scalar(query)


    # Récupère le jeton le plus récent d'un utilisateur, utilisé ou non.
    def get_latest_for_user(self, user_id: uuid.UUID) -> PasswordResetToken | None:
        query = (
            select(PasswordResetToken)
            .where(PasswordResetToken.user_id == user_id)
            .order_by(PasswordResetToken.created_at.desc())
            .limit(1)
        )
        return self.db.scalar(query)


    # Annule les jetons encore valides d'un utilisateur.
    def invalidate_for_user(self, user_id: uuid.UUID, now: datetime) -> None:
        self.db.execute(
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
            )
            .values(used_at=now)
        )


    # Supprime les jetons expirés avant la date donnée (conservation limitée).
    # Retourne le nombre de jetons supprimés.
    def delete_expired_before(self, cutoff: datetime) -> int:
        result = self.db.execute(
            delete(PasswordResetToken).where(PasswordResetToken.expires_at < cutoff)
        )
        return result.rowcount
