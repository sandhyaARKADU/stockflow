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
# 2. SALES ORDER ITEM MODEL
# ======================================

class SalesOrderItem(Base):

    __tablename__ = "sales_order_items"

    __table_args__ = (

        UniqueConstraint(
            "sales_order_id",
            "product_id",
            name="uq_sales_order_product"
        ),

        CheckConstraint(
            "ordered_quantity > 0",
            name="ck_sales_order_quantity"
        ),

        CheckConstraint(
            "dispatched_quantity >= 0 AND "
            "dispatched_quantity <= ordered_quantity",
            name="ck_sales_dispatched_quantity"
        ),

        CheckConstraint(
            "unit_price >= 0 AND line_total >= 0",
            name="ck_sales_item_price"
        ),

    )

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    sales_order_id = Column(
        BigInteger,
        ForeignKey(
            "sales_orders.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    product_id = Column(
        BigInteger,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    ordered_quantity = Column(
        Integer,
        nullable=False
    )

    dispatched_quantity = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0")
    )

    unit_price = Column(
        Numeric(18, 2),
        nullable=False
    )

    line_total = Column(
        Numeric(18, 2),
        nullable=False
    )

    sales_order = relationship(
        "SalesOrder",
        back_populates="items"
    )

    product = relationship("Product")

    # Calculate pending dispatch quantity
    @property
    def pending_quantity(self):

        return (
            self.ordered_quantity -
            self.dispatched_quantity
        )