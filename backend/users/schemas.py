# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator
)

from authentication.schemas import RoleName


# ======================================
# 2. CREATE USER REQUEST SCHEMA
# ======================================

class UserCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=2,
        max_length=100
    )

    email: EmailStr = Field(max_length=255)

    password: str = Field(
        min_length=8,
        max_length=128,
        repr=False
    )

    role: RoleName

    is_active: bool = True

    # Remove unnecessary spaces from name
    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value):

        if isinstance(value, str):
            return " ".join(value.split())

        return value

    # Trim and normalize email address
    @field_validator("email", mode="before")
    @classmethod
    def trim_email(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):

        return value.lower()

    # Prevent blank passwords
    @field_validator("password")
    @classmethod
    def validate_password(cls, value):

        if not value.strip():
            raise ValueError("Password cannot be blank")

        return value


# ======================================
# 3. UPDATE USER REQUEST SCHEMA
# ======================================

class UserUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        min_length=2,
        max_length=100
    )

    email: EmailStr = Field(max_length=255)

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value):

        if isinstance(value, str):
            return " ".join(value.split())

        return value

    @field_validator("email", mode="before")
    @classmethod
    def trim_email(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):

        return value.lower()


# ======================================
# 4. UPDATE USER ROLE SCHEMA
# ======================================

class UserRoleUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    role: RoleName


# ======================================
# 5. USER RESPONSE SCHEMA
# ======================================

class UserResponse(BaseModel):

    id: int

    name: str

    email: EmailStr

    role: RoleName

    is_active: bool

    created_at: datetime

    updated_at: datetime


# ======================================
# 6. USER LIST RESPONSE SCHEMA
# ======================================

class UserListResponse(BaseModel):

    items: list[UserResponse]

    total: int

    page: int

    page_size: int


# ======================================
# 7. ROLE RESPONSE SCHEMA
# ======================================

class RoleResponse(BaseModel):

    id: int

    name: RoleName

    description: str | None = None

    model_config = ConfigDict(
        from_attributes=True
    )