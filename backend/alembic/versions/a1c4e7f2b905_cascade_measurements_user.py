"""cascade measurements user

Revision ID: a1c4e7f2b905
Revises: f5b2d8e4a167
Create Date: 2026-11-28 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a1c4e7f2b905'
down_revision: Union[str, Sequence[str], None] = 'f5b2d8e4a167'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# La clé étrangère measurements.user_id n'avait pas de ON DELETE : supprimer un
# utilisateur qui avait une pesée échouait (ForeignKeyViolation). Les autres tables
# liées à users (recettes, journal, profil, objectifs, jetons) suppriment déjà en cascade.
def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint('measurements_user_id_fkey', 'measurements', type_='foreignkey')
    op.create_foreign_key(
        'measurements_user_id_fkey',
        'measurements',
        'users',
        ['user_id'],
        ['id'],
        ondelete='CASCADE',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('measurements_user_id_fkey', 'measurements', type_='foreignkey')
    op.create_foreign_key(
        'measurements_user_id_fkey',
        'measurements',
        'users',
        ['user_id'],
        ['id'],
    )
