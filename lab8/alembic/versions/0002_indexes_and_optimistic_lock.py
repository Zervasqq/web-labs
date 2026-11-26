"""add version column and composite/city indexes

Revision ID: 0002_indexes_lock
Revises: 0001_initial
Create Date: 2026-11-26 13:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_indexes_lock"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
    )
    op.create_index("ix_users_active_age", "users", ["is_active", "age"], unique=False)
    op.create_index("ix_user_profiles_city", "user_profiles", ["city"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_user_profiles_city", table_name="user_profiles")
    op.drop_index("ix_users_active_age", table_name="users")
    op.drop_column("users", "version")
