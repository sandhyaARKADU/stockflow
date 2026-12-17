# ==========================================
# 1. IMPORT REQUIRED MODULES
# ==========================================

from datetime import datetime, timedelta, timezone

import jwt

from jwt.exceptions import InvalidTokenError

from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from pwdlib.hashers.argon2 import Argon2Hasher


# ==========================================
# 2. IMPORT APPLICATION CONFIGURATION
# ==========================================

from core.config import settings


# ==========================================
# 3. INITIALIZE ARGON2 PASSWORD HASHER
# ==========================================

password_hasher = PasswordHash(
    (
        Argon2Hasher(),
    )
)

# Precomputed dummy Argon2 hash used to equalize login latency for unknown emails
DUMMY_PASSWORD_HASH = password_hasher.hash("stockflow-dummy-timing-guard")


# ==========================================
# 4. HASH USER PASSWORD
# ==========================================

def hash_password(password: str) -> str:

    # Convert original password into Argon2 hash
    return password_hasher.hash(password)


# ==========================================
# 5. VERIFY USER PASSWORD
# ==========================================

def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    try:

        # Compare entered password with stored hash
        return password_hasher.verify(
            plain_password,
            hashed_password
        )

    except (UnknownHashError, ValueError):

        # Reject unsupported or invalid password hashes
        return False


# ==========================================
# 6. CREATE JWT ACCESS TOKEN
# ==========================================

def create_access_token(
    user_id: int,
    token_version: int = 1
) -> str:

    # Validate user ID
    if user_id <= 0:
        raise ValueError("Invalid user ID")

    if (
        not isinstance(token_version, int)
        or isinstance(token_version, bool)
        or token_version < 1
    ):
        raise ValueError("Invalid token version")

    # Get current UTC timestamp
    current_time = datetime.now(timezone.utc)

    # Calculate token expiration time
    expire_time = current_time + timedelta(
        minutes=settings.access_token_expire_minutes
    )

    # Define JWT payload
    payload = {
        "sub": str(user_id),
        "iat": current_time,
        "exp": expire_time,
        "type": "access",
        "ver": token_version
    }

    # Generate signed JWT token
    access_token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm
    )

    # Return generated access token
    return access_token


# ==========================================
# 7. DECODE AND VALIDATE JWT ACCESS TOKEN
# ==========================================

def decode_access_token_claims(
    token: str
) -> tuple[int, int] | None:

    try:

        # Verify JWT signature and required claims
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            options={
                "require": [
                    "sub",
                    "iat",
                    "exp",
                    "type",
                    "ver"
                ]
            }
        )

        # Verify token purpose
        if payload.get("type") != "access":
            return None

        # Validate token version claim
        token_version = payload.get("ver")

        if (
            not isinstance(token_version, int)
            or isinstance(token_version, bool)
            or token_version < 1
        ):
            return None

        # Retrieve user ID from subject claim
        subject = payload.get("sub")

        # Validate subject data type
        if not isinstance(subject, str):
            return None

        # Convert subject into integer user ID
        user_id = int(subject)

        # Reject invalid user IDs
        if user_id <= 0:
            return None

        # Return authenticated user ID and token version
        return user_id, token_version

    except (
        InvalidTokenError,
        ValueError,
        TypeError
    ):

        # Reject expired, malformed or invalid tokens
        return None


def decode_access_token(token: str) -> int | None:

    claims = decode_access_token_claims(token)

    return claims[0] if claims is not None else None