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

from purchase_orders.schemas import MAX_ID


# ======================================
# 2. STOCK RECEIPT ITEM REQUEST
# ======================================

class StockReceiptItemCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    purchase_order_item_id: int = Field(
        gt=0,
        le=MAX_ID
    )

    received_quantity: int = Field(
        gt=0,
        le=1000000,
        strict=True
    )


# ======================================
# 3. STOCK RECEIPT CREATE REQUEST
# ======================================

class StockReceiptCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    purchase_order_id: int = Field(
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

    items: list[StockReceiptItemCreate] = Field(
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

        item_ids = [

            item.purchase_order_item_id

            for item in self.items

        ]

        if len(item_ids) != len(set(item_ids)):

            raise ValueError(
                "Duplicate purchase order items"
            )

        return self


# ======================================
# 4. STOCK RECEIPT ITEM RESPONSE
# ======================================

class StockReceiptItemResponse(BaseModel):

    id: int

    purchase_order_item_id: int

    product_id: int

    product_name: str

    received_quantity: int


# ======================================
# 5. STOCK RECEIPT RESPONSE
# ======================================

class StockReceiptResponse(BaseModel):

    id: int

    receipt_number: str

    purchase_order_id: int

    order_number: str

    warehouse_id: int

    warehouse_name: str

    received_by: int

    received_at: datetime

    delivery_reference: str | None

    notes: str | None

    items: list[StockReceiptItemResponse]


# ======================================
# 6. PENDING PURCHASE ITEM RESPONSE
# ======================================

class PendingItemResponse(BaseModel):

    purchase_order_item_id: int

    product_id: int

    product_name: str

    ordered_quantity: int

    received_quantity: int

    pending_quantity: int


# ======================================
# 7. STOCK RECEIPT LIST RESPONSE
# ======================================

class StockReceiptListResponse(BaseModel):

    items: list[StockReceiptResponse]

    total: int

    page: int

    page_size: int