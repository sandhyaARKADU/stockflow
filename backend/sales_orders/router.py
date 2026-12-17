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

from authentication.dependencies import require_roles

from inventory.service import SalesInventoryError

from sales_orders.schemas import (
    SalesOrderCreate,
    SalesOrderUpdate,
    SalesOrderResponse,
    SalesOrderListResponse,
    SalesStatus,
    MAX_ID
)

from sales_orders.service import (
    create_sales_order,
    get_all_sales_orders,
    get_sales_details,
    update_sales_order,
    confirm_sales_order,
    cancel_sales_order,
    SalesNotFoundError,
    SalesValidationError,
    SalesStatusError
)


# ======================================
# 2. ROUTER CONFIGURATION
# ======================================

router = APIRouter(
    prefix="/sales-orders",
    tags=["Sales Orders"]
)


# ======================================
# 3. ROLE-BASED ACCESS
# ======================================

sales_access = require_roles(
    "ADMIN",
    "MANAGER",
    "SALES_STAFF"
)


# ======================================
# 4. HANDLE BUSINESS ERRORS
# ======================================

def handle_sales_error(error):

    if isinstance(error, SalesNotFoundError):

        status_code = 404

    elif isinstance(
        error,
        (SalesStatusError, SalesInventoryError)
    ):

        status_code = 409

    else:

        status_code = 400

    raise HTTPException(
        status_code=status_code,
        detail=str(error)
    )


SALES_ERRORS = (
    SalesNotFoundError,
    SalesValidationError,
    SalesStatusError,
    SalesInventoryError
)


# ======================================
# 5. CREATE SALES ORDER
# ======================================

@router.post(
    "",
    response_model=SalesOrderResponse,
    status_code=201
)
def create_new_sales_order(

    data: SalesOrderCreate,

    db: Session = Depends(get_db),

    current_user: User = Depends(sales_access)

):

    try:

        return create_sales_order(
            db,
            data,
            current_user.id
        )

    except SALES_ERRORS as error:

        handle_sales_error(error)


# ======================================
# 6. GET ALL SALES ORDERS
# ======================================

@router.get(
    "",
    response_model=SalesOrderListResponse
)
def list_sales_orders(

    status: SalesStatus | None = None,

    page: int = Query(1, ge=1, le=1000000),

    page_size: int = Query(20, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(sales_access)

):

    return get_all_sales_orders(
        db,
        status,
        page,
        page_size
    )


# ======================================
# 7. GET SALES ORDER DETAILS
# ======================================

@router.get(
    "/{order_id}",
    response_model=SalesOrderResponse
)
def retrieve_sales_order(

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(sales_access)

):

    try:

        return get_sales_details(
            db,
            order_id
        )

    except SALES_ERRORS as error:

        handle_sales_error(error)


# ======================================
# 8. UPDATE SALES ORDER
# ======================================

@router.put(
    "/{order_id}",
    response_model=SalesOrderResponse
)
def edit_sales_order(

    data: SalesOrderUpdate,

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(sales_access)

):

    try:

        return update_sales_order(
            db,
            order_id,
            data
        )

    except SALES_ERRORS as error:

        handle_sales_error(error)


# ======================================
# 9. CONFIRM SALES ORDER
# ======================================

@router.patch(
    "/{order_id}/confirm",
    response_model=SalesOrderResponse
)
def confirm_order(

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(sales_access)

):

    try:

        return confirm_sales_order(
            db,
            order_id,
            current_user.id
        )

    except SALES_ERRORS as error:

        handle_sales_error(error)


# ======================================
# 10. CANCEL SALES ORDER
# ======================================

@router.patch(
    "/{order_id}/cancel",
    response_model=SalesOrderResponse
)
def cancel_order(

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(sales_access)

):

    try:

        return cancel_sales_order(
            db,
            order_id,
            current_user.id
        )

    except SALES_ERRORS as error:

        handle_sales_error(error)