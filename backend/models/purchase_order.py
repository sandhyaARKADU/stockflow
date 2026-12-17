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
# 2. PURCHASE ORDER MODEL
# ======================================

class PurchaseOrder(Base):

    __tablename__ = "purchase_orders"

    __table_args__ = (

        CheckConstraint(
            "total_amount >= 0",
            name="ck_purchase_order_total"
        ),

        CheckConstraint(
            "status IN ('DRAFT', 'APPROVED', "
            "'PARTIALLY_RECEIVED', 'RECEIVED', 'CANCELLED')",
            name="ck_purchase_order_status"
        ),

    )

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Unique purchase order number
    order_number = Column(
        String(50),
        unique=True,
        nullable=False
    )

    # Supplier connection
    supplier_id = Column(
        BigInteger,
        ForeignKey("suppliers.id", ondelete="RESTRICT"),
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

    # Purchase order date
    order_date = Column(
        Date,
        nullable=False,
        index=True
    )

    # Expected delivery date
    expected_delivery_date = Column(
        Date,
        nullable=True
    )

    # Total purchase amount
    total_amount = Column(
        Numeric(18, 2),
        nullable=False,
        default=0,
        server_default=text("0")
    )

    # Purchase order status
    status = Column(
        String(30),
        nullable=False,
        default="DRAFT",
        server_default=text("'DRAFT'"),
        index=True
    )

    # Additional notes
    notes = Column(
        String(500),
        nullable=True
    )

    # Order creator
    created_by = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    # Order approver
    approved_by = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=True
    )

    approved_at = Column(
        DateTime,
        nullable=True
    )

    # Created timestamp
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())")
    )

    # Updated timestamp
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())"),
        onupdate=func.utc_timestamp()
    )

    # Relationships
    supplier = relationship("Supplier")

    warehouse = relationship("Warehouse")

    items = relationship(
        "PurchaseOrderItem",
        back_populates="purchase_order",
        cascade="all, delete-orphan"
    )