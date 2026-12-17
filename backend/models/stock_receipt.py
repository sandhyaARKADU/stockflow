# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    text
)

from sqlalchemy.orm import relationship

from core.database import Base


# ======================================
# 2. STOCK RECEIPT MODEL
# ======================================

class StockReceipt(Base):

    __tablename__ = "stock_receipts"

    __table_args__ = (

        UniqueConstraint(
            "received_by",
            "idempotency_key",
            name="uq_stock_receipt_request"
        ),

    )

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Unique receipt number
    receipt_number = Column(
        String(50),
        nullable=False,
        unique=True
    )

    # Purchase order connection
    purchase_order_id = Column(
        BigInteger,
        ForeignKey(
            "purchase_orders.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    # Warehouse connection
    warehouse_id = Column(
        BigInteger,
        ForeignKey("warehouses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    # Receiving user
    received_by = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    # Prevent duplicate receipt requests
    idempotency_key = Column(
        String(64),
        nullable=False
    )

    request_hash = Column(
        String(64),
        nullable=False
    )

    # Optional supplier delivery reference
    delivery_reference = Column(
        String(100),
        nullable=True
    )

    notes = Column(
        String(500),
        nullable=True
    )

    # Received timestamp
    received_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())")
    )

    # Relationships
    purchase_order = relationship("PurchaseOrder")

    warehouse = relationship("Warehouse")

    items = relationship(
        "StockReceiptItem",
        back_populates="receipt"
    )