# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    String,
    Numeric,
    DateTime,
    ForeignKey,
    CheckConstraint,
    text
)

from sqlalchemy.orm import relationship

from core.database import Base


# ======================================
# 2. INVOICE MODEL
# ======================================

class Invoice(Base):

    __tablename__ = "invoices"

    __table_args__ = (

        CheckConstraint(
            "total_amount >= 0",
            name="ck_invoice_total"
        ),

    )

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Unique invoice number
    invoice_number = Column(
        String(50),
        unique=True,
        nullable=False
    )

    # One invoice per sales order
    sales_order_id = Column(
        BigInteger,
        ForeignKey(
            "sales_orders.id",
            ondelete="RESTRICT"
        ),
        unique=True,
        nullable=False
    )

    # Customer connection
    customer_id = Column(
        BigInteger,
        ForeignKey(
            "customers.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    # Preserve customer name at billing time
    customer_name = Column(
        String(150),
        nullable=False
    )

    # Total invoice amount
    total_amount = Column(
        Numeric(18, 2),
        nullable=False
    )

    # User who generated invoice
    created_by = Column(
        BigInteger,
        ForeignKey(
            "users.id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())")
    )

    # Relationships
    sales_order = relationship("SalesOrder")

    customer = relationship("Customer")

    items = relationship(
        "InvoiceItem",
        back_populates="invoice"
    )

    payments = relationship(
        "Payment",
        back_populates="invoice"
    )