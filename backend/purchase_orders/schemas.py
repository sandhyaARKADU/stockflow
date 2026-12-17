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
# 2. PURCHASE ORDER STATUS
# ======================================

PurchaseStatus = Literal[
    "DRAFT",
    "APPROVED",
    "PARTIALLY_RECEIVED",
    "RECEIVED",
    "CANCELLED"
]

MAX_ID = 9223372036854775807


# ======================================
# 3. PURCHASE ITEM REQUEST
# ======================================

class PurchaseItemCreate(BaseModel):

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

    unit_price: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2
    )


# ======================================
# 4. PURCHASE ORDER CREATE REQUEST
# ======================================

class PurchaseOrderCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    supplier_id: int = Field(
        gt=0,
        le=MAX_ID
    )

    warehouse_id: int = Field(
        gt=0,
        le=MAX_ID
    )

    order_date: date

    expected_delivery_date: date | None = None

    notes: str | None = Field(
        default=None,
        max_length=500
    )

    items: list[PurchaseItemCreate] = Field(
        min_length=1,
        max_length=100
    )

    # Validate dates and duplicate products
    @model_validator(mode="after")
    def validate_order(self):

        if (
            self.expected_delivery_date
            and self.expected_delivery_date < self.order_date
        ):

            raise ValueError(
                "Delivery date cannot precede order date"
            )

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
# 5. PURCHASE ORDER UPDATE REQUEST
# ======================================

class PurchaseOrderUpdate(PurchaseOrderCreate):

    pass


# ======================================
# 6. PURCHASE ITEM RESPONSE
# ======================================

class PurchaseItemResponse(BaseModel):

    id: int

    product_id: int

    product_name: str

    ordered_quantity: int

    received_quantity: int

    pending_quantity: int

    unit_price: Decimal

    line_total: Decimal


# ======================================
# 7. PURCHASE ORDER RESPONSE
# ======================================

class PurchaseOrderResponse(BaseModel):

    id: int

    order_number: str

    supplier_id: int

    supplier_name: str

    warehouse_id: int

    warehouse_name: str

    order_date: date

    expected_delivery_date: date | None

    total_amount: Decimal

    status: PurchaseStatus

    notes: str | None

    created_by: int

    created_at: datetime

    items: list[PurchaseItemResponse]


# ======================================
# 8. PAGINATED PURCHASE RESPONSE
# ======================================

class PurchaseOrderListResponse(BaseModel):

    items: list[PurchaseOrderResponse]

    total: int

    page: int

    page_size: int