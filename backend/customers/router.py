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

from customers.schemas import (
    CustomerType,
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
    CustomerListResponse
)

from customers.service import (
    create_customer,
    get_all_customers,
    get_customer_by_id,
    update_customer,
    activate_customer,
    deactivate_customer,
    build_customer_response,
    CustomerNotFoundError,
    DuplicateCustomerError
)


# ======================================
# 2. CREATE CUSTOMER ROUTER
# ======================================

router = APIRouter(
    prefix="/customers",
    tags=["Customer Management"]
)


# ======================================
# 3. ROLE-BASED AUTHORIZATION
# ======================================

customer_access = require_roles(
    "ADMIN",
    "MANAGER",
    "SALES_STAFF"
)

customer_status_access = require_roles(
    "ADMIN",
    "MANAGER"
)


# ======================================
# 4. CREATE CUSTOMER API
# ======================================

@router.post(
    "",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED
)
def create_new_customer(
    customer_data: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        customer_access
    )
):

    try:

        return create_customer(
            db,
            customer_data
        )

    except DuplicateCustomerError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ======================================
# 5. GET ALL CUSTOMERS API
# ======================================

@router.get(
    "",
    response_model=CustomerListResponse
)
def list_customers(
    search: str | None = Query(
        default=None,
        max_length=150
    ),
    customer_type: CustomerType | None = None,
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
        customer_access
    )
):

    return get_all_customers(
        db=db,
        search=search,
        customer_type=customer_type,
        is_active=is_active,
        page=page,
        page_size=page_size
    )


# ======================================
# 6. GET SINGLE CUSTOMER API
# ======================================

@router.get(
    "/{customer_id}",
    response_model=CustomerResponse
)
def retrieve_customer(
    customer_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        customer_access
    )
):

    try:

        customer = get_customer_by_id(
            db,
            customer_id
        )

        return build_customer_response(
            customer
        )

    except CustomerNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


# ======================================
# 7. UPDATE CUSTOMER API
# ======================================

@router.put(
    "/{customer_id}",
    response_model=CustomerResponse
)
def update_existing_customer(
    customer_data: CustomerUpdate,
    customer_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        customer_access
    )
):

    try:

        return update_customer(
            db,
            customer_id,
            customer_data
        )

    except CustomerNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except DuplicateCustomerError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


# ======================================
# 8. ACTIVATE CUSTOMER API
# ======================================

@router.patch(
    "/{customer_id}/activate",
    response_model=CustomerResponse
)
def activate_existing_customer(
    customer_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        customer_status_access
    )
):

    try:

        return activate_customer(
            db,
            customer_id
        )

    except CustomerNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )


# ======================================
# 9. DEACTIVATE CUSTOMER API
# ======================================

@router.patch(
    "/{customer_id}/deactivate",
    response_model=CustomerResponse
)
def deactivate_existing_customer(
    customer_id: int = Path(
        ge=1,
        le=9223372036854775807
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        customer_status_access
    )
):

    try:

        return deactivate_customer(
            db,
            customer_id
        )

    except CustomerNotFoundError as error:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )