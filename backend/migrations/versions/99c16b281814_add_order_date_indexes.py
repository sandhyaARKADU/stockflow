"""add_order_date_indexes

Revision ID: 99c16b281814
Revises: 6c537e37f5a5
Create Date: 2026-12-15 15:22:37.001738

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '99c16b281814'
down_revision: Union[str, Sequence[str], None] = '6c537e37f5a5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(
        op.f('ix_purchase_orders_order_date'),
        'purchase_orders',
        ['order_date'],
        unique=False
    )
    op.create_index(
        op.f('ix_sales_orders_order_date'),
        'sales_orders',
        ['order_date'],
        unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(
        op.f('ix_sales_orders_order_date'),
        table_name='sales_orders'
    )
    op.drop_index(
        op.f('ix_purchase_orders_order_date'),
        table_name='purchase_orders'
    )
