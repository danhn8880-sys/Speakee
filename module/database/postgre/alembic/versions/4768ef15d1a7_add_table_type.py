"""add table type

Revision ID: 4768ef15d1a7
Revises: 6c291c05b5ae
Create Date: 2026-01-15 21:42:31.670948

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4768ef15d1a7'
down_revision: Union[str, Sequence[str], None] = '6c291c05b5ae'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
