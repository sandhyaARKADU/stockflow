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
# 2. BASE WAREHOUSE SCHEMA
# ======================================

class WarehouseBase(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    warehouse_code: str = Field(
        min_length=2,
        max_length=30
    )

    warehouse_name: str = Field(
        min_length=2,
        max_length=150
    )

    manager_name: str | None = Field(
        default=None,
        max_length=100
    )

    email: EmailStr | None = Field(
        default=None,
        max_length=255
    )

    phone: str | None = Field(
        default=None,
        max_length=20
    )

    address: str = Field(
        min_length=5,
        max_length=500
    )

    city: str = Field(
        min_length=2,
        max_length=100
    )

    state: str = Field(
        min_length=2,
        max_length=100
    )

    postal_code: str | None = Field(
        default=None,
        max_length=10
    )


    # ======================================
    # 3. NORMALIZE WAREHOUSE CODE
    # ======================================

    @field_validator(
        "warehouse_code",
        mode="before"
    )
    @classmethod
    def normalize_warehouse_code(cls, value):

        if isinstance(value, str):

            value = value.strip().upper()

            if not re.fullmatch(
                r"[A-Z0-9_-]+",
                value
            ):

                raise ValueError(
                    "Invalid warehouse code"
                )

        return value


    # ======================================
    # 4. NORMALIZE REQUIRED FIELDS
    # ======================================

    @field_validator(
        "warehouse_name",
        "address",
        "city",
        "state",
        mode="before"
    )
    @classmethod
    def normalize_required_fields(cls, value):

        if isinstance(value, str):

            return " ".join(value.split())

        return value


    # ======================================
    # 5. NORMALIZE OPTIONAL FIELDS
    # ======================================

    @field_validator(
        "manager_name",
        "email",
        "phone",
        "postal_code",
        mode="before"
    )
    @classmethod
    def normalize_optional_fields(cls, value):

        if isinstance(value, str):

            return value.strip() or None

        return value


    # ======================================
    # 6. NORMALIZE EMAIL
    # ======================================

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):

        if value is not None:

            return value.lower()

        return None


    # ======================================
    # 7. VALIDATE PHONE NUMBER
    # ======================================

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, value):

        if value is None:

            return None

        if not isinstance(value, str):

            return value

        value = value.strip()

        if not value:

            return None

        value = re.sub(
            r"[\s()-]",
            "",
            value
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
                "Invalid Indian postal code"
            )

        return value


# ======================================
# 9. CREATE WAREHOUSE SCHEMA
# ======================================

class WarehouseCreate(WarehouseBase):

    pass


# ======================================
# 10. UPDATE WAREHOUSE SCHEMA
# ======================================

class WarehouseUpdate(WarehouseBase):

    pass


# ======================================
# 11. WAREHOUSE RESPONSE SCHEMA
# ======================================

class WarehouseResponse(BaseModel):

    id: int

    warehouse_code: str

    warehouse_name: str

    manager_name: str | None

    email: str | None

    phone: str | None

    address: str

    city: str

    state: str

    postal_code: str | None

    is_active: bool

    created_at: datetime

    updated_at: datetime


# ======================================
# 12. PAGINATED RESPONSE SCHEMA
# ======================================

class WarehouseListResponse(BaseModel):

    items: list[WarehouseResponse]

    total: int

    page: int

    page_size: int