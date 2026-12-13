"""Initial migration

Revision ID: 570fb2d15da0
Revises:
Create Date: 2026-12-12 10:01:37.008932

"""
from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = '570fb2d15da0'
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
