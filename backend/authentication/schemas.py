# ==========================================
# 1. IMPORT REQUIRED MODULES
# ==========================================

from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    field_validator,
    model_validator
)


# ==========================================
# 2. DEFINE ALLOWED ROLE NAMES
# ==========================================

RoleName = Literal[
    "ADMIN",
    "MANAGER",
    "SALES_STAFF",
    "WAREHOUSE_STAFF"
]


# ==========================================
# 3. USER REGISTRATION REQUEST SCHEMA
# ==========================================

class RegisterRequest(BaseModel):

    # Reject unexpected request fields
    model_config = ConfigDict(extra="forbid")

    # User full name
    name: str = Field(
        min_length=2,
        max_length=100
    )

    # User email address
    email: EmailStr = Field(max_length=255)

    # User password
    password: str = Field(
        min_length=8,
        max_length=128,
        repr=False
    )

    # Remove unnecessary spaces from name
    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value

    # Normalize email address
    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):

        if isinstance(value, str):
            return value.strip().lower()

        return value

    # Reject passwords containing only whitespace
    @field_validator("password")
    @classmethod
    def validate_password(cls, value):

        if not value.strip():
            raise ValueError(
                "Password cannot contain only whitespace"
            )

        return value


# ==========================================
# 4. USER LOGIN REQUEST SCHEMA
# ==========================================

class LoginRequest(BaseModel):

    # Reject unexpected request fields
    model_config = ConfigDict(extra="forbid")

    # Registered email address
    email: EmailStr = Field(max_length=255)

    # Existing account password
    password: str = Field(
        min_length=1,
        max_length=128,
        repr=False
    )

    # Normalize email address
    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):

        if isinstance(value, str):
            return value.strip().lower()

        return value


# ==========================================
# 5. USER RESPONSE SCHEMA
# ==========================================

class UserResponse(BaseModel):

    # User primary key
    id: int

    # User full name
    name: str

    # User email address
    email: EmailStr

    # Assigned role name
    role: RoleName

    # Account activation status
    is_active: bool

    # Account creation timestamp
    created_at: datetime


# ==========================================
# 6. JWT TOKEN RESPONSE SCHEMA
# ==========================================

class TokenResponse(BaseModel):

    # Generated JWT access token
    access_token: str = Field(repr=False)

    # Authentication token type
    token_type: Literal["bearer"] = "bearer"

    # Token expiration time in seconds
    expires_in: int = Field(gt=0)


# ==========================================
# 7. CHANGE PASSWORD REQUEST SCHEMA
# ==========================================

class ChangePasswordRequest(BaseModel):

    # Reject unexpected request fields
    model_config = ConfigDict(extra="forbid")

    # Current account password
    current_password: str = Field(
        min_length=1,
        max_length=128,
        repr=False
    )

    # New account password
    new_password: str = Field(
        min_length=8,
        max_length=128,
        repr=False
    )

    # Validate new password
    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value):

        if not value.strip():
            raise ValueError(
                "Password cannot contain only whitespace"
            )

        return value

    # Compare current and new passwords
    @model_validator(mode="after")
    def validate_password_change(self):

        if self.current_password == self.new_password:
            raise ValueError(
                "New password must differ from current password"
            )

        return self