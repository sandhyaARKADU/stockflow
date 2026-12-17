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
    field_validator
)

from billing.schemas import MAX_ID
from core.config import get_business_today


# ======================================
# 2. PAYMENT METHODS
# ======================================

PaymentMethod = Literal[
    "CASH",
    "CARD",
    "UPI",
    "BANK_TRANSFER"
]


# ======================================
# 3. PAYMENT CREATE REQUEST
# ======================================

class PaymentCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    invoice_id: int = Field(
        gt=0,
        le=MAX_ID
    )

    amount: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=2
    )

    payment_method: PaymentMethod

    payment_date: date

    transaction_reference: str | None = Field(
        default=None,
        max_length=100
    )

    notes: str | None = Field(
        default=None,
        max_length=500
    )

    @field_validator("payment_date")
    @classmethod
    def validate_payment_date(cls, value):

        if value > get_business_today():

            raise ValueError(
                "Payment date cannot be in the future"
            )

        return value

    @field_validator(
        "transaction_reference",
        "notes",
        mode="before"
    )
    @classmethod
    def normalize_optional_fields(cls, value):

        if isinstance(value, str):

            return value.strip() or None

        return value


# ======================================
# 4. PAYMENT RESPONSE
# ======================================

class PaymentResponse(BaseModel):

    id: int

    payment_number: str

    invoice_id: int

    invoice_number: str

    amount: Decimal

    payment_method: PaymentMethod

    payment_date: date

    transaction_reference: str | None

    notes: str | None

    received_by: int

    created_at: datetime


# ======================================
# 5. PAYMENT LIST RESPONSE
# ======================================

class PaymentListResponse(BaseModel):

    items: list[PaymentResponse]

    total: int

    page: int

    page_size: int