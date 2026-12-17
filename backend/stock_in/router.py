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

from purchase_orders.schemas import MAX_ID

from purchase_orders.service import (
    PurchaseNotFoundError,
    PurchaseStatusError
)

from inventory.service import (
    ProductNotFoundError,
    WarehouseNotFoundError,
    InventoryNotFoundError,
    InvalidStockQuantityError,
    InactiveMasterDataError
)

from stock_in.schemas import (
    StockReceiptCreate,
    StockReceiptResponse,
    StockReceiptListResponse,
    PendingItemResponse
)

from stock_in.service import (
    create_stock_receipt,
    get_pending_items,
    get_all_receipts,
    get_receipt_details,
    ReceiptValidationError,
    ReceiptNotFoundError,
    DuplicateReceiptError
)


# ======================================
# 2. CREATE STOCK IN ROUTER
# ======================================

router = APIRouter(

    prefix="/stock-in",

    tags=["Stock In"]

)


# ======================================
# 3. ROLE-BASED ACCESS
# ======================================

stock_in_access = require_roles(

    "ADMIN",

    "MANAGER",

    "WAREHOUSE_STAFF"

)


# ======================================
# 4. CREATE STOCK RECEIPT API
# ======================================

@router.post(
    "",
    response_model=StockReceiptResponse,
    status_code=201
)
def receive_purchase_stock(

    data: StockReceiptCreate,

    idempotency_key: str = Header(

        ...,

        alias="Idempotency-Key",

        min_length=16,

        max_length=64,

        pattern=r"^[A-Za-z0-9_-]+$"

    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(stock_in_access)

):

    try:

        return create_stock_receipt(

            db,

            data,

            current_user.id,

            idempotency_key

        )

    except PurchaseNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except (
        PurchaseStatusError,
        DuplicateReceiptError,
        InactiveMasterDataError
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except InventoryNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except (
        ReceiptValidationError,
        InvalidStockQuantityError,
        ProductNotFoundError,
        WarehouseNotFoundError
    ) as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ======================================
# 5. GET PENDING PURCHASE ITEMS API
# ======================================

@router.get(
    "/purchase-orders/{order_id}/pending-items",
    response_model=list[PendingItemResponse]
)
def list_pending_items(

    order_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(stock_in_access)

):

    try:

        return get_pending_items(
            db,
            order_id
        )

    except PurchaseNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except PurchaseStatusError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


# ======================================
# 6. GET ALL STOCK RECEIPTS API
# ======================================

@router.get(
    "",
    response_model=StockReceiptListResponse
)
def list_stock_receipts(

    page: int = Query(1, ge=1, le=1000000),

    page_size: int = Query(20, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(stock_in_access)

):

    return get_all_receipts(
        db,
        page,
        page_size
    )


# ======================================
# 7. GET STOCK RECEIPT DETAILS API
# ======================================

@router.get(
    "/{receipt_id}",
    response_model=StockReceiptResponse
)
def retrieve_stock_receipt(

    receipt_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(stock_in_access)

):

    try:

        return get_receipt_details(
            db,
            receipt_id
        )

    except ReceiptNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )