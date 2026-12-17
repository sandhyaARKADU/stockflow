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

from warehouses.schemas import (
    WarehouseCreate,
    WarehouseUpdate,
    WarehouseResponse,
    WarehouseListResponse
)

from warehouses.service import (
    create_warehouse,
    get_all_warehouses,
    get_warehouse_by_id,
    update_warehouse,
    activate_warehouse,
    deactivate_warehouse,
    build_warehouse_response,
    WarehouseNotFoundError,
    DuplicateWarehouseError,
    WarehouseDeactivationError
)


# ======================================
# 2. CREATE WAREHOUSE ROUTER
# ======================================

router = APIRouter(
    prefix="/warehouses",
    tags=["Warehouse Management"]
)


# ======================================
# 3. ROLE-BASED AUTHORIZATION
# ======================================

warehouse_read_access = require_roles(
    "ADMIN",
    "MANAGER",
    "SALES_STAFF",
    "WAREHOUSE_STAFF"
)

warehouse_write_access = require_roles(
    "ADMIN",
    "MANAGER"
)


# ======================================
# 4. CREATE WAREHOUSE API
# ======================================

@router.post(
    "",
    response_model=WarehouseResponse,
    status_code=status.HTTP_201_CREATED
)
def create_new_warehouse(
    warehouse_data: WarehouseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        warehouse_write_access
    )
):

    try:

        return create_warehouse(
            db,
            warehouse_data
        )

    except DuplicateWarehouseError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ======================================
# 5. GET ALL WAREHOUSES API
# ======================================

@router.get(
    "",
    response_model=WarehouseListResponse
)
def list_warehouses(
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
        warehouse_read_access
    )
):

    return get_all_warehouses(
        db=db,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size
    )


# ======================================
# 6. GET INDIVIDUAL WAREHOUSE API
# ======================================

@router.get(
    "/{warehouse_id}",
    response_model=WarehouseResponse
)
def retrieve_warehouse(
    warehouse_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        warehouse_read_access
    )
):

    try:

        warehouse = get_warehouse_by_id(
            db,
            warehouse_id
        )

        return build_warehouse_response(
            warehouse
        )

    except WarehouseNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


# ======================================
# 7. UPDATE WAREHOUSE API
# ======================================

@router.put(
    "/{warehouse_id}",
    response_model=WarehouseResponse
)
def update_existing_warehouse(
    warehouse_data: WarehouseUpdate,
    warehouse_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        warehouse_write_access
    )
):

    try:

        return update_warehouse(
            db,
            warehouse_id,
            warehouse_data
        )

    except WarehouseNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except DuplicateWarehouseError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ======================================
# 8. ACTIVATE WAREHOUSE API
# ======================================

@router.patch(
    "/{warehouse_id}/activate",
    response_model=WarehouseResponse
)
def activate_existing_warehouse(
    warehouse_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        warehouse_write_access
    )
):

    try:

        return activate_warehouse(
            db,
            warehouse_id
        )

    except WarehouseNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


# ======================================
# 9. DEACTIVATE WAREHOUSE API
# ======================================

@router.patch(
    "/{warehouse_id}/deactivate",
    response_model=WarehouseResponse
)
def deactivate_existing_warehouse(
    warehouse_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        warehouse_write_access
    )
):

    try:

        return deactivate_warehouse(
            db,
            warehouse_id
        )

    except WarehouseNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except WarehouseDeactivationError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )