"""create user skills and interests tables

Revision ID: f5a1d3f145f1
Revises: 648de50ca6ba, f2d357759873
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f5a1d3f145f1'
down_revision: Union[str, Sequence[str], None] = (
    '648de50ca6ba',
    'f2d357759873',
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create user skills and interests tables."""

    op.create_table(
        'user_interests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('interest', sa.String(length=100), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(),
            server_default=sa.text('CURRENT_TIMESTAMP'),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ['user_id'],
            ['users.id'],
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'user_id',
            'interest',
            name='uq_user_interest',
        ),
    )

    op.create_index(
        'ix_user_interests_id',
        'user_interests',
        ['id'],
        unique=False,
    )

    op.create_table(
        'user_skills',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('skill', sa.String(length=100), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(),
            server_default=sa.text('CURRENT_TIMESTAMP'),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ['user_id'],
            ['users.id'],
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'user_id',
            'skill',
            name='uq_user_skill',
        ),
    )

    op.create_index(
        'ix_user_skills_id',
        'user_skills',
        ['id'],
        unique=False,
    )


def downgrade() -> None:
    """Remove user skills and interests tables."""

    op.drop_index('ix_user_skills_id', table_name='user_skills')
    op.drop_table('user_skills')

    op.drop_index('ix_user_interests_id', table_name='user_interests')
    op.drop_table('user_interests')