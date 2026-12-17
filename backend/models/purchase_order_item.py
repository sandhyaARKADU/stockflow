# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    Numeric,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    text
)

from sqlalchemy.orm import relationship

from core.database import Base


# ======================================
# 2. PURCHASE ORDER ITEM MODEL
# ======================================

class PurchaseOrderItem(Base):

    __tablename__ = "purchase_order_items"

    __table_args__ = (

        UniqueConstraint(
            "purchase_order_id",
            "product_id",
            name="uq_purchase_order_product"
        ),

        CheckConstraint(
            "ordered_quantity > 0",
            name="ck_purchase_order_quantity"
        ),

        CheckConstraint(
            "received_quantity >= 0 "
            "AND received_quantity <= ordered_quantity",
            name="ck_purchase_received_quantity"
        ),

        CheckConstraint(
            "unit_price >= 0 AND line_total >= 0",
            name="ck_purchase_item_price"
        ),

    )

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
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

    # Product connection
    product_id = Column(
        BigInteger,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    # Ordered quantity
    ordered_quantity = Column(
        Integer,
        nullable=False
    )

    # Received quantity
    received_quantity = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0")
    )

    # Purchase price per unit
    unit_price = Column(
        Numeric(18, 2),
        nullable=False
    )

    # Quantity multiplied by unit price
    line_total = Column(
        Numeric(18, 2),
        nullable=False
    )

    # Relationships
    purchase_order = relationship(
        "PurchaseOrder",
        back_populates="items"
    )

    product = relationship("Product")

    # Calculate pending quantity
    @property
    def pending_quantity(self):

        return (
            self.ordered_quantity -
            self.received_quantity
        )