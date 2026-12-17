# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import re

from datetime import datetime

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator
)


# ======================================
# 2. BASE SUPPLIER SCHEMA
# ======================================

class SupplierBase(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    company_name: str = Field(
        min_length=2,
        max_length=150
    )

    contact_person: str = Field(
        min_length=2,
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

    address: str | None = Field(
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
    # 3. NORMALIZE REQUIRED TEXT FIELDS
    # ======================================

    @field_validator(
        "company_name",
        "contact_person",
        mode="before"
    )
    @classmethod
    def normalize_required_text(cls, value):

        if isinstance(value, str):

            return " ".join(value.split())

        return value


    # ======================================
    # 4. NORMALIZE OPTIONAL FIELDS
    # ======================================

    @field_validator(
        "email",
        "gstin",
        "address",
        "city",
        "state",
        "postal_code",
        mode="before"
    )
    @classmethod
    def normalize_optional_text(cls, value):

        if isinstance(value, str):

            return value.strip() or None

        return value


    # ======================================
    # 5. VALIDATE EMAIL
    # ======================================

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):

        if value is not None:

            return value.lower()

        return value


    # ======================================
    # 6. VALIDATE PHONE NUMBER
    # ======================================

    @field_validator("phone", mode="before")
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
    # 7. VALIDATE GSTIN FORMAT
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
    # 8. VALIDATE POSTAL CODE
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
                "Postal code must be a valid 6-digit Indian PIN format"
            )

        return value


# ======================================
# 9. CREATE SUPPLIER REQUEST
# ======================================

class SupplierCreate(SupplierBase):

    pass


# ======================================
# 10. UPDATE SUPPLIER REQUEST
# ======================================

class SupplierUpdate(SupplierBase):

    pass


# ======================================
# 11. SUPPLIER RESPONSE
# ======================================

class SupplierResponse(BaseModel):

    id: int

    company_name: str

    contact_person: str

    email: str | None

    phone: str

    gstin: str | None

    address: str | None

    city: str | None

    state: str | None

    postal_code: str | None

    is_active: bool

    created_at: datetime

    updated_at: datetime


# ======================================
# 12. PAGINATED SUPPLIER RESPONSE
# ======================================

class SupplierListResponse(BaseModel):

    items: list[SupplierResponse]

    total: int

    page: int

    page_size: int