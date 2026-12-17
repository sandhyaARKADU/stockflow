# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import timezone

from sqlalchemy import (
    select,
    func,
    or_
)

from sqlalchemy.orm import (
    Session,
    joinedload
)

from sqlalchemy.exc import IntegrityError

from models.user import User
from models.role import Role

from authentication.security import hash_password

from users.schemas import (
    UserCreate,
    UserUpdate,
    UserRoleUpdate,
    UserResponse,
    UserListResponse
)


# ======================================
# 2. CUSTOM BUSINESS EXCEPTIONS
# ======================================

class UserNotFoundError(Exception):
    pass


class DuplicateEmailError(Exception):
    pass


class RoleNotFoundError(Exception):
    pass


class LastAdministratorError(Exception):
    pass


class SelfDeactivationError(Exception):
    pass


class SelfRoleChangeError(Exception):
    pass


# ======================================
# 3. BUILD USER RESPONSE
# ======================================

def build_user_response(
    user: User
) -> UserResponse:

    created_at = user.created_at
    updated_at = user.updated_at

    # Convert database timestamps to UTC
    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    if updated_at.tzinfo is None:

        updated_at = updated_at.replace(
            tzinfo=timezone.utc
        )

    # Return only safe user information
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role.name,
        is_active=user.is_active,
        created_at=created_at,
        updated_at=updated_at
    )


# ======================================
# 4. GET USER BY ID
# ======================================

def get_user_by_id(
    db: Session,
    user_id: int
) -> User:

    statement = (
        select(User)
        .options(joinedload(User.role))
        .where(User.id == user_id)
    )

    user = db.execute(
        statement
    ).scalar_one_or_none()

    if user is None:

        raise UserNotFoundError(
            "User not found"
        )

    return user


# ======================================
# 5. GET USER BY EMAIL
# ======================================

def get_user_by_email(
    db: Session,
    email: str
) -> User | None:

    statement = select(User).where(
        User.email == email.strip().lower()
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 6. GET ROLE BY NAME
# ======================================

def get_role_by_name(
    db: Session,
    role_name: str
) -> Role:

    statement = select(Role).where(
        Role.name == role_name
    )

    role = db.execute(
        statement
    ).scalar_one_or_none()

    if role is None:

        raise RoleNotFoundError(
            "Role not found"
        )

    return role


# ======================================
# 7. GET ALL AVAILABLE ROLES
# ======================================

def get_all_roles(db: Session):

    statement = select(Role).order_by(
        Role.id.asc()
    )

    roles = db.execute(
        statement
    ).scalars().all()

    return roles


# ======================================
# 8. GET ALL USERS
# ======================================

def get_all_users(
    db: Session,
    search: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20
) -> UserListResponse:

    # Build base query
    statement = (
        select(User)
        .join(Role, User.role_id == Role.id)
        .options(joinedload(User.role))
    )

    count_statement = (
        select(func.count(User.id))
        .join(Role, User.role_id == Role.id)
    )

    filters = []

    # Apply name or email search
    if search and search.strip():

        search_value = search.strip()

        filters.append(
            or_(
                User.name.icontains(
                    search_value,
                    autoescape=True
                ),
                User.email.icontains(
                    search_value,
                    autoescape=True
                )
            )
        )

    # Apply role filter
    if role:

        filters.append(
            Role.name == role
        )

    # Apply account status filter
    if is_active is not None:

        filters.append(
            User.is_active == is_active
        )

    # Apply filters to both queries
    if filters:

        statement = statement.where(
            *filters
        )

        count_statement = (
            count_statement.where(*filters)
        )

    # Calculate total matching records
    total = db.execute(
        count_statement
    ).scalar_one()

    # Apply pagination
    offset = (page - 1) * page_size

    statement = (
        statement
        .order_by(User.id.desc())
        .offset(offset)
        .limit(page_size)
    )

    # Retrieve users
    users = db.execute(
        statement
    ).scalars().all()

    # Build safe response objects
    items = [
        build_user_response(user)
        for user in users
    ]

    return UserListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )


# ======================================
# 9. HANDLE DATABASE INTEGRITY ERRORS
# ======================================

def handle_integrity_error(
    db: Session,
    error: IntegrityError
):

    db.rollback()

    error_code = (
        error.orig.args[0]
        if error.orig.args
        else None
    )

    # MySQL duplicate entry error
    if error_code == 1062:

        raise DuplicateEmailError(
            "Email already registered"
        ) from None

    raise error


# ======================================
# 10. CREATE NEW USER
# ======================================

def create_user(
    db: Session,
    user_data: UserCreate
) -> UserResponse:

    try:

        # Check duplicate email
        existing_user = get_user_by_email(
            db,
            user_data.email
        )

        if existing_user is not None:

            raise DuplicateEmailError(
                "Email already registered"
            )

        # Retrieve selected role
        role = get_role_by_name(
            db,
            user_data.role
        )

        # Hash password securely
        hashed_password = hash_password(
            user_data.password
        )

        # Create SQLAlchemy user object
        new_user = User(
            name=user_data.name,
            email=user_data.email,
            hashed_password=hashed_password,
            role=role,
            is_active=user_data.is_active
        )

        # Add user to database
        db.add(new_user)

        # Execute INSERT
        db.flush()

        # Retrieve generated values
        db.refresh(new_user)

        # Build response before commit
        response = build_user_response(
            new_user
        )

        # Save database transaction
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(
            db,
            error
        )

    except Exception:

        db.rollback()

        raise


# ======================================
# 11. UPDATE USER DETAILS
# ======================================

def update_user(
    db: Session,
    user_id: int,
    user_data: UserUpdate
) -> UserResponse:

    try:

        # Lock target user during update
        statement = (
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(
                populate_existing=True
            )
        )

        user = db.execute(
            statement
        ).scalar_one_or_none()

        if user is None:

            raise UserNotFoundError(
                "User not found"
            )

        # Check whether another user owns email
        existing_user = get_user_by_email(
            db,
            user_data.email
        )

        if (
            existing_user is not None
            and existing_user.id != user_id
        ):

            raise DuplicateEmailError(
                "Email already registered"
            )

        # Update user details
        user.name = user_data.name
        user.email = user_data.email

        db.flush()
        db.refresh(user)

        response = build_user_response(user)

        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(
            db,
            error
        )

    except Exception:

        db.rollback()

        raise


# ======================================
# 12. LOCK ADMINISTRATOR ROLE
# ======================================

def lock_administrator_role(
    db: Session
) -> Role:

    # Serialize account-status and role changes
    statement = (
        select(Role)
        .where(Role.name == "ADMIN")
        .with_for_update()
    )

    admin_role = db.execute(
        statement
    ).scalar_one_or_none()

    if admin_role is None:

        raise RoleNotFoundError(
            "Administrator role not found"
        )

    return admin_role


# ======================================
# 13. GET USER WITH DATABASE LOCK
# ======================================

def get_locked_user(
    db: Session,
    user_id: int
) -> User:

    statement = (
        select(User)
        .where(User.id == user_id)
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    user = db.execute(
        statement
    ).scalar_one_or_none()

    if user is None:

        raise UserNotFoundError(
            "User not found"
        )

    return user


# ======================================
# 14. PROTECT LAST ACTIVE ADMINISTRATOR
# ======================================

def protect_last_administrator(
    db: Session,
    user: User,
    admin_role_id: int
):

    # Only active administrators need this check
    if (
        user.role_id != admin_role_id
        or not user.is_active
    ):

        return

    # Lock and retrieve active administrators
    statement = (
        select(User.id)
        .where(
            User.role_id == admin_role_id,
            User.is_active.is_(True)
        )
        .order_by(User.id.asc())
        .with_for_update()
    )

    active_admin_ids = db.execute(
        statement
    ).scalars().all()

    # Prevent removing the last administrator
    if len(active_admin_ids) <= 1:

        raise LastAdministratorError(
            "Cannot remove the last active administrator"
        )


# ======================================
# 15. CHANGE USER ROLE
# ======================================

def update_user_role(
    db: Session,
    user_id: int,
    role_data: UserRoleUpdate,
    current_user_id: int
) -> UserResponse:

    try:

        # Lock administrator role first
        admin_role = lock_administrator_role(db)

        # Retrieve target user with lock
        user = get_locked_user(
            db,
            user_id
        )

        # Retrieve requested role
        new_role = get_role_by_name(
            db,
            role_data.role
        )

        # Prevent administrator changing own role
        if user.id == current_user_id:

            raise SelfRoleChangeError(
                "You cannot change your own role"
            )

        # Return existing response for same role
        if user.role_id == new_role.id:

            response = build_user_response(user)

            db.commit()

            return response

        # Protect the last active administrator
        protect_last_administrator(
            db,
            user,
            admin_role.id
        )

        # Assign new role and invalidate existing tokens so privilege change takes effect cleanly
        user.role = new_role
        user.token_version = (getattr(user, "token_version", 1) or 1) + 1

        db.flush()
        db.refresh(user)

        response = build_user_response(user)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 16. ACTIVATE USER
# ======================================

def activate_user(
    db: Session,
    user_id: int
) -> UserResponse:

    try:

        # Serialize administrator status changes
        lock_administrator_role(db)

        # Retrieve user
        user = get_locked_user(
            db,
            user_id
        )

        # Activate account
        user.is_active = True

        db.flush()
        db.refresh(user)

        response = build_user_response(user)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 17. DEACTIVATE USER
# ======================================

def deactivate_user(
    db: Session,
    user_id: int,
    current_user_id: int
) -> UserResponse:

    try:

        # Lock administrator role
        admin_role = lock_administrator_role(db)

        # Retrieve target user
        user = get_locked_user(
            db,
            user_id
        )

        # Prevent self-deactivation
        if user.id == current_user_id:

            raise SelfDeactivationError(
                "You cannot deactivate your own account"
            )

        # Protect last active administrator
        protect_last_administrator(
            db,
            user,
            admin_role.id
        )

        # Deactivate user account and invalidate previously issued tokens
        user.is_active = False
        user.token_version = (getattr(user, "token_version", 1) or 1) + 1

        db.flush()
        db.refresh(user)

        response = build_user_response(user)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise