# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Path,
    status
)

from sqlalchemy.orm import Session

from core.database import get_db

from models.user import User

from authentication.dependencies import require_roles

from authentication.schemas import RoleName

from users.schemas import (
    UserCreate,
    UserUpdate,
    UserRoleUpdate,
    UserResponse,
    UserListResponse,
    RoleResponse
)

from users.service import (
    get_all_users,
    get_user_by_id,
    get_all_roles,
    create_user,
    update_user,
    update_user_role,
    activate_user,
    deactivate_user,
    build_user_response,
    UserNotFoundError,
    DuplicateEmailError,
    RoleNotFoundError,
    LastAdministratorError,
    SelfDeactivationError,
    SelfRoleChangeError
)


# ======================================
# 2. CREATE API ROUTERS
# ======================================

router = APIRouter(
    prefix="/users",
    tags=["User Management"]
)

roles_router = APIRouter(
    prefix="/roles",
    tags=["Roles"]
)


# ======================================
# 3. ADMINISTRATOR AUTHORIZATION
# ======================================

admin_required = require_roles("ADMIN")


# ======================================
# 4. HANDLE BUSINESS EXCEPTIONS
# ======================================

def handle_service_error(error: Exception):

    if isinstance(
        error,
        UserNotFoundError
    ):

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    if isinstance(
        error,
        DuplicateEmailError
    ):

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )

    if isinstance(
        error,
        RoleNotFoundError
    ):

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    if isinstance(
        error,
        (
            LastAdministratorError,
            SelfDeactivationError,
            SelfRoleChangeError
        )
    ):

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )

    # Unexpected exceptions are handled by FastAPI
    raise error


# ======================================
# 5. GET ALL USERS API
# ======================================

@router.get(
    "",
    response_model=UserListResponse
)
def list_users(
    search: str | None = Query(
        default=None,
        max_length=100
    ),
    role: RoleName | None = None,
    is_active: bool | None = None,
    page: int = Query(
        default=1,
        ge=1,
        le=1000000
    ),
    page_size: int = Query(
        default=20,
        ge=1,
        le=100
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):

    return get_all_users(
        db=db,
        search=search,
        role=role,
        is_active=is_active,
        page=page,
        page_size=page_size
    )


# ======================================
# 6. GET SINGLE USER API
# ======================================

@router.get(
    "/{user_id}",
    response_model=UserResponse
)
def retrieve_user(
    user_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):

    try:

        user = get_user_by_id(
            db,
            user_id
        )

        return build_user_response(user)

    except UserNotFoundError as error:

        handle_service_error(error)


# ======================================
# 7. CREATE USER API
# ======================================

@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def create_new_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):

    try:

        return create_user(
            db,
            user_data
        )

    except (
        DuplicateEmailError,
        RoleNotFoundError
    ) as error:

        handle_service_error(error)


# ======================================
# 8. UPDATE USER API
# ======================================

@router.put(
    "/{user_id}",
    response_model=UserResponse
)
def update_existing_user(
    user_data: UserUpdate,
    user_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):

    try:

        return update_user(
            db,
            user_id,
            user_data
        )

    except (
        UserNotFoundError,
        DuplicateEmailError
    ) as error:

        handle_service_error(error)


# ======================================
# 9. CHANGE USER ROLE API
# ======================================

@router.patch(
    "/{user_id}/role",
    response_model=UserResponse
)
def change_user_role(
    role_data: UserRoleUpdate,
    user_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):

    try:

        return update_user_role(
            db=db,
            user_id=user_id,
            role_data=role_data,
            current_user_id=current_user.id
        )

    except (
        UserNotFoundError,
        RoleNotFoundError,
        LastAdministratorError,
        SelfRoleChangeError
    ) as error:

        handle_service_error(error)


# ======================================
# 10. ACTIVATE USER API
# ======================================

@router.patch(
    "/{user_id}/activate",
    response_model=UserResponse
)
def activate_existing_user(
    user_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):

    try:

        return activate_user(
            db,
            user_id
        )

    except (
        UserNotFoundError,
        RoleNotFoundError
    ) as error:

        handle_service_error(error)


# ======================================
# 11. DEACTIVATE USER API
# ======================================

@router.patch(
    "/{user_id}/deactivate",
    response_model=UserResponse
)
def deactivate_existing_user(
    user_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):

    try:

        return deactivate_user(
            db=db,
            user_id=user_id,
            current_user_id=current_user.id
        )

    except (
        UserNotFoundError,
        RoleNotFoundError,
        LastAdministratorError,
        SelfDeactivationError
    ) as error:

        handle_service_error(error)


# ======================================
# 12. GET ALL ROLES API
# ======================================

@roles_router.get(
    "",
    response_model=list[RoleResponse]
)
def list_roles(
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_required)
):

    return get_all_roles(db)