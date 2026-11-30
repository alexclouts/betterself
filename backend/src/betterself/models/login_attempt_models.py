from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from betterself.core.database import Base

"""
Tentatives de connexion récentes pour une adresse courriel, contre les essais de mots
de passe en série (voir services/login_throttle_service.py).

La clé est l'empreinte SHA-256 de l'adresse (en minuscules), et non l'adresse elle-même :
les adresses tapées par erreur ou par un attaquant ne sont pas conservées en clair.
L'adresse n'a pas besoin d'avoir un compte : sinon, la limite révélerait quelles
adresses en ont un.

La ligne est supprimée après une connexion réussie, et par la purge quotidienne
(scripts/purge_expired_data.py) quand elle n'a plus d'effet.
"""

class LoginAttempt(Base):
    __tablename__ = "login_attempts"

    # Empreinte SHA-256 en hexadécimal : toujours 64 caractères.
    email_hash: Mapped[str] = mapped_column(
        String(64),
        primary_key=True,
    )

    # Tentatives depuis la dernière connexion réussie (ou depuis la remise à zéro).
    attempt_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    last_attempt_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Aucune tentative n'est acceptée avant cette date. NULL : pas d'attente.
    blocked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
