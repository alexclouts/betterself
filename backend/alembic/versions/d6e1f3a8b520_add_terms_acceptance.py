"""add terms acceptance

Revision ID: d6e1f3a8b520
Revises: a1c4e7f2b905
Create Date: 2026-11-29 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd6e1f3a8b520'
down_revision: Union[str, Sequence[str], None] = 'a1c4e7f2b905'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Consentement aux conditions d'utilisation : date et version acceptées à l'inscription.
# Les colonnes acceptent NULL : les comptes créés avant n'ont rien accepté.
def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'users',
        sa.Column('terms_accepted_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        'users',
        sa.Column('terms_version', sa.String(length=20), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users', 'terms_version')
    op.drop_column('users', 'terms_accepted_at')
