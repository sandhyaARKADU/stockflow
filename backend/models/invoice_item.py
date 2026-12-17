# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    String,
    Numeric,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint
)

from sqlalchemy.orm import relationship

from core.database import Base


# ======================================
# 2. INVOICE ITEM MODEL
# ======================================

class InvoiceItem(Base):

    __tablename__ = "invoice_items"

    __table_args__ = (

        UniqueConstraint(
            "invoice_id",
            "product_id",
            name="uq_invoice_product"
        ),

        CheckConstraint(
            "quantity > 0",
            name="ck_invoice_item_quantity"
        ),

        CheckConstraint(
            "unit_price >= 0 AND line_total >= 0",
            name="ck_invoice_item_amount"
        ),

    )

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    invoice_id = Column(
        BigInteger,
        ForeignKey(
            "invoices.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    product_id = Column(
        BigInteger,
        ForeignKey(
            "products.id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    # Historical product information
    product_name = Column(
        String(150),
        nullable=False
    )

    sku = Column(
        String(100),
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False
    )

    unit_price = Column(
        Numeric(18, 2),
        nullable=False
    )

    line_total = Column(
        Numeric(18, 2),
        nullable=False
    )

    invoice = relationship(
        "Invoice",
        back_populates="items"
    )

    product = relationship("Product")