# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    String,
    Boolean,
    DateTime,
    CheckConstraint,
    func,
    text,
    true
)

from core.database import Base


# ======================================
# 2. CUSTOMER DATABASE MODEL
# ======================================

class Customer(Base):

    __tablename__ = "customers"

    __table_args__ = (
        CheckConstraint(
            "customer_type IN ('INDIVIDUAL', 'BUSINESS')",
            name="ck_customer_type"
        ),
    )

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Customer name
    customer_name = Column(
        String(150),
        nullable=False,
        index=True
    )

    # Customer type
    customer_type = Column(
        String(20),
        nullable=False,
        default="INDIVIDUAL",
        server_default="INDIVIDUAL"
    )

    # Contact person
    contact_person = Column(
        String(100),
        nullable=True
    )

    # Customer email
    email = Column(
        String(255),
        nullable=True,
        index=True
    )

    # Customer phone
    phone = Column(
        String(20),
        nullable=False,
        index=True
    )

    # GST identification number
    gstin = Column(
        String(15),
        nullable=True,
        unique=True
    )

    # Customer billing address
    billing_address = Column(
        String(500),
        nullable=True
    )

    # Customer city
    city = Column(
        String(100),
        nullable=True
    )

    # Customer state
    state = Column(
        String(100),
        nullable=True
    )

    # Postal code
    postal_code = Column(
        String(10),
        nullable=True
    )

    # Customer account status
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true()
    )

    # Record creation timestamp
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())")
    )

    # Record modification timestamp
    updated_at = Column(
        DateTime,
        nullable=False,
        server_default=text("(UTC_TIMESTAMP())"),
        onupdate=func.utc_timestamp()
    )