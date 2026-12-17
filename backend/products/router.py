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

from products.schemas import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListResponse
)

from products.service import (
    create_product,
    get_all_products,
    get_product_by_id,
    update_product,
    activate_product,
    deactivate_product,
    build_product_response,
    ProductNotFoundError,
    DuplicateProductError,
    InvalidCategoryError,
    InvalidSupplierError,
    ProductDeactivationError
)


# ======================================
# 2. CREATE PRODUCT ROUTER
# ======================================

router = APIRouter(

    prefix="/products",

    tags=["Product Management"]

)


# ======================================
# 3. ROLE-BASED AUTHORIZATION
# ======================================

product_read_access = require_roles(

    "ADMIN",

    "MANAGER",

    "SALES_STAFF",

    "WAREHOUSE_STAFF"

)

product_write_access = require_roles(

    "ADMIN",

    "MANAGER"

)


# ======================================
# 4. PURCHASE PRICE PERMISSION
# ======================================

def can_view_purchase_price(
    current_user: User
) -> bool:

    return current_user.role.name in (

        "ADMIN",

        "MANAGER"

    )


# ======================================
# 5. CREATE PRODUCT API
# ======================================

@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED
)
def create_new_product(

    product_data: ProductCreate,

    db: Session = Depends(get_db),

    current_user: User = Depends(
        product_write_access
    )

):

    try:

        return create_product(
            db,
            product_data
        )

    except DuplicateProductError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except (
        InvalidCategoryError,
        InvalidSupplierError
    ) as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ======================================
# 6. GET ALL PRODUCTS API
# ======================================

@router.get(
    "",
    response_model=ProductListResponse
)
def list_products(

    search: str | None = Query(
        default=None,
        max_length=150
    ),

    category_id: int | None = Query(
        default=None,
        gt=0,
        le=9223372036854775807
    ),

    supplier_id: int | None = Query(
        default=None,
        gt=0,
        le=9223372036854775807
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
        product_read_access
    )

):

    return get_all_products(

        db=db,

        search=search,

        category_id=category_id,

        supplier_id=supplier_id,

        is_active=is_active,

        page=page,

        page_size=page_size,

        include_purchase_price=(
            can_view_purchase_price(current_user)
        )

    )


# ======================================
# 7. GET INDIVIDUAL PRODUCT API
# ======================================

@router.get(
    "/{product_id}",
    response_model=ProductResponse
)
def retrieve_product(

    product_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        product_read_access
    )

):

    try:

        product = get_product_by_id(
            db,
            product_id
        )

        return build_product_response(

            product,

            include_purchase_price=(
                can_view_purchase_price(current_user)
            )

        )

    except ProductNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# ======================================
# 8. UPDATE PRODUCT API
# ======================================

@router.put(
    "/{product_id}",
    response_model=ProductResponse
)
def update_existing_product(

    product_data: ProductUpdate,

    product_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        product_write_access
    )

):

    try:

        return update_product(

            db,

            product_id,

            product_data

        )

    except ProductNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except DuplicateProductError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except (
        InvalidCategoryError,
        InvalidSupplierError
    ) as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ======================================
# 9. ACTIVATE PRODUCT API
# ======================================

@router.patch(
    "/{product_id}/activate",
    response_model=ProductResponse
)
def activate_existing_product(

    product_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        product_write_access
    )

):

    try:

        return activate_product(
            db,
            product_id
        )

    except ProductNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except (
        InvalidCategoryError,
        InvalidSupplierError
    ) as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ======================================
# 10. DEACTIVATE PRODUCT API
# ======================================

@router.patch(
    "/{product_id}/deactivate",
    response_model=ProductResponse
)
def deactivate_existing_product(

    product_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        product_write_access
    )

):

    try:

        return deactivate_product(
            db,
            product_id
        )

    except ProductNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ProductDeactivationError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )