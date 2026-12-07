"""merge all migration heads

Revision ID: d37cbc8b29a5
Revises: 93d8df254ef9, a2b6d96445ab
Create Date: 2026-12-05 18:39:59.100522

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd37cbc8b29a5'
down_revision: Union[str, Sequence[str], None] = ('93d8df254ef9', 'a2b6d96445ab')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
