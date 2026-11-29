import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from betterself.core.database import Base

"""
Jeton de rafraîchissement : garde une personne connectée sans redemander son mot de passe.

Même principe que les jetons envoyés par courriel : seul le hash SHA-256 est conservé.
Le jeton voyage dans un cookie HttpOnly, illisible par le JavaScript de la page.

Chaque usage le remplace par un nouveau (rotation) de la même famille : une famille
correspond à une session ouverte sur un appareil. Si un jeton déjà remplacé revient
après le délai de grâce, quelqu'un l'a copié : toute la famille est révoquée.
"""

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    # La suppression d'un utilisateur supprime aussi ses jetons.
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Session à laquelle le jeton appartient : tous les jetons issus d'une même connexion.
    family_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        nullable=False,
        index=True,
    )

    # Hash SHA-256 en hexadécimal : toujours 64 caractères.
    token_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    # Rempli quand le jeton est remplacé par le suivant de sa famille.
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Rempli quand la session est fermée : déconnexion, vol détecté ou nouveau mot de passe.
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
