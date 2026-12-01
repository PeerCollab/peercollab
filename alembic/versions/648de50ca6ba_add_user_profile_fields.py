"""add user profile fields

Revision ID: 648de50ca6ba
Revises: ca61053cbe81
"""

from alembic import op
import sqlalchemy as sa

revision = '648de50ca6ba'
down_revision = 'ca61053cbe81'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('website_url', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('skills', sa.JSON(), nullable=True))
    op.add_column('users', sa.Column('interests', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'interests')
    op.drop_column('users', 'skills')
    op.drop_column('users', 'website_url')
