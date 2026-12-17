"""add_user_token_version

Revision ID: c4e8f1a29b10
Revises: 99c16b281814
Create Date: 2026-12-17 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c4e8f1a29b10"
down_revision: Union[str, Sequence[str], None] = "99c16b281814"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema by adding non-null token_version with safe default 1."""
    op.add_column(
        "users",
        sa.Column(
            "token_version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False
        )
    )


def downgrade() -> None:
    """Downgrade schema by removing token_version from users."""
    op.drop_column("users", "token_version")
