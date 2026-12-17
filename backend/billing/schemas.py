# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# ======================================
# 2. CONSTANTS
# ======================================

MAX_ID = 9223372036854775807

PaymentStatus = Literal[
    "UNPAID",
    "PARTIALLY_PAID",
    "PAID"
]


# ======================================
# 3. INVOICE CREATE REQUEST
# ======================================

class InvoiceCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    sales_order_id: int = Field(
        gt=0,
        le=MAX_ID
    )


# ======================================
# 4. INVOICE ITEM RESPONSE
# ======================================

class InvoiceItemResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int

    product_id: int

    product_name: str

    sku: str

    quantity: int

    unit_price: Decimal

    line_total: Decimal


# ======================================
# 5. INVOICE BALANCE RESPONSE
# ======================================

class InvoiceBalanceResponse(BaseModel):

    invoice_id: int

    total_amount: Decimal

    paid_amount: Decimal

    outstanding_balance: Decimal

    payment_status: PaymentStatus


# ======================================
# 6. INVOICE RESPONSE
# ======================================

class InvoiceResponse(BaseModel):

    id: int

    invoice_number: str

    sales_order_id: int

    order_number: str

    customer_id: int

    customer_name: str

    total_amount: Decimal

    paid_amount: Decimal

    outstanding_balance: Decimal

    payment_status: PaymentStatus

    created_by: int

    created_at: datetime

    items: list[InvoiceItemResponse]


# ======================================
# 7. INVOICE LIST RESPONSE
# ======================================

class InvoiceListResponse(BaseModel):

    items: list[InvoiceResponse]

    total: int

    page: int

    page_size: int


# ======================================
# 8. ELIGIBLE SALES ORDER RESPONSE
# ======================================

class EligibleInvoiceOrder(BaseModel):

    id: int

    order_number: str

    customer_name: str

    total_amount: Decimal


class EligibleInvoiceOrderList(BaseModel):

    items: list[EligibleInvoiceOrder]

    total: int

    page: int

    page_size: int