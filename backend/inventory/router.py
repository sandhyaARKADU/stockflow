# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Path
)

from sqlalchemy.orm import Session

from core.database import get_db

from models.user import User

from authentication.dependencies import (
    require_roles
)

from inventory.schemas import (
    StockStatus,
    InventoryListResponse,
    AvailabilityResponse,
    InventorySummaryResponse
)

from inventory.service import (
    get_all_inventory,
    get_product_inventory,
    get_warehouse_inventory,
    get_product_availability,
    get_low_stock_inventory,
    get_inventory_summary,
    ProductNotFoundError,
    WarehouseNotFoundError
)


# ======================================
# 2. CREATE INVENTORY ROUTER
# ======================================

router = APIRouter(

    prefix="/inventory",

    tags=["Inventory Management"]

)


# ======================================
# 3. ROLE-BASED AUTHORIZATION
# ======================================

inventory_read_access = require_roles(

    "ADMIN",

    "MANAGER",

    "SALES_STAFF",

    "WAREHOUSE_STAFF"

)


# ======================================
# 4. GET ALL INVENTORY API
# ======================================

@router.get(
    "",
    response_model=InventoryListResponse
)
def list_inventory(

    search: str | None = Query(
        default=None,
        max_length=150
    ),

    product_id: int | None = Query(
        default=None,
        gt=0,
        le=9223372036854775807
    ),

    warehouse_id: int | None = Query(
        default=None,
        gt=0,
        le=9223372036854775807
    ),

    stock_status: StockStatus | None = None,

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
        inventory_read_access
    )

):

    return get_all_inventory(

        db=db,

        search=search,

        product_id=product_id,

        warehouse_id=warehouse_id,

        stock_status=stock_status,

        page=page,

        page_size=page_size

    )


# ======================================
# 5. GET PRODUCT-WISE INVENTORY API
# ======================================

@router.get(
    "/products/{product_id}",
    response_model=InventoryListResponse
)
def list_product_inventory(

    product_id: int = Path(
        gt=0,
        le=9223372036854775807
    ),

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
        inventory_read_access
    )

):

    try:

        return get_product_inventory(

            db,

            product_id,

            page,

            page_size

        )

    except ProductNotFoundError as error:

        raise HTTPException(

            status_code=404,

            detail=str(error)

        )


# ======================================
# 6. GET WAREHOUSE-WISE INVENTORY API
# ======================================

@router.get(
    "/warehouses/{warehouse_id}",
    response_model=InventoryListResponse
)
def list_warehouse_inventory(

    warehouse_id: int = Path(
        gt=0,
        le=9223372036854775807
    ),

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
        inventory_read_access
    )

):

    try:

        return get_warehouse_inventory(

            db,

            warehouse_id,

            page,

            page_size

        )

    except WarehouseNotFoundError as error:

        raise HTTPException(

            status_code=404,

            detail=str(error)

        )


# ======================================
# 7. GET PRODUCT AVAILABILITY API
# ======================================

@router.get(
    "/availability",
    response_model=AvailabilityResponse
)
def check_availability(

    product_id: int = Query(
        gt=0,
        le=9223372036854775807
    ),

    warehouse_id: int = Query(
        gt=0,
        le=9223372036854775807
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        inventory_read_access
    )

):

    try:

        return get_product_availability(

            db,

            product_id,

            warehouse_id

        )

    except (

        ProductNotFoundError,

        WarehouseNotFoundError

    ) as error:

        raise HTTPException(

            status_code=404,

            detail=str(error)

        )


# ======================================
# 8. GET LOW STOCK API
# ======================================

@router.get(
    "/low-stock",
    response_model=InventoryListResponse
)
def list_low_stock(

    warehouse_id: int | None = Query(
        default=None,
        gt=0,
        le=9223372036854775807
    ),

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
        inventory_read_access
    )

):

    return get_low_stock_inventory(

        db,

        warehouse_id,

        page,

        page_size

    )


# ======================================
# 9. GET INVENTORY SUMMARY API
# ======================================

@router.get(
    "/summary",
    response_model=InventorySummaryResponse
)
def retrieve_inventory_summary(

    db: Session = Depends(get_db),

    current_user: User = Depends(
        inventory_read_access
    )

):

    return get_inventory_summary(db)