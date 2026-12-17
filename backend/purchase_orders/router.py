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

from purchase_orders.schemas import (
    PurchaseOrderCreate,
    PurchaseOrderUpdate,
    PurchaseOrderResponse,
    PurchaseOrderListResponse,
    PurchaseStatus,
    MAX_ID
)

from purchase_orders.service import (
    create_purchase_order,
    get_all_purchase_orders,
    get_purchase_details,
    update_purchase_order,
    approve_purchase_order,
    cancel_purchase_order,
    PurchaseNotFoundError,
    PurchaseValidationError,
    PurchaseStatusError
)


# ======================================
# 2. CREATE PURCHASE ROUTER
# ======================================

router = APIRouter(
    prefix="/purchase-orders",
    tags=["Purchase Orders"]
)


# ======================================
# 3. ROLE-BASED ACCESS
# ======================================

purchase_write_access = require_roles(
    "ADMIN",
    "MANAGER"
)

purchase_read_access = require_roles(
    "ADMIN",
    "MANAGER",
    "WAREHOUSE_STAFF"
)


# ======================================
# 4. HANDLE BUSINESS ERRORS
# ======================================

def handle_purchase_error(error):

    if isinstance(error, PurchaseNotFoundError):

        status_code = 404

    elif isinstance(error, PurchaseStatusError):

        status_code = 409

    else:

        status_code = 400

    raise HTTPException(
        status_code=status_code,
        detail=str(error)
    )


# ======================================
# 5. CREATE PURCHASE ORDER API
# ======================================

@router.post(
    "",
    response_model=PurchaseOrderResponse,
    status_code=201
)
def create_new_purchase_order(

    data: PurchaseOrderCreate,

    db: Session = Depends(get_db),

    current_user: User = Depends(
        purchase_write_access
    )

):

    try:

        return create_purchase_order(
            db,
            data,
            current_user.id
        )

    except PurchaseValidationError as error:

        handle_purchase_error(error)


# ======================================
# 6. GET ALL PURCHASE ORDERS API
# ======================================

@router.get(
    "",
    response_model=PurchaseOrderListResponse
)
def list_purchase_orders(

    status: PurchaseStatus | None = None,

    page: int = Query(1, ge=1, le=1000000),

    page_size: int = Query(20, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        purchase_read_access
    )

):

    return get_all_purchase_orders(
        db,
        status,
        page,
        page_size
    )


# ======================================
# 7. GET PURCHASE DETAILS API
# ======================================

@router.get(
    "/{order_id}",
    response_model=PurchaseOrderResponse
)
def retrieve_purchase_order(

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        purchase_read_access
    )

):

    try:

        return get_purchase_details(
            db,
            order_id
        )

    except PurchaseNotFoundError as error:

        handle_purchase_error(error)


# ======================================
# 8. UPDATE PURCHASE ORDER API
# ======================================

@router.put(
    "/{order_id}",
    response_model=PurchaseOrderResponse
)
def edit_purchase_order(

    data: PurchaseOrderUpdate,

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        purchase_write_access
    )

):

    try:

        return update_purchase_order(
            db,
            order_id,
            data
        )

    except (
        PurchaseNotFoundError,
        PurchaseValidationError,
        PurchaseStatusError
    ) as error:

        handle_purchase_error(error)


# ======================================
# 9. APPROVE PURCHASE ORDER API
# ======================================

@router.patch(
    "/{order_id}/approve",
    response_model=PurchaseOrderResponse
)
def approve_order(

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        purchase_write_access
    )

):

    try:

        return approve_purchase_order(
            db,
            order_id,
            current_user.id
        )

    except (
        PurchaseNotFoundError,
        PurchaseValidationError,
        PurchaseStatusError
    ) as error:

        handle_purchase_error(error)


# ======================================
# 10. CANCEL PURCHASE ORDER API
# ======================================

@router.patch(
    "/{order_id}/cancel",
    response_model=PurchaseOrderResponse
)
def cancel_order(

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        purchase_write_access
    )

):

    try:

        return cancel_purchase_order(
            db,
            order_id
        )

    except (
        PurchaseNotFoundError,
        PurchaseStatusError
    ) as error:

        handle_purchase_error(error)