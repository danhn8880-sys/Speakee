"""add sequences for id columns

Revision ID: c5c773300465
Revises: a16d10d84383
Create Date: 2025-11-05 03:51:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c5c773300465'
down_revision: Union[str, None] = 'a16d10d84383'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add sequences for autoincrement id columns."""
    
    # List of tables that need sequences
    tables = ['auths', 'roles', 'scenarios', 'users', 'sessions', 'sentences', 'userscores', 'feedbacks']
    
    for table in tables:
        # Create sequence
        op.execute(f"CREATE SEQUENCE IF NOT EXISTS {table}_id_seq")
        
        # Set current value of sequence based on max id (if any data exists)
        op.execute(f"""
            SELECT setval('{table}_id_seq', COALESCE((SELECT MAX(id) FROM {table}), 0) + 1, false)
        """)
        
        # Set sequence as default for id column
        op.execute(f"ALTER TABLE {table} ALTER COLUMN id SET DEFAULT nextval('{table}_id_seq')")
        
        # Set sequence owner to id column (so sequence is dropped when column is dropped)
        op.execute(f"ALTER SEQUENCE {table}_id_seq OWNED BY {table}.id")


def downgrade() -> None:
    """Remove sequences from id columns."""
    
    tables = ['auths', 'roles', 'scenarios', 'users', 'sessions', 'sentences', 'userscores', 'feedbacks']
    
    for table in tables:
        # Remove default
        op.execute(f"ALTER TABLE {table} ALTER COLUMN id DROP DEFAULT")
        
        # Drop sequence
        op.execute(f"DROP SEQUENCE IF EXISTS {table}_id_seq")
