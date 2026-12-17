# ==========================================
# 1. IMPORT REQUIRED MODULES
# ==========================================

from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError


# ==========================================
# 2. IMPORT DATABASE MODELS
# ==========================================

from models.user import User
from models.role import Role


# ==========================================
# 3. IMPORT AUTHENTICATION SCHEMAS
# ==========================================

from authentication.schemas import (
    RegisterRequest,
    LoginRequest,
    ChangePasswordRequest,
    UserResponse
)


# ==========================================
# 4. IMPORT SECURITY FUNCTIONS
# ==========================================

from authentication.security import (
    DUMMY_PASSWORD_HASH,
    hash_password,
    verify_password
)


# ==========================================
# 5. DEFINE DEFAULT REGISTRATION ROLE
# ==========================================

DEFAULT_REGISTRATION_ROLE = "SALES_STAFF"


# ==========================================
# 6. DEFINE SERVICE EXCEPTIONS
# ==========================================

class DuplicateEmailError(Exception):
    pass


class DefaultRoleNotFoundError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InactiveAccountError(Exception):
    pass


class InvalidCurrentPasswordError(Exception):
    pass


# ==========================================
# 7. GET USER BY EMAIL
# ==========================================

def get_user_by_email(
    db: Session,
    email: str
) -> User | None:

    # Normalize email address
    normalized_email = email.strip().lower()

    # Build SELECT query
    statement = (
        select(User)
        .options(joinedload(User.role))
        .where(User.email == normalized_email)
    )

    # Execute query and retrieve user
    return db.execute(
        statement
    ).scalar_one_or_none()


# ==========================================
# 8. GET USER BY ID
# ==========================================

def get_user_by_id(
    db: Session,
    user_id: int
) -> User | None:

    # Build SELECT query
    statement = (
        select(User)
        .options(joinedload(User.role))
        .where(User.id == user_id)
    )

    # Execute query and retrieve user
    return db.execute(
        statement
    ).scalar_one_or_none()


# ==========================================
# 9. GET ROLE BY NAME
# ==========================================

def get_role_by_name(
    db: Session,
    role_name: str
) -> Role | None:

    # Build role lookup query
    statement = select(Role).where(
        Role.name == role_name
    )

    # Retrieve matching role
    return db.execute(
        statement
    ).scalar_one_or_none()


# ==========================================
# 10. REGISTER NEW USER
# ==========================================

def register_user(
    db: Session,
    user_data: RegisterRequest
) -> User:

    try:

        # Check whether email already exists
        existing_user = get_user_by_email(
            db,
            user_data.email
        )

        if existing_user is not None:
            raise DuplicateEmailError(
                "Email already registered"
            )

        # Retrieve default registration role
        default_role = get_role_by_name(
            db,
            DEFAULT_REGISTRATION_ROLE
        )

        if default_role is None:
            raise DefaultRoleNotFoundError(
                "Default registration role is unavailable"
            )

        # Hash original password
        hashed_password = hash_password(
            user_data.password
        )

        # Create new User ORM object
        new_user = User(
            name=user_data.name,
            email=user_data.email,
            hashed_password=hashed_password,
            role=default_role,
            is_active=False
        )

        # Add user to database session
        db.add(new_user)

        # Execute INSERT and validate constraints
        db.flush()

        # Refresh database-generated values
        db.refresh(new_user)

        # Save transaction permanently
        db.commit()

        # Return created user
        return new_user

    except IntegrityError as exc:

        # Roll back failed transaction
        db.rollback()

        # MySQL error 1062 means duplicate entry
        error_code = (
            exc.orig.args[0]
            if exc.orig.args
            else None
        )

        if error_code == 1062:
            raise DuplicateEmailError(
                "Email already registered"
            ) from None

        raise

    except Exception:

        # Roll back any failed registration
        db.rollback()

        raise


# ==========================================
# 11. AUTHENTICATE USER
# ==========================================

def authenticate_user(
    db: Session,
    login_data: LoginRequest
) -> User:

    # Retrieve user by email
    user = get_user_by_email(
        db,
        login_data.email
    )

    # Equalize Argon2 verification latency when account does not exist
    if user is None:
        verify_password(
            login_data.password,
            DUMMY_PASSWORD_HASH
        )
        raise InvalidCredentialsError(
            "Invalid email or password"
        )

    # Verify entered password
    password_is_valid = verify_password(
        login_data.password,
        user.hashed_password
    )

    # Reject incorrect password
    if not password_is_valid:
        raise InvalidCredentialsError(
            "Invalid email or password"
        )

    # Reject inactive accounts
    if not user.is_active:
        raise InactiveAccountError(
            "Account is inactive"
        )

    # Return authenticated user
    return user


# ==========================================
# 12. CHANGE USER PASSWORD
# ==========================================

def change_password(
    db: Session,
    user_id: int,
    password_data: ChangePasswordRequest
) -> None:

    try:

        # Retrieve and lock the user record
        statement = (
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        user = db.execute(
            statement
        ).scalar_one_or_none()

        # Verify user exists and is active
        if user is None or not user.is_active:
            raise InactiveAccountError(
                "Account is unavailable"
            )

        # Verify current password
        if not verify_password(
            password_data.current_password,
            user.hashed_password
        ):
            raise InvalidCurrentPasswordError(
                "Current password is incorrect"
            )

        # Generate new password hash and invalidate prior tokens atomically
        user.hashed_password = hash_password(
            password_data.new_password
        )

        current_version = getattr(user, "token_version", 1) or 1
        user.token_version = current_version + 1

        # Save updated password
        db.commit()

    except Exception:

        # Roll back failed password update
        db.rollback()

        raise


# ==========================================
# 13. BUILD SAFE USER RESPONSE
# ==========================================

def build_user_response(
    user: User
) -> UserResponse:

    # MySQL DATETIME stores a timezone-naive value
    # Our database timestamps represent UTC
    created_at = user.created_at

    if created_at.tzinfo is None:
        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    # Return only permitted response fields
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role.name,
        is_active=user.is_active,
        created_at=created_at
    )