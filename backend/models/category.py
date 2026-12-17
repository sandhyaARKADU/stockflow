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
# 2. CATEGORY DATABASE MODEL
# ======================================

class Category(Base):

    __tablename__ = "categories"

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Unique category name
    name = Column(
        String(100),
        nullable=False,
        unique=True
    )

    # Optional category description
    description = Column(
        String(255),
        nullable=True
    )

    # Category status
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