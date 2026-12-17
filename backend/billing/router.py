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

from billing.schemas import (
    InvoiceCreate,
    InvoiceResponse,
    InvoiceListResponse,
    InvoiceBalanceResponse,
    EligibleInvoiceOrderList,
    MAX_ID
)

from billing.service import (
    create_invoice,
    get_all_invoices,
    get_invoice_details,
    get_invoice_balance,
    get_eligible_invoice_orders,
    InvoiceNotFoundError,
    InvoiceValidationError,
    DuplicateInvoiceError
)


# ======================================
# 2. ROUTER CONFIGURATION
# ======================================

router = APIRouter(
    prefix="/invoices",
    tags=["Billing"]
)


# ======================================
# 3. ROLE-BASED ACCESS
# ======================================

billing_write_access = require_roles(
    "ADMIN",
    "MANAGER"
)

billing_read_access = require_roles(
    "ADMIN",
    "MANAGER",
    "SALES_STAFF"
)


# ======================================
# 4. GENERATE INVOICE
# ======================================

@router.post(
    "",
    response_model=InvoiceResponse,
    status_code=201
)
def generate_invoice(

    data: InvoiceCreate,

    db: Session = Depends(get_db),

    current_user: User = Depends(
        billing_write_access
    )

):

    try:

        return create_invoice(
            db,
            data,
            current_user.id
        )

    except InvoiceNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except (
        InvoiceValidationError,
        DuplicateInvoiceError
    ) as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


# ======================================
# 5. GET ELIGIBLE SALES ORDERS
# ======================================

@router.get(
    "/eligible-orders",
    response_model=EligibleInvoiceOrderList
)
def list_eligible_orders(

    page: int = Query(1, ge=1, le=1000000),

    page_size: int = Query(20, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        billing_write_access
    )

):

    return get_eligible_invoice_orders(
        db,
        page,
        page_size
    )


# ======================================
# 6. GET ALL INVOICES
# ======================================

@router.get(
    "",
    response_model=InvoiceListResponse
)
def list_invoices(

    page: int = Query(1, ge=1, le=1000000),

    page_size: int = Query(20, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        billing_read_access
    )

):

    return get_all_invoices(
        db,
        page,
        page_size
    )


# ======================================
# 7. GET INVOICE DETAILS
# ======================================

@router.get(
    "/{invoice_id}",
    response_model=InvoiceResponse
)
def retrieve_invoice(

    invoice_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        billing_read_access
    )

):

    try:

        return get_invoice_details(
            db,
            invoice_id
        )

    except InvoiceNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# ======================================
# 8. GET OUTSTANDING BALANCE
# ======================================

@router.get(
    "/{invoice_id}/balance",
    response_model=InvoiceBalanceResponse
)
def retrieve_invoice_balance(

    invoice_id: int = Path(gt=0, le=MAX_ID),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        billing_read_access
    )

):

    try:

        return get_invoice_balance(
            db,
            invoice_id
        )

    except InvoiceNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )