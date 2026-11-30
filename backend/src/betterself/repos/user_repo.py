import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from betterself.models.user_models import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    # Récupère un utilisateur par son email. Retourne None si l'utilisateur n'existe pas.
    def get_by_email(self, email: str) -> User | None:
        query = select(User).where(
            User.email == email.lower(),
        )
        return self.db.scalar(query)


    # Comme get_by_email, mais verrouille la ligne jusqu'à la fin de la transaction
    # (SELECT ... FOR UPDATE). Une requête simultanée sur le même compte attend son tour.
    def get_by_email_for_update(self, email: str) -> User | None:
        query = select(User).where(
            User.email == email.lower(),
        ).with_for_update()
        return self.db.scalar(query)


    # Récupère un utilisateur par son ID. Retourne None si l'utilisateur n'existe pas.
    def get_by_id(self,user_id: uuid.UUID) -> User | None:
        return self.db.get(User, user_id)


    # Ajoute un nouvel utilisateur à la base de données.
    def add(self,user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user


    # Vérifie si un utilisateur existe par son email.
    def exists_by_email(self,email: str) -> bool:
        return self.get_by_email(email) is not None


    # Supprime un utilisateur. Les clés étrangères (ON DELETE CASCADE) emportent son
    # profil, son objectif, ses cibles, ses pesées, son journal, ses recettes et ses
    # jetons; les aliments qu'il a créés restent dans la liste commune, sans auteur
    # (ON DELETE SET NULL).
    def delete(self, user_id: uuid.UUID) -> None:
        self.db.execute(delete(User).where(User.id == user_id))
        # Les objets déjà chargés dans la session ne correspondent plus à la base.
        self.db.expire_all()


    # Comptes actifs (confirmés et non suspendus) qui n'ont pas accepté la version
    # donnée des conditions : ceux à aviser d'une modification.
    def list_active_without_terms_version(self, version: str) -> list[User]:
        query = (
            select(User)
            .where(
                User.is_active.is_(True),
                User.email_verified_at.is_not(None),
                # IS DISTINCT FROM : inclut les comptes sans version (créés avant les conditions).
                User.terms_version.is_distinct_from(version),
            )
            .order_by(User.created_at, User.id)
        )
        return list(self.db.scalars(query))


    # Supprime les comptes jamais confirmés créés avant la date donnée.
    # Retourne le nombre de comptes supprimés.
    def delete_unverified_created_before(self, cutoff: datetime) -> int:
        result = self.db.execute(
            delete(User).where(
                User.email_verified_at.is_(None),
                User.created_at < cutoff,
            )
        )
        self.db.expire_all()
        return result.rowcount
