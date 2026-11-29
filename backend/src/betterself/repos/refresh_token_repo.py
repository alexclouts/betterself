import uuid
from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from betterself.models.refresh_token_models import RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: Session):
        self.db = db


    # Ajoute un nouveau jeton à la base de données.
    def add(self, token: RefreshToken) -> RefreshToken:
        self.db.add(token)
        self.db.flush()
        return token


    # Récupère un jeton par son hash et verrouille la ligne jusqu'à la fin de la
    # transaction : deux requêtes simultanées ne peuvent pas remplacer le même jeton.
    # Retourne None si le jeton n'existe pas.
    def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None:
        query = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
        ).with_for_update()
        return self.db.scalar(query)


    # Révoque tous les jetons encore actifs d'une session.
    def revoke_family(self, family_id: uuid.UUID, now: datetime) -> None:
        self.db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )


    # Révoque toutes les sessions d'un utilisateur (par exemple après un nouveau mot de passe).
    def revoke_for_user(self, user_id: uuid.UUID, now: datetime) -> None:
        self.db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )


    # Supprime les jetons expirés avant la date donnée (conservation limitée).
    # Retourne le nombre de jetons supprimés.
    def delete_expired_before(self, cutoff: datetime) -> int:
        result = self.db.execute(
            delete(RefreshToken).where(RefreshToken.expires_at < cutoff)
        )
        return result.rowcount
