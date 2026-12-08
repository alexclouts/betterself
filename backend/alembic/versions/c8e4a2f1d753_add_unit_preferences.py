"""add unit preferences to user profiles

Revision ID: c8e4a2f1d753
Revises: 7a3f9c2e5b81
Create Date: 2026-12-08 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c8e4a2f1d753'
down_revision: Union[str, Sequence[str], None] = '7a3f9c2e5b81'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Les profils existants reçoivent kg et cm, les unités déjà affichées dans l'application.
    op.add_column(
        'user_profiles',
        sa.Column('weight_unit', sa.String(length=3), nullable=False, server_default='kg'),
    )
    op.add_column(
        'user_profiles',
        sa.Column('height_unit', sa.String(length=5), nullable=False, server_default='cm'),
    )
    op.create_check_constraint(
        'user_profiles_check_weight_unit',
        'user_profiles',
        "weight_unit IN ('kg', 'lbs')",
    )
    op.create_check_constraint(
        'user_profiles_check_height_unit',
        'user_profiles',
        "height_unit IN ('cm', 'ft_in')",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('user_profiles_check_height_unit', 'user_profiles', type_='check')
    op.drop_constraint('user_profiles_check_weight_unit', 'user_profiles', type_='check')
    op.drop_column('user_profiles', 'height_unit')
    op.drop_column('user_profiles', 'weight_unit')
