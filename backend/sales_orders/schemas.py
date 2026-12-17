# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


# ======================================
# 2. CONSTANTS
# ======================================

MAX_ID = 9223372036854775807

SalesStatus = Literal[
    "DRAFT",
    "CONFIRMED",
    "PARTIALLY_DISPATCHED",
    "DISPATCHED",
    "CANCELLED"
]


# ======================================
# 3. SALES ITEM REQUEST
# ======================================

class SalesItemCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    product_id: int = Field(
        gt=0,
        le=MAX_ID
    )

    ordered_quantity: int = Field(
        gt=0,
        le=1000000,
        strict=True
    )


# ======================================
# 4. SALES ORDER REQUEST
# ======================================

class SalesOrderCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    customer_id: int = Field(
        gt=0,
        le=MAX_ID
    )

    warehouse_id: int = Field(
        gt=0,
        le=MAX_ID
    )

    order_date: date

    notes: str | None = Field(
        default=None,
        max_length=500
    )

    items: list[SalesItemCreate] = Field(
        min_length=1,
        max_length=100
    )

    @model_validator(mode="after")
    def validate_products(self):

        product_ids = [
            item.product_id
            for item in self.items
        ]

        if len(product_ids) != len(set(product_ids)):

            raise ValueError(
                "Duplicate products are not allowed"
            )

        return self


# ======================================
# 5. SALES UPDATE REQUEST
# ======================================

class SalesOrderUpdate(SalesOrderCreate):

    pass


# ======================================
# 6. SALES ITEM RESPONSE
# ======================================

class SalesItemResponse(BaseModel):

    id: int

    product_id: int

    product_name: str

    ordered_quantity: int

    dispatched_quantity: int

    pending_quantity: int

    unit_price: Decimal

    line_total: Decimal


# ======================================
# 7. SALES ORDER RESPONSE
# ======================================

class SalesOrderResponse(BaseModel):

    id: int

    order_number: str

    customer_id: int

    customer_name: str

    warehouse_id: int

    warehouse_name: str

    order_date: date

    total_amount: Decimal

    status: SalesStatus

    notes: str | None

    created_by: int

    created_at: datetime

    items: list[SalesItemResponse]


# ======================================
# 8. PAGINATED RESPONSE
# ======================================

class SalesOrderListResponse(BaseModel):

    items: list[SalesOrderResponse]

    total: int

    page: int

    page_size: int