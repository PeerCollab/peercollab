"""merge notification and profile heads

Revision ID: a2b6d96445ab
Revises: f3c1a7d92b44, f5a1d3f145f1
Create Date: 2026-12-04 12:50:43.231570

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a2b6d96445ab'
down_revision: Union[str, Sequence[str], None] = ('f3c1a7d92b44', 'f5a1d3f145f1')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
