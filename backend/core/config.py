
# ==========================================
# 1. IMPORT REQUIRED MODULES
# ==========================================

import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr


# ==========================================
# 2. DEFINE BASE DIRECTORY
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ==========================================
# 3. DEFINE ENVIRONMENT FILE PATH
# ==========================================

ENV_FILE = BASE_DIR / ".env"


# ==========================================
# 4. LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv(
    dotenv_path=ENV_FILE,
    override=False
)


# ==========================================
# 5. REQUIRED ENVIRONMENT VARIABLE FUNCTION
# ==========================================

def get_required_env(key: str) -> str:

    value = os.getenv(key)

    if value is None or not value.strip():
        raise ValueError(
            f"Missing required environment variable: {key}"
        )

    if value.startswith(("REPLACE_WITH_", "YOUR_")):
        raise ValueError(
            f"Placeholder value is not allowed: {key}"
        )

    return value


# ==========================================
# 6. APPLICATION SETTINGS CLASS
# ==========================================

class Settings(BaseModel):

    # Application configuration
    app_name: str
    app_version: str
    app_env: str
    debug: bool

    # MySQL database configuration
    db_host: str
    db_port: int = Field(ge=1, le=65535)
    db_name: str
    db_user: str
    db_password: SecretStr

    # JWT authentication configuration
    jwt_secret_key: SecretStr
    jwt_algorithm: str
    access_token_expire_minutes: int = Field(gt=0)

    # Frontend CORS configuration
    frontend_origin: str

    # Business calendar timezone for local business dates (timestamps remain UTC)
    business_timezone: str = "Asia/Kolkata"


# ==========================================
# 7. CREATE APPLICATION SETTINGS OBJECT
# ==========================================

settings = Settings(

    # Application settings
    app_name=get_required_env("APP_NAME"),
    app_version=get_required_env("APP_VERSION"),
    app_env=get_required_env("APP_ENV"),
    debug=get_required_env("DEBUG"),

    # Database settings
    db_host=get_required_env("DB_HOST"),
    db_port=get_required_env("DB_PORT"),
    db_name=get_required_env("DB_NAME"),
    db_user=get_required_env("DB_USER"),
    db_password=get_required_env("DB_PASSWORD"),

    # JWT settings
    jwt_secret_key=get_required_env("JWT_SECRET_KEY"),
    jwt_algorithm=get_required_env("JWT_ALGORITHM"),

    access_token_expire_minutes=get_required_env(
        "ACCESS_TOKEN_EXPIRE_MINUTES"
    ),

    # Frontend settings
    frontend_origin=get_required_env("FRONTEND_ORIGIN"),

    # Optional business calendar timezone (defaults to Asia/Kolkata for IST alignment)
    business_timezone=(
        os.getenv("BUSINESS_TIMEZONE", "Asia/Kolkata").strip()
        or "Asia/Kolkata"
    )
)


# ==========================================
# 8. VALIDATE SECURITY CONFIGURATION
# ==========================================

if settings.jwt_algorithm != "HS256":
    raise ValueError("Unsupported JWT algorithm")


if len(settings.jwt_secret_key.get_secret_value()) < 32:
    raise ValueError("JWT secret key is too short")


try:
    ZoneInfo(settings.business_timezone)
except ZoneInfoNotFoundError as exc:
    raise ValueError(
        f"Invalid BUSINESS_TIMEZONE: {settings.business_timezone}"
    ) from exc


def get_business_today() -> date:
    """Return today's calendar date in the configured business timezone."""

    return datetime.now(ZoneInfo(settings.business_timezone)).date()
