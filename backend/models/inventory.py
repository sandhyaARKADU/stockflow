# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func,
    text
)

from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property

from core.database import Base


# ======================================
# 2. INVENTORY DATABASE MODEL
# ======================================

class Inventory(Base):

    __tablename__ = "inventory"

    # Database constraints
    __table_args__ = (

        UniqueConstraint(
            "product_id",
            "warehouse_id",
            name="uq_inventory_product_warehouse"
        ),

        CheckConstraint(
            "physical_quantity >= 0",
            name="ck_inventory_physical_quantity"
        ),

        CheckConstraint(
            "reserved_quantity >= 0",
            name="ck_inventory_reserved_quantity"
        ),

        CheckConstraint(
            "reserved_quantity <= physical_quantity",
            name="ck_inventory_reserved_physical"
        ),

    )

    # Primary key
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    # Product foreign key
    product_id = Column(
        BigInteger,
        ForeignKey(
            "products.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    # Warehouse foreign key
    warehouse_id = Column(
        BigInteger,
        ForeignKey(
            "warehouses.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    # Physical stock quantity
    physical_quantity = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0")
    )

    # Reserved stock quantity
    reserved_quantity = Column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0")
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

    # Product relationship
    product = relationship("Product")

    # Warehouse relationship
    warehouse = relationship("Warehouse")


    # ======================================
    # 3. CALCULATE AVAILABLE QUANTITY
    # ======================================

    @hybrid_property
    def available_quantity(self):

        return (
            self.physical_quantity -
            self.reserved_quantity
        )