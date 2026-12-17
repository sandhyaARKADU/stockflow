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
# 2. STOCK DISPATCH MODEL
# ======================================

class StockDispatch(Base):

    __tablename__ = "stock_dispatches"

    __table_args__ = (

        UniqueConstraint(
            "dispatched_by",
            "idempotency_key",
            name="uq_stock_dispatch_request"
        ),

    )

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    dispatch_number = Column(
        String(50),
        unique=True,
        nullable=False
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

    warehouse_id = Column(
        BigInteger,
        ForeignKey(
            "warehouses.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    dispatched_by = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    idempotency_key = Column(
        String(64),
        nullable=False
    )

    request_hash = Column(
        String(64),
        nullable=False
    )

    delivery_reference = Column(
        String(100),
        nullable=True
    )

    notes = Column(
        String(500),
        nullable=True
    )

    dispatched_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())")
    )

    sales_order = relationship("SalesOrder")

    warehouse = relationship("Warehouse")

    items = relationship(
        "StockDispatchItem",
        back_populates="dispatch"
    )