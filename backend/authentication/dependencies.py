# ==========================================
# 1. IMPORT FASTAPI COMPONENTS
# ==========================================

from fastapi import (
    Depends,
    HTTPException,
    status
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)


# ==========================================
# 2. IMPORT SQLALCHEMY SESSION
# ==========================================

from sqlalchemy.orm import Session


# ==========================================
# 3. IMPORT DATABASE DEPENDENCY
# ==========================================

from core.database import get_db


# ==========================================
# 4. IMPORT USER MODEL
# ==========================================

from models.user import User


# ==========================================
# 5. IMPORT AUTHENTICATION COMPONENTS
# ==========================================

from authentication.security import decode_access_token_claims

from authentication.service import get_user_by_id

from authentication.schemas import RoleName


# ==========================================
# 6. INITIALIZE BEARER AUTHENTICATION
# ==========================================

bearer_scheme = HTTPBearer(
    auto_error=False
)


# ==========================================
# 7. DEFINE SUPPORTED APPLICATION ROLES
# ==========================================

ALLOWED_ROLES = frozenset({
    "ADMIN",
    "MANAGER",
    "SALES_STAFF",
    "WAREHOUSE_STAFF"
})


# ==========================================
# 8. CREATE UNAUTHORIZED EXCEPTION
# ==========================================

def unauthorized_exception() -> HTTPException:

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={
            "WWW-Authenticate": "Bearer"
        }
    )


# ==========================================
# 9. GET CURRENT AUTHENTICATED USER
# ==========================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db)
) -> User:

    # Reject requests without authentication credentials
    if credentials is None:
        raise unauthorized_exception()

    # Verify authentication scheme
    if credentials.scheme.lower() != "bearer":
        raise unauthorized_exception()

    # Extract JWT access token
    token = credentials.credentials

    # Decode and validate JWT token claims including token version
    claims = decode_access_token_claims(token)

    # Reject invalid, expired, or legacy versionless tokens
    if claims is None:
        raise unauthorized_exception()

    user_id, token_version = claims

    # Reject IDs outside MySQL signed BIGINT range
    if not 1 <= user_id <= 9223372036854775807:
        raise unauthorized_exception()

    # Retrieve actual user from MySQL database
    user = get_user_by_id(
        db,
        user_id
    )

    # Reject users that do not exist
    if user is None:
        raise unauthorized_exception()

    # Reject tokens invalidated by password change, role update, or deactivation
    current_token_version = getattr(user, "token_version", 1)

    if (
        not isinstance(current_token_version, int)
        or isinstance(current_token_version, bool)
        or current_token_version != token_version
    ):
        raise unauthorized_exception()

    # Reject inactive user accounts
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )

    # Verify user has a supported role
    if (
        user.role is None
        or user.role.name not in ALLOWED_ROLES
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid user role"
        )

    # Return authenticated and active user
    return user


# ==========================================
# 10. ROLE-BASED ACCESS CONTROL
# ==========================================

def require_roles(*allowed_roles: RoleName):

    # Reject empty role configuration
    if not allowed_roles:
        raise ValueError(
            "At least one role must be specified"
        )

    # Validate configured role names
    if not set(allowed_roles).issubset(ALLOWED_ROLES):
        raise ValueError(
            "Unsupported role configuration"
        )

    # Store allowed roles
    permitted_roles = frozenset(allowed_roles)

    # Define role verification dependency
    def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:

        # Retrieve current user's role
        user_role = current_user.role.name

        # Verify user has permission
        if user_role not in permitted_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )

        # Return authorized user
        return current_user

    # Return dependency function
    return role_checker