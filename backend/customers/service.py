# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import timezone

from sqlalchemy import (
    select,
    func,
    or_
)

from sqlalchemy.orm import Session

from sqlalchemy.exc import IntegrityError

from models.customer import Customer

from customers.schemas import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
    CustomerListResponse
)


# ======================================
# 2. CUSTOM BUSINESS EXCEPTIONS
# ======================================

class CustomerNotFoundError(Exception):

    pass


class DuplicateCustomerError(Exception):

    pass


# ======================================
# 3. BUILD CUSTOMER RESPONSE
# ======================================

def build_customer_response(
    customer: Customer
) -> CustomerResponse:

    created_at = customer.created_at

    updated_at = customer.updated_at

    # Convert timestamps to UTC
    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    if updated_at.tzinfo is None:

        updated_at = updated_at.replace(
            tzinfo=timezone.utc
        )

    return CustomerResponse(
        id=customer.id,
        customer_name=customer.customer_name,
        customer_type=customer.customer_type,
        contact_person=customer.contact_person,
        email=customer.email,
        phone=customer.phone,
        gstin=customer.gstin,
        billing_address=customer.billing_address,
        city=customer.city,
        state=customer.state,
        postal_code=customer.postal_code,
        is_active=customer.is_active,
        created_at=created_at,
        updated_at=updated_at
    )


# ======================================
# 4. GET CUSTOMER BY GSTIN
# ======================================

def get_customer_by_gstin(
    db: Session,
    gstin: str
) -> Customer | None:

    statement = select(Customer).where(
        Customer.gstin == gstin
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 5. GET CUSTOMER BY ID
# ======================================

def get_customer_by_id(
    db: Session,
    customer_id: int
) -> Customer:

    statement = select(Customer).where(
        Customer.id == customer_id
    )

    customer = db.execute(
        statement
    ).scalar_one_or_none()

    if customer is None:

        raise CustomerNotFoundError(
            "Customer not found"
        )

    return customer


# ======================================
# 6. GET CUSTOMER WITH ROW LOCK
# ======================================

def get_locked_customer(
    db: Session,
    customer_id: int
) -> Customer:

    statement = (
        select(Customer)
        .where(Customer.id == customer_id)
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    customer = db.execute(
        statement
    ).scalar_one_or_none()

    if customer is None:

        raise CustomerNotFoundError(
            "Customer not found"
        )

    return customer


# ======================================
# 7. VALIDATE DUPLICATE GSTIN
# ======================================

def validate_duplicate_customer(
    db: Session,
    gstin: str | None,
    exclude_customer_id: int | None = None
):

    if gstin is None:

        return

    existing_customer = get_customer_by_gstin(
        db,
        gstin
    )

    if (
        existing_customer is not None
        and existing_customer.id != exclude_customer_id
    ):

        raise DuplicateCustomerError(
            "Customer GSTIN already exists"
        )


# ======================================
# 8. GET ALL CUSTOMERS
# ======================================

def get_all_customers(
    db: Session,
    search: str | None = None,
    customer_type: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20
) -> CustomerListResponse:

    # Create customer query
    statement = select(Customer)

    # Create count query
    count_statement = select(
        func.count(Customer.id)
    )

    filters = []

    # Search customer information
    if search and search.strip():

        search_value = search.strip()

        filters.append(
            or_(
                Customer.customer_name.icontains(
                    search_value,
                    autoescape=True
                ),
                Customer.contact_person.icontains(
                    search_value,
                    autoescape=True
                ),
                Customer.email.icontains(
                    search_value,
                    autoescape=True
                ),
                Customer.phone.icontains(
                    search_value,
                    autoescape=True
                ),
                Customer.gstin.icontains(
                    search_value,
                    autoescape=True
                )
            )
        )

    # Filter customer type
    if customer_type is not None:

        filters.append(
            Customer.customer_type == customer_type
        )

    # Filter customer status
    if is_active is not None:

        filters.append(
            Customer.is_active == is_active
        )

    # Apply filters
    if filters:

        statement = statement.where(*filters)

        count_statement = count_statement.where(
            *filters
        )

    # Count matching records
    total = db.execute(
        count_statement
    ).scalar_one()

    # Calculate pagination
    offset = (page - 1) * page_size

    statement = (
        statement
        .order_by(Customer.id.desc())
        .offset(offset)
        .limit(page_size)
    )

    # Retrieve customers
    customers = db.execute(
        statement
    ).scalars().all()

    # Build response list
    items = [
        build_customer_response(customer)
        for customer in customers
    ]

    return CustomerListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )


# ======================================
# 9. HANDLE DATABASE INTEGRITY ERROR
# ======================================

def handle_integrity_error(
    db: Session,
    error: IntegrityError
):

    db.rollback()

    error_code = (
        error.orig.args[0]
        if error.orig.args
        else None
    )

    # MySQL duplicate entry error
    if error_code == 1062:

        raise DuplicateCustomerError(
            "Customer GSTIN already exists"
        ) from None

    raise error


# ======================================
# 10. CREATE CUSTOMER
# ======================================

def create_customer(
    db: Session,
    customer_data: CustomerCreate
) -> CustomerResponse:

    try:

        # Validate duplicate GSTIN
        validate_duplicate_customer(
            db=db,
            gstin=customer_data.gstin
        )

        # Create customer object
        new_customer = Customer(
            customer_name=customer_data.customer_name,
            customer_type=customer_data.customer_type,
            contact_person=customer_data.contact_person,
            email=customer_data.email,
            phone=customer_data.phone,
            gstin=customer_data.gstin,
            billing_address=customer_data.billing_address,
            city=customer_data.city,
            state=customer_data.state,
            postal_code=customer_data.postal_code,
            is_active=True
        )

        # Add customer to database
        db.add(new_customer)

        # Execute INSERT statement
        db.flush()

        # Retrieve generated values
        db.refresh(new_customer)

        # Build response
        response = build_customer_response(
            new_customer
        )

        # Save transaction
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(db, error)

    except Exception:

        db.rollback()

        raise


# ======================================
# 11. UPDATE CUSTOMER
# ======================================

def update_customer(
    db: Session,
    customer_id: int,
    customer_data: CustomerUpdate
) -> CustomerResponse:

    try:

        # Retrieve existing customer
        customer = get_locked_customer(
            db,
            customer_id
        )

        # Validate duplicate GSTIN
        validate_duplicate_customer(
            db=db,
            gstin=customer_data.gstin,
            exclude_customer_id=customer_id
        )

        # Update customer fields
        customer.customer_name = (
            customer_data.customer_name
        )

        customer.customer_type = (
            customer_data.customer_type
        )

        customer.contact_person = (
            customer_data.contact_person
        )

        customer.email = customer_data.email

        customer.phone = customer_data.phone

        customer.gstin = customer_data.gstin

        customer.billing_address = (
            customer_data.billing_address
        )

        customer.city = customer_data.city

        customer.state = customer_data.state

        customer.postal_code = (
            customer_data.postal_code
        )

        # Execute UPDATE statement
        db.flush()

        db.refresh(customer)

        # Build response
        response = build_customer_response(
            customer
        )

        # Save transaction
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(db, error)

    except Exception:

        db.rollback()

        raise


# ======================================
# 12. ACTIVATE CUSTOMER
# ======================================

def activate_customer(
    db: Session,
    customer_id: int
) -> CustomerResponse:

    try:

        customer = get_locked_customer(
            db,
            customer_id
        )

        # Activate customer
        customer.is_active = True

        db.flush()

        db.refresh(customer)

        response = build_customer_response(
            customer
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 13. DEACTIVATE CUSTOMER
# ======================================

def deactivate_customer(
    db: Session,
    customer_id: int
) -> CustomerResponse:

    try:

        customer = get_locked_customer(
            db,
            customer_id
        )

        # Soft deactivate customer
        customer.is_active = False

        db.flush()

        db.refresh(customer)

        response = build_customer_response(
            customer
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise