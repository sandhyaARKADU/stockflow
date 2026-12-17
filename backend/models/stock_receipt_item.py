# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint
)

from sqlalchemy.orm import relationship

from core.database import Base


# ======================================
# 2. STOCK RECEIPT ITEM MODEL
# ======================================

class StockReceiptItem(Base):

    __tablename__ = "stock_receipt_items"

    __table_args__ = (

        UniqueConstraint(
            "receipt_id",
            "purchase_order_item_id",
            name="uq_receipt_order_item"
        ),

        CheckConstraint(
            "received_quantity > 0",
            name="ck_receipt_quantity"
        ),

    )

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    receipt_id = Column(
        BigInteger,
        ForeignKey(
            "stock_receipts.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    purchase_order_item_id = Column(
        BigInteger,
        ForeignKey(
            "purchase_order_items.id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    product_id = Column(
        BigInteger,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False
    )

    received_quantity = Column(
        Integer,
        nullable=False
    )

    # Relationships
    receipt = relationship(
        "StockReceipt",
        back_populates="items"
    )

    purchase_order_item = relationship(
        "PurchaseOrderItem"
    )

    product = relationship("Product")