"""add login attempts

Revision ID: 7a3f9c2e5b81
Revises: bd7a0dd4a8b9
Create Date: 2026-11-29 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7a3f9c2e5b81'
down_revision: Union[str, Sequence[str], None] = 'bd7a0dd4a8b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Compteur des tentatives de connexion par adresse courriel (empreinte SHA-256),
# pour la limite des essais de mots de passe (services/login_throttle_service.py).
def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'login_attempts',
        sa.Column('email_hash', sa.String(length=64), nullable=False),
        sa.Column('attempt_count', sa.Integer(), nullable=False),
        sa.Column('last_attempt_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('blocked_until', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('email_hash'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('login_attempts')
