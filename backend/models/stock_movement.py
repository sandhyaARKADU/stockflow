# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    String,
    DateTime,
    ForeignKey,
    CheckConstraint,
    text
)

from core.database import Base


# ======================================
# 2. STOCK MOVEMENT MODEL
# ======================================

class StockMovement(Base):

    __tablename__ = "stock_movements"

    __table_args__ = (

        CheckConstraint(
            "physical_quantity_after >= 0 "
            "AND reserved_quantity_after >= 0 "
            "AND reserved_quantity_after "
            "<= physical_quantity_after",
            name="ck_stock_movement_balance"
        ),

    )

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    product_id = Column(
        BigInteger,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    warehouse_id = Column(
        BigInteger,
        ForeignKey("warehouses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    # PURCHASE_RECEIPT, SALES_DISPATCH, etc.
    movement_type = Column(
        String(40),
        nullable=False,
        index=True
    )

    # Signed physical quantity change
    physical_delta = Column(
        Integer,
        nullable=False,
        default=0
    )

    # Signed reserved quantity change
    reserved_delta = Column(
        Integer,
        nullable=False,
        default=0
    )

    physical_quantity_after = Column(
        Integer,
        nullable=False
    )

    reserved_quantity_after = Column(
        Integer,
        nullable=False
    )

    # Source transaction type
    reference_type = Column(
        String(40),
        nullable=False
    )

    # Source transaction ID
    reference_id = Column(
        BigInteger,
        nullable=False,
        index=True
    )

    created_by = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())"),
        index=True
    )