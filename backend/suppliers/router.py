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

from suppliers.schemas import (
    SupplierCreate,
    SupplierUpdate,
    SupplierResponse,
    SupplierListResponse
)

from suppliers.service import (
    create_supplier,
    get_all_suppliers,
    get_supplier_by_id,
    update_supplier,
    activate_supplier,
    deactivate_supplier,
    build_supplier_response,
    SupplierNotFoundError,
    DuplicateSupplierError
)


# ======================================
# 2. CREATE SUPPLIER ROUTER
# ======================================

router = APIRouter(
    prefix="/suppliers",
    tags=["Supplier Management"]
)


# ======================================
# 3. ROLE-BASED AUTHORIZATION
# ======================================

supplier_access = require_roles(
    "ADMIN",
    "MANAGER"
)


# ======================================
# 4. CREATE SUPPLIER API
# ======================================

@router.post(
    "",
    response_model=SupplierResponse,
    status_code=status.HTTP_201_CREATED
)
def create_new_supplier(
    supplier_data: SupplierCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        supplier_access
    )
):

    try:

        return create_supplier(
            db,
            supplier_data
        )

    except DuplicateSupplierError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ======================================
# 5. GET ALL SUPPLIERS API
# ======================================

@router.get(
    "",
    response_model=SupplierListResponse
)
def list_suppliers(
    search: str | None = Query(
        default=None,
        max_length=150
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
        supplier_access
    )
):

    return get_all_suppliers(
        db=db,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size
    )


# ======================================
# 6. GET SINGLE SUPPLIER API
# ======================================

@router.get(
    "/{supplier_id}",
    response_model=SupplierResponse
)
def retrieve_supplier(
    supplier_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        supplier_access
    )
):

    try:

        supplier = get_supplier_by_id(
            db,
            supplier_id
        )

        return build_supplier_response(
            supplier
        )

    except SupplierNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


# ======================================
# 7. UPDATE SUPPLIER API
# ======================================

@router.put(
    "/{supplier_id}",
    response_model=SupplierResponse
)
def update_existing_supplier(
    supplier_data: SupplierUpdate,
    supplier_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        supplier_access
    )
):

    try:

        return update_supplier(
            db,
            supplier_id,
            supplier_data
        )

    except SupplierNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except DuplicateSupplierError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ======================================
# 8. ACTIVATE SUPPLIER API
# ======================================

@router.patch(
    "/{supplier_id}/activate",
    response_model=SupplierResponse
)
def activate_existing_supplier(
    supplier_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        supplier_access
    )
):

    try:

        return activate_supplier(
            db,
            supplier_id
        )

    except SupplierNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


# ======================================
# 9. DEACTIVATE SUPPLIER API
# ======================================

@router.patch(
    "/{supplier_id}/deactivate",
    response_model=SupplierResponse
)
def deactivate_existing_supplier(
    supplier_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        supplier_access
    )
):

    try:

        return deactivate_supplier(
            db,
            supplier_id
        )

    except SupplierNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )