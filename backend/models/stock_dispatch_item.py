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
# 2. STOCK DISPATCH ITEM MODEL
# ======================================

class StockDispatchItem(Base):

    __tablename__ = "stock_dispatch_items"

    __table_args__ = (

        UniqueConstraint(
            "dispatch_id",
            "sales_order_item_id",
            name="uq_dispatch_sales_item"
        ),

        CheckConstraint(
            "dispatched_quantity > 0",
            name="ck_dispatch_quantity"
        ),

    )

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    dispatch_id = Column(
        BigInteger,
        ForeignKey(
            "stock_dispatches.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    sales_order_item_id = Column(
        BigInteger,
        ForeignKey(
            "sales_order_items.id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    product_id = Column(
        BigInteger,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False
    )

    dispatched_quantity = Column(
        Integer,
        nullable=False
    )

    dispatch = relationship(
        "StockDispatch",
        back_populates="items"
    )

    sales_order_item = relationship("SalesOrderItem")

    product = relationship("Product")