"""force drop roles properly

Revision ID: 135d61f677fa
Revises: 523b638ef4b7
Create Date: 2025-11-09 09:56:56.103211

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '135d61f677fa'
down_revision: Union[str, Sequence[str], None] = '523b638ef4b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("DROP TABLE IF EXISTS roles CASCADE;")


def downgrade() -> None:
    """Downgrade schema."""
    pass
