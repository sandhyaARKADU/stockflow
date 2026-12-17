# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)


# ======================================
# 2. BASE CATEGORY SCHEMA
# ======================================

class CategoryBase(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    name: str = Field(
        min_length=2,
        max_length=100
    )

    description: str | None = Field(
        default=None,
        max_length=255
    )

    # Normalize category name
    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value):

        if isinstance(value, str):

            return " ".join(value.split())

        return value

    # Normalize optional description
    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, value):

        if isinstance(value, str):

            return value.strip() or None

        return value


# ======================================
# 3. CREATE CATEGORY REQUEST
# ======================================

class CategoryCreate(CategoryBase):

    pass


# ======================================
# 4. UPDATE CATEGORY REQUEST
# ======================================

class CategoryUpdate(CategoryBase):

    pass


# ======================================
# 5. CATEGORY RESPONSE SCHEMA
# ======================================

class CategoryResponse(BaseModel):

    id: int

    name: str

    description: str | None

    is_active: bool

    created_at: datetime

    updated_at: datetime


# ======================================
# 6. PAGINATED CATEGORY RESPONSE
# ======================================

class CategoryListResponse(BaseModel):

    items: list[CategoryResponse]

    total: int

    page: int

    page_size: int