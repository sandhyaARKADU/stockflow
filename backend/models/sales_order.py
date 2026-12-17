# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    String,
    Date,
    DateTime,
    Numeric,
    ForeignKey,
    CheckConstraint,
    func,
    text
)

from sqlalchemy.orm import relationship

from core.database import Base


# ======================================
# 2. SALES ORDER MODEL
# ======================================

class SalesOrder(Base):

    __tablename__ = "sales_orders"

    __table_args__ = (

        CheckConstraint(
            "total_amount >= 0",
            name="ck_sales_order_total"
        ),

        CheckConstraint(
            "status IN ('DRAFT', 'CONFIRMED', "
            "'PARTIALLY_DISPATCHED', "
            "'DISPATCHED', 'CANCELLED')",
            name="ck_sales_order_status"
        ),

    )

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Unique sales order number
    order_number = Column(
        String(50),
        unique=True,
        nullable=False
    )

    # Customer connection
    customer_id = Column(
        BigInteger,
        ForeignKey("customers.id", ondelete="RESTRICT"),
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

    order_date = Column(
        Date,
        nullable=False,
        index=True
    )

    total_amount = Column(
        Numeric(18, 2),
        nullable=False,
        server_default=text("0")
    )

    status = Column(
        String(30),
        nullable=False,
        default="DRAFT",
        server_default=text("'DRAFT'"),
        index=True
    )

    notes = Column(
        String(500),
        nullable=True
    )

    # User who created the order
    created_by = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    # User who confirmed the order
    confirmed_by = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True
    )

    confirmed_at = Column(
        DateTime,
        nullable=True
    )

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())")
    )

    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())"),
        onupdate=func.utc_timestamp()
    )

    # Relationships
    customer = relationship("Customer")

    warehouse = relationship("Warehouse")

    items = relationship(
        "SalesOrderItem",
        back_populates="sales_order",
        cascade="all, delete-orphan"
    )