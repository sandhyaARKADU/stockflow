# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    String,
    Text,
    Numeric,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func,
    text,
    true
)

from sqlalchemy.orm import relationship

from core.database import Base


# ======================================
# 2. PRODUCT DATABASE MODEL
# ======================================

class Product(Base):

    __tablename__ = "products"

    __table_args__ = (

        CheckConstraint(
            "purchase_price >= 0",
            name="ck_products_purchase_price"
        ),

        CheckConstraint(
            "selling_price >= 0",
            name="ck_products_selling_price"
        ),

        CheckConstraint(
            "reorder_level >= 0",
            name="ck_products_reorder_level"
        ),

    )

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Unique stock keeping unit
    sku = Column(
        String(50),
        nullable=False,
        unique=True
    )

    # Product name
    product_name = Column(
        String(150),
        nullable=False,
        index=True
    )

    # Optional unique barcode
    barcode = Column(
        String(100),
        nullable=True,
        unique=True
    )

    # Category foreign key
    category_id = Column(
        BigInteger,
        ForeignKey(
            "categories.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    # Preferred supplier foreign key
    supplier_id = Column(
        BigInteger,
        ForeignKey(
            "suppliers.id",
            ondelete="RESTRICT"
        ),
        nullable=True,
        index=True
    )

    # Product description
    description = Column(
        Text,
        nullable=True
    )

    # Product purchase price
    purchase_price = Column(
        Numeric(18, 2),
        nullable=False
    )

    # Product selling price
    selling_price = Column(
        Numeric(18, 2),
        nullable=False
    )

    # Unit of measurement
    unit = Column(
        String(20),
        nullable=False
    )

    # Minimum stock threshold
    reorder_level = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0")
    )

    # Product status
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

    # Category relationship
    category = relationship("Category")

    # Supplier relationship
    supplier = relationship("Supplier")