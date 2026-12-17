# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import re

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


# ======================================
# 2. ALLOWED PRODUCT UNITS
# ======================================

ProductUnit = Literal[
    "PIECE",
    "BOX",
    "PACK",
    "KG",
    "GRAM",
    "LITRE",
    "METRE",
    "SET"
]


# ======================================
# 3. BASE PRODUCT SCHEMA
# ======================================

class ProductBase(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    sku: str = Field(
        min_length=2,
        max_length=50
    )

    product_name: str = Field(
        min_length=2,
        max_length=150
    )

    barcode: str | None = Field(
        default=None,
        max_length=100
    )

    category_id: int = Field(
        gt=0,
        le=9223372036854775807
    )

    supplier_id: int | None = Field(
        default=None,
        gt=0,
        le=9223372036854775807
    )

    description: str | None = Field(
        default=None,
        max_length=2000
    )

    purchase_price: Decimal = Field(
        ge=0,
        max_digits=18,
        decimal_places=2,
        allow_inf_nan=False
    )

    selling_price: Decimal = Field(
        ge=0,
        max_digits=18,
        decimal_places=2,
        allow_inf_nan=False
    )

    unit: ProductUnit

    reorder_level: int = Field(
        default=0,
        ge=0,
        le=2147483647
    )


    # ======================================
    # 4. NORMALIZE SKU
    # ======================================

    @field_validator("sku", mode="before")
    @classmethod
    def normalize_sku(cls, value):

        if isinstance(value, str):

            value = value.strip().upper()

            if not re.fullmatch(
                r"[A-Z0-9_-]+",
                value
            ):

                raise ValueError(
                    "Invalid product SKU"
                )

        return value


    # ======================================
    # 5. NORMALIZE PRODUCT NAME
    # ======================================

    @field_validator(
        "product_name",
        mode="before"
    )
    @classmethod
    def normalize_product_name(cls, value):

        if isinstance(value, str):

            return " ".join(value.split())

        return value


    # ======================================
    # 6. NORMALIZE OPTIONAL FIELDS
    # ======================================

    @field_validator(
        "barcode",
        "description",
        mode="before"
    )
    @classmethod
    def normalize_optional_fields(cls, value):

        if isinstance(value, str):

            return value.strip() or None

        return value


    # ======================================
    # 7. NORMALIZE PRODUCT UNIT
    # ======================================

    @field_validator("unit", mode="before")
    @classmethod
    def normalize_unit(cls, value):

        if isinstance(value, str):

            return value.strip().upper()

        return value


# ======================================
# 8. CREATE PRODUCT SCHEMA
# ======================================

class ProductCreate(ProductBase):

    pass


# ======================================
# 9. UPDATE PRODUCT SCHEMA
# ======================================

class ProductUpdate(ProductBase):

    pass


# ======================================
# 10. PRODUCT RESPONSE SCHEMA
# ======================================

class ProductResponse(BaseModel):

    id: int

    sku: str

    product_name: str

    barcode: str | None

    category_id: int

    category_name: str

    supplier_id: int | None

    supplier_name: str | None

    description: str | None

    purchase_price: Decimal | None

    selling_price: Decimal

    unit: ProductUnit

    reorder_level: int

    is_active: bool

    created_at: datetime

    updated_at: datetime


# ======================================
# 11. PAGINATED RESPONSE SCHEMA
# ======================================

class ProductListResponse(BaseModel):

    items: list[ProductResponse]

    total: int

    page: int

    page_size: int