# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    String,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    text
)

from sqlalchemy.orm import relationship

from core.database import Base


# ======================================
# 2. PAYMENT MODEL
# ======================================

class Payment(Base):

    __tablename__ = "payments"

    __table_args__ = (

        CheckConstraint(
            "amount > 0",
            name="ck_payment_amount"
        ),

        CheckConstraint(
            "payment_method IN "
            "('CASH', 'CARD', 'UPI', 'BANK_TRANSFER')",
            name="ck_payment_method"
        ),

        UniqueConstraint(
            "received_by",
            "idempotency_key",
            name="uq_payment_request"
        ),

    )

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    payment_number = Column(
        String(50),
        unique=True,
        nullable=False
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

    amount = Column(
        Numeric(18, 2),
        nullable=False
    )

    payment_method = Column(
        String(30),
        nullable=False
    )

    payment_date = Column(
        Date,
        nullable=False
    )

    transaction_reference = Column(
        String(100),
        nullable=True
    )

    notes = Column(
        String(500),
        nullable=True
    )

    received_by = Column(
        BigInteger,
        ForeignKey(
            "users.id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    # Duplicate request protection
    idempotency_key = Column(
        String(64),
        nullable=False
    )

    request_hash = Column(
        String(64),
        nullable=False
    )

    created_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())")
    )

    invoice = relationship(
        "Invoice",
        back_populates="payments"
    )