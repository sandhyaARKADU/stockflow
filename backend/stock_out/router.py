# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Header,
    Query,
    Path
)

from sqlalchemy.orm import Session

from core.database import get_db

from models.user import User

from authentication.dependencies import require_roles

from inventory.service import SalesInventoryError

from sales_orders.schemas import MAX_ID

from sales_orders.service import (
    SalesNotFoundError,
    SalesStatusError
)

from stock_out.schemas import (
    StockDispatchCreate,
    StockDispatchResponse,
    StockDispatchListResponse,
    PendingDispatchItem,
    EligibleOrderListResponse
)

from stock_out.service import (
    create_stock_dispatch,
    get_eligible_orders,
    get_pending_dispatch_items,
    get_all_dispatches,
    get_dispatch_details,
    DispatchValidationError,
    DispatchNotFoundError,
    DuplicateDispatchError
)


# ======================================
# 2. ROUTER CONFIGURATION
# ======================================

router = APIRouter(
    prefix="/stock-out",
    tags=["Stock Out"]
)


# ======================================
# 3. ROLE-BASED ACCESS
# ======================================

stock_out_access = require_roles(
    "ADMIN",
    "MANAGER",
    "WAREHOUSE_STAFF"
)


# ======================================
# 4. CREATE STOCK DISPATCH
# ======================================

@router.post(
    "",
    response_model=StockDispatchResponse,
    status_code=201
)
def dispatch_stock(

    data: StockDispatchCreate,

    idempotency_key: str = Header(

        ...,

        alias="Idempotency-Key",

        min_length=16,

        max_length=64,

        pattern=r"^[A-Za-z0-9_-]+$"

    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(stock_out_access)

):

    try:

        return create_stock_dispatch(

            db,

            data,

            current_user.id,

            idempotency_key

        )

    except SalesNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except (
        SalesStatusError,
        SalesInventoryError,
        DuplicateDispatchError
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except DispatchValidationError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ======================================
# 5. GET ELIGIBLE SALES ORDERS
# ======================================

@router.get(
    "/eligible-orders",
    response_model=EligibleOrderListResponse
)
def list_eligible_orders(

    page: int = Query(1, ge=1, le=1000000),

    page_size: int = Query(20, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(stock_out_access)

):

    return get_eligible_orders(
        db,
        page,
        page_size
    )


# ======================================
# 6. GET PENDING DISPATCH ITEMS
# ======================================

@router.get(
    "/sales-orders/{order_id}/pending-items",
    response_model=list[PendingDispatchItem]
)
def list_pending_items(

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(stock_out_access)

):

    try:

        return get_pending_dispatch_items(
            db,
            order_id
        )

    except SalesNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except SalesStatusError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


# ======================================
# 7. GET ALL STOCK DISPATCHES
# ======================================

@router.get(
    "",
    response_model=StockDispatchListResponse
)
def list_dispatches(

    page: int = Query(1, ge=1, le=1000000),

    page_size: int = Query(20, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(stock_out_access)

):

    return get_all_dispatches(
        db,
        page,
        page_size
    )


# ======================================
# 8. GET DISPATCH DETAILS
# ======================================

@router.get(
    "/{dispatch_id}",
    response_model=StockDispatchResponse
)
def retrieve_dispatch(

    dispatch_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(stock_out_access)

):

    try:

        return get_dispatch_details(
            db,
            dispatch_id
        )

    except DispatchNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )