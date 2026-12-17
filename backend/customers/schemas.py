# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import re

from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator
)


# ======================================
# 2. CUSTOMER TYPE
# ======================================

CustomerType = Literal[
    "INDIVIDUAL",
    "BUSINESS"
]


# ======================================
# 3. BASE CUSTOMER SCHEMA
# ======================================

class CustomerBase(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    customer_name: str = Field(
        min_length=2,
        max_length=150
    )

    customer_type: CustomerType = "INDIVIDUAL"

    contact_person: str | None = Field(
        default=None,
        max_length=100
    )

    email: EmailStr | None = Field(
        default=None,
        max_length=255
    )

    phone: str = Field(
        min_length=7,
        max_length=20
    )

    gstin: str | None = Field(
        default=None,
        min_length=15,
        max_length=15
    )

    billing_address: str | None = Field(
        default=None,
        max_length=500
    )

    city: str | None = Field(
        default=None,
        max_length=100
    )

    state: str | None = Field(
        default=None,
        max_length=100
    )

    postal_code: str | None = Field(
        default=None,
        max_length=10
    )


    # ======================================
    # 4. NORMALIZE CUSTOMER NAME
    # ======================================

    @field_validator(
        "customer_name",
        mode="before"
    )
    @classmethod
    def normalize_customer_name(cls, value):

        if isinstance(value, str):

            return " ".join(value.split())

        return value


    # ======================================
    # 5. NORMALIZE CUSTOMER TYPE
    # ======================================

    @field_validator(
        "customer_type",
        mode="before"
    )
    @classmethod
    def normalize_customer_type(cls, value):

        if isinstance(value, str):

            return value.strip().upper()

        return value


    # ======================================
    # 6. NORMALIZE OPTIONAL FIELDS
    # ======================================

    @field_validator(
        "contact_person",
        "email",
        "gstin",
        "billing_address",
        "city",
        "state",
        "postal_code",
        mode="before"
    )
    @classmethod
    def normalize_optional_fields(cls, value):

        if isinstance(value, str):

            return value.strip() or None

        return value


    # ======================================
    # 7. NORMALIZE EMAIL
    # ======================================

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):

        if value is not None:

            return value.lower()

        return None


    # ======================================
    # 8. VALIDATE PHONE NUMBER
    # ======================================

    @field_validator(
        "phone",
        mode="before"
    )
    @classmethod
    def validate_phone(cls, value):

        if not isinstance(value, str):

            return value

        value = re.sub(
            r"[\s()-]",
            "",
            value.strip()
        )

        if not re.fullmatch(
            r"\+?[0-9]{7,15}",
            value
        ):

            raise ValueError(
                "Invalid phone number"
            )

        return value


    # ======================================
    # 9. VALIDATE GSTIN FORMAT
    # ======================================

    @field_validator("gstin")
    @classmethod
    def validate_gstin(cls, value):

        if value is None:

            return None

        value = value.upper()

        pattern = (
            r"[0-9]{2}"
            r"[A-Z]{5}"
            r"[0-9]{4}"
            r"[A-Z]"
            r"[1-9A-Z]"
            r"Z"
            r"[0-9A-Z]"
        )

        if not re.fullmatch(pattern, value):

            raise ValueError(
                "Invalid GSTIN format"
            )

        return value


    # ======================================
    # 10. VALIDATE POSTAL CODE
    # ======================================

    @field_validator("postal_code")
    @classmethod
    def validate_postal_code(cls, value):

        if value is None:

            return None

        if not re.fullmatch(
            r"[1-9][0-9]{5}",
            value
        ):

            raise ValueError(
                "Invalid Indian postal code"
            )

        return value


# ======================================
# 11. CREATE CUSTOMER SCHEMA
# ======================================

class CustomerCreate(CustomerBase):

    pass


# ======================================
# 12. UPDATE CUSTOMER SCHEMA
# ======================================

class CustomerUpdate(CustomerBase):

    pass


# ======================================
# 13. CUSTOMER RESPONSE SCHEMA
# ======================================

class CustomerResponse(BaseModel):

    id: int

    customer_name: str

    customer_type: CustomerType

    contact_person: str | None

    email: str | None

    phone: str

    gstin: str | None

    billing_address: str | None

    city: str | None

    state: str | None

    postal_code: str | None

    is_active: bool

    created_at: datetime

    updated_at: datetime


# ======================================
# 14. PAGINATED CUSTOMER RESPONSE
# ======================================

class CustomerListResponse(BaseModel):

    items: list[CustomerResponse]

    total: int

    page: int

    page_size: int