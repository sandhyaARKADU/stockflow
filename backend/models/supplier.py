# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    String,
    Boolean,
    DateTime,
    func,
    text,
    true
)

from core.database import Base


# ======================================
# 2. SUPPLIER DATABASE MODEL
# ======================================

class Supplier(Base):

    __tablename__ = "suppliers"

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Unique supplier company name
    company_name = Column(
        String(150),
        nullable=False,
        unique=True
    )

    # Supplier contact person
    contact_person = Column(
        String(100),
        nullable=False
    )

    # Supplier email address
    email = Column(
        String(255),
        nullable=True
    )

    # Supplier phone number
    phone = Column(
        String(20),
        nullable=False
    )

    # GST identification number
    gstin = Column(
        String(15),
        nullable=True,
        unique=True
    )

    # Supplier address
    address = Column(
        String(500),
        nullable=True
    )

    # Supplier city
    city = Column(
        String(100),
        nullable=True
    )

    # Supplier state
    state = Column(
        String(100),
        nullable=True
    )

    # Postal code
    postal_code = Column(
        String(10),
        nullable=True
    )

    # Supplier status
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