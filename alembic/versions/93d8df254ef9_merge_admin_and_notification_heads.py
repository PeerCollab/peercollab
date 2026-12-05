"""merge admin and notification heads

Revision ID: 93d8df254ef9
Revises: 2b675a191a19, f3c1a7d92b44
Create Date: 2026-12-05 00:09:24.288731

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '93d8df254ef9'
down_revision: Union[str, Sequence[str], None] = ('2b675a191a19', 'f3c1a7d92b44')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
