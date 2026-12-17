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
# 2. WAREHOUSE DATABASE MODEL
# ======================================

class Warehouse(Base):

    __tablename__ = "warehouses"

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Unique warehouse code
    warehouse_code = Column(
        String(30),
        nullable=False,
        unique=True
    )

    # Warehouse name
    warehouse_name = Column(
        String(150),
        nullable=False,
        index=True
    )

    # Warehouse manager name
    manager_name = Column(
        String(100),
        nullable=True
    )

    # Warehouse email
    email = Column(
        String(255),
        nullable=True
    )

    # Warehouse phone
    phone = Column(
        String(20),
        nullable=True
    )

    # Warehouse address
    address = Column(
        String(500),
        nullable=False
    )

    # Warehouse city
    city = Column(
        String(100),
        nullable=False,
        index=True
    )

    # Warehouse state
    state = Column(
        String(100),
        nullable=False
    )

    # Warehouse postal code
    postal_code = Column(
        String(10),
        nullable=True
    )

    # Warehouse status
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=true()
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