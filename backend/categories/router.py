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

from authentication.dependencies import (
    require_roles
)

from categories.schemas import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    CategoryListResponse
)

from categories.service import (
    create_category,
    get_all_categories,
    get_category_by_id,
    update_category,
    activate_category,
    deactivate_category,
    build_category_response,
    CategoryNotFoundError,
    DuplicateCategoryError
)


# ======================================
# 2. CREATE CATEGORY ROUTER
# ======================================

router = APIRouter(
    prefix="/categories",
    tags=["Category Management"]
)


# ======================================
# 3. ROLE-BASED AUTHORIZATION
# ======================================

category_read_access = require_roles(
    "ADMIN",
    "MANAGER",
    "SALES_STAFF",
    "WAREHOUSE_STAFF"
)

category_write_access = require_roles(
    "ADMIN",
    "MANAGER"
)

MANAGEMENT_ROLES = {
    "ADMIN",
    "MANAGER"
}


# ======================================
# 4. CREATE CATEGORY API
# ======================================

@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED
)
def create_new_category(
    category_data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        category_write_access
    )
):

    try:

        return create_category(
            db,
            category_data
        )

    except DuplicateCategoryError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ======================================
# 5. GET ALL CATEGORIES API
# ======================================

@router.get(
    "",
    response_model=CategoryListResponse
)
def list_categories(
    search: str | None = Query(
        default=None,
        max_length=100
    ),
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
    current_user: User = Depends(
        category_read_access
    )
):

    # Staff can retrieve active categories only
    if current_user.role.name not in MANAGEMENT_ROLES:

        is_active = True

    return get_all_categories(
        db=db,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size
    )


# ======================================
# 6. GET SINGLE CATEGORY API
# ======================================

@router.get(
    "/{category_id}",
    response_model=CategoryResponse
)
def retrieve_category(
    category_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        category_read_access
    )
):

    try:

        active_only = (
            current_user.role.name
            not in MANAGEMENT_ROLES
        )

        category = get_category_by_id(
            db,
            category_id,
            active_only=active_only
        )

        return build_category_response(
            category
        )

    except CategoryNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


# ======================================
# 7. UPDATE CATEGORY API
# ======================================

@router.put(
    "/{category_id}",
    response_model=CategoryResponse
)
def update_existing_category(
    category_data: CategoryUpdate,
    category_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        category_write_access
    )
):

    try:

        return update_category(
            db,
            category_id,
            category_data
        )

    except CategoryNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except DuplicateCategoryError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ======================================
# 8. ACTIVATE CATEGORY API
# ======================================

@router.patch(
    "/{category_id}/activate",
    response_model=CategoryResponse
)
def activate_existing_category(
    category_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        category_write_access
    )
):

    try:

        return activate_category(
            db,
            category_id
        )

    except CategoryNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


# ======================================
# 9. DEACTIVATE CATEGORY API
# ======================================

@router.patch(
    "/{category_id}/deactivate",
    response_model=CategoryResponse
)
def deactivate_existing_category(
    category_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        category_write_access
    )
):

    try:

        return deactivate_category(
            db,
            category_id
        )

    except CategoryNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )