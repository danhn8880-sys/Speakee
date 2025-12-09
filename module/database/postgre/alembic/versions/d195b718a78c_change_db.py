"""change_db

Revision ID: d195b718a78c
Revises: 517ef0dae980
Create Date: 2025-12-05 23:35:46.258743

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd195b718a78c'
down_revision: Union[str, Sequence[str], None] = '517ef0dae980'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
