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

from billing.schemas import MAX_ID

from billing.service import InvoiceNotFoundError

from payments.schemas import (
    PaymentCreate,
    PaymentResponse,
    PaymentListResponse
)

from payments.service import (
    create_payment,
    get_all_payments,
    get_payment_details,
    PaymentValidationError,
    PaymentNotFoundError,
    DuplicatePaymentError
)


# ======================================
# 2. ROUTER CONFIGURATION
# ======================================

router = APIRouter(
    prefix="/payments",
    tags=["Payments"]
)


# ======================================
# 3. ROLE-BASED ACCESS
# ======================================

payment_write_access = require_roles(
    "ADMIN",
    "MANAGER"
)

payment_read_access = require_roles(
    "ADMIN",
    "MANAGER",
    "SALES_STAFF"
)


# ======================================
# 4. RECORD PAYMENT
# ======================================

@router.post(
    "",
    response_model=PaymentResponse,
    status_code=201
)
def record_payment(

    data: PaymentCreate,

    idempotency_key: str = Header(

        ...,

        alias="Idempotency-Key",

        min_length=16,

        max_length=64,

        pattern=r"^[A-Za-z0-9_-]+$"

    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        payment_write_access
    )

):

    try:

        return create_payment(

            db,

            data,

            current_user.id,

            idempotency_key

        )

    except InvoiceNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except (
        PaymentValidationError,
        DuplicatePaymentError
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


# ======================================
# 5. GET PAYMENT HISTORY
# ======================================

@router.get(
    "",
    response_model=PaymentListResponse
)
def list_payments(

    invoice_id: int | None = Query(
        default=None,
        gt=0,
        le=MAX_ID
    ),

    page: int = Query(1, ge=1, le=1000000),

    page_size: int = Query(20, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        payment_read_access
    )

):

    return get_all_payments(

        db,

        invoice_id,

        page,

        page_size

    )


# ======================================
# 6. GET PAYMENT DETAILS
# ======================================

@router.get(
    "/{payment_id}",
    response_model=PaymentResponse
)
def retrieve_payment(

    payment_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        payment_read_access
    )

):

    try:

        return get_payment_details(
            db,
            payment_id
        )

    except PaymentNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )