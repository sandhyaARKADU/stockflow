# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)

from sales_orders.schemas import MAX_ID


# ======================================
# 2. DISPATCH ITEM REQUEST
# ======================================

class DispatchItemCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    sales_order_item_id: int = Field(
        gt=0,
        le=MAX_ID
    )

    dispatched_quantity: int = Field(
        gt=0,
        le=1000000,
        strict=True
    )


# ======================================
# 3. STOCK DISPATCH REQUEST
# ======================================

class StockDispatchCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    sales_order_id: int = Field(
        gt=0,
        le=MAX_ID
    )

    delivery_reference: str | None = Field(
        default=None,
        max_length=100
    )

    notes: str | None = Field(
        default=None,
        max_length=500
    )

    items: list[DispatchItemCreate] = Field(
        min_length=1,
        max_length=100
    )

    @field_validator(
        "delivery_reference",
        "notes",
        mode="before"
    )
    @classmethod
    def normalize_optional_fields(cls, value):

        if isinstance(value, str):
            return value.strip() or None

        return value

    @model_validator(mode="after")
    def validate_items(self):

        ids = [
            item.sales_order_item_id
            for item in self.items
        ]

        if len(ids) != len(set(ids)):

            raise ValueError(
                "Duplicate sales order items"
            )

        return self


# ======================================
# 4. DISPATCH ITEM RESPONSE
# ======================================

class DispatchItemResponse(BaseModel):

    id: int

    sales_order_item_id: int

    product_id: int

    product_name: str

    dispatched_quantity: int


# ======================================
# 5. DISPATCH RESPONSE
# ======================================

class StockDispatchResponse(BaseModel):

    id: int

    dispatch_number: str

    sales_order_id: int

    order_number: str

    warehouse_id: int

    warehouse_name: str

    dispatched_by: int

    dispatched_at: datetime

    delivery_reference: str | None

    notes: str | None

    items: list[DispatchItemResponse]


# ======================================
# 6. PENDING ITEM RESPONSE
# ======================================

class PendingDispatchItem(BaseModel):

    sales_order_item_id: int

    product_id: int

    product_name: str

    ordered_quantity: int

    dispatched_quantity: int

    pending_quantity: int


# ======================================
# 7. ELIGIBLE ORDER RESPONSE
# ======================================

class EligibleOrderResponse(BaseModel):

    id: int

    order_number: str

    customer_name: str

    warehouse_name: str

    status: str


class EligibleOrderListResponse(BaseModel):

    items: list[EligibleOrderResponse]

    total: int

    page: int

    page_size: int


# ======================================
# 8. DISPATCH LIST RESPONSE
# ======================================

class StockDispatchListResponse(BaseModel):

    items: list[StockDispatchResponse]

    total: int

    page: int

    page_size: int