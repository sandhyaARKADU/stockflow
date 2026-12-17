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

from models.supplier import Supplier

from suppliers.schemas import (
    SupplierCreate,
    SupplierUpdate,
    SupplierResponse,
    SupplierListResponse
)


# ======================================
# 2. CUSTOM BUSINESS EXCEPTIONS
# ======================================

class SupplierNotFoundError(Exception):

    pass


class DuplicateSupplierError(Exception):

    pass


# ======================================
# 3. BUILD SUPPLIER RESPONSE
# ======================================

def build_supplier_response(
    supplier: Supplier
) -> SupplierResponse:

    created_at = supplier.created_at

    updated_at = supplier.updated_at

    # Convert timestamps to UTC
    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    if updated_at.tzinfo is None:

        updated_at = updated_at.replace(
            tzinfo=timezone.utc
        )

    return SupplierResponse(
        id=supplier.id,
        company_name=supplier.company_name,
        contact_person=supplier.contact_person,
        email=supplier.email,
        phone=supplier.phone,
        gstin=supplier.gstin,
        address=supplier.address,
        city=supplier.city,
        state=supplier.state,
        postal_code=supplier.postal_code,
        is_active=supplier.is_active,
        created_at=created_at,
        updated_at=updated_at
    )


# ======================================
# 4. GET SUPPLIER BY COMPANY NAME
# ======================================

def get_supplier_by_company_name(
    db: Session,
    company_name: str
) -> Supplier | None:

    statement = select(Supplier).where(
        Supplier.company_name == company_name
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 5. GET SUPPLIER BY GSTIN
# ======================================

def get_supplier_by_gstin(
    db: Session,
    gstin: str
) -> Supplier | None:

    statement = select(Supplier).where(
        Supplier.gstin == gstin
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 6. GET SUPPLIER BY ID
# ======================================

def get_supplier_by_id(
    db: Session,
    supplier_id: int
) -> Supplier:

    statement = select(Supplier).where(
        Supplier.id == supplier_id
    )

    supplier = db.execute(
        statement
    ).scalar_one_or_none()

    if supplier is None:

        raise SupplierNotFoundError(
            "Supplier not found"
        )

    return supplier


# ======================================
# 7. GET SUPPLIER WITH ROW LOCK
# ======================================

def get_locked_supplier(
    db: Session,
    supplier_id: int
) -> Supplier:

    statement = (
        select(Supplier)
        .where(Supplier.id == supplier_id)
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    supplier = db.execute(
        statement
    ).scalar_one_or_none()

    if supplier is None:

        raise SupplierNotFoundError(
            "Supplier not found"
        )

    return supplier


# ======================================
# 8. VALIDATE DUPLICATE SUPPLIER
# ======================================

def validate_duplicate_supplier(
    db: Session,
    company_name: str,
    gstin: str | None,
    exclude_supplier_id: int | None = None
):

    # Check duplicate company name
    existing_company = get_supplier_by_company_name(
        db,
        company_name
    )

    if (
        existing_company is not None
        and existing_company.id != exclude_supplier_id
    ):

        raise DuplicateSupplierError(
            "Supplier company name already exists"
        )

    # Check duplicate GSTIN
    if gstin is not None:

        existing_gstin = get_supplier_by_gstin(
            db,
            gstin
        )

        if (
            existing_gstin is not None
            and existing_gstin.id != exclude_supplier_id
        ):

            raise DuplicateSupplierError(
                "Supplier GSTIN already exists"
            )


# ======================================
# 9. GET ALL SUPPLIERS
# ======================================

def get_all_suppliers(
    db: Session,
    search: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20
) -> SupplierListResponse:

    # Create supplier query
    statement = select(Supplier)

    # Create count query
    count_statement = select(
        func.count(Supplier.id)
    )

    filters = []

    # Search supplier information
    if search and search.strip():

        search_value = search.strip()

        filters.append(
            or_(
                Supplier.company_name.icontains(
                    search_value,
                    autoescape=True
                ),
                Supplier.contact_person.icontains(
                    search_value,
                    autoescape=True
                ),
                Supplier.email.icontains(
                    search_value,
                    autoescape=True
                ),
                Supplier.phone.icontains(
                    search_value,
                    autoescape=True
                ),
                Supplier.gstin.icontains(
                    search_value,
                    autoescape=True
                )
            )
        )

    # Filter supplier status
    if is_active is not None:

        filters.append(
            Supplier.is_active == is_active
        )

    # Apply query filters
    if filters:

        statement = statement.where(
            *filters
        )

        count_statement = count_statement.where(
            *filters
        )

    # Count matching records
    total = db.execute(
        count_statement
    ).scalar_one()

    # Calculate pagination offset
    offset = (page - 1) * page_size

    # Apply sorting and pagination
    statement = (
        statement
        .order_by(Supplier.id.desc())
        .offset(offset)
        .limit(page_size)
    )

    # Retrieve supplier records
    suppliers = db.execute(
        statement
    ).scalars().all()

    # Convert records into responses
    items = [
        build_supplier_response(supplier)
        for supplier in suppliers
    ]

    return SupplierListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )


# ======================================
# 10. HANDLE DATABASE INTEGRITY ERRORS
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

        raise DuplicateSupplierError(
            "Supplier company name or GSTIN already exists"
        ) from None

    raise error


# ======================================
# 11. CREATE NEW SUPPLIER
# ======================================

def create_supplier(
    db: Session,
    supplier_data: SupplierCreate
) -> SupplierResponse:

    try:

        # Validate duplicate supplier
        validate_duplicate_supplier(
            db=db,
            company_name=supplier_data.company_name,
            gstin=supplier_data.gstin
        )

        # Create supplier database object
        new_supplier = Supplier(
            company_name=supplier_data.company_name,
            contact_person=supplier_data.contact_person,
            email=supplier_data.email,
            phone=supplier_data.phone,
            gstin=supplier_data.gstin,
            address=supplier_data.address,
            city=supplier_data.city,
            state=supplier_data.state,
            postal_code=supplier_data.postal_code,
            is_active=True
        )

        # Add supplier to database session
        db.add(new_supplier)

        # Execute INSERT statement
        db.flush()

        # Retrieve generated database values
        db.refresh(new_supplier)

        # Build supplier response
        response = build_supplier_response(
            new_supplier
        )

        # Commit transaction
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(
            db,
            error
        )

    except Exception:

        db.rollback()

        raise


# ======================================
# 12. UPDATE EXISTING SUPPLIER
# ======================================

def update_supplier(
    db: Session,
    supplier_id: int,
    supplier_data: SupplierUpdate
) -> SupplierResponse:

    try:

        # Retrieve supplier with database lock
        supplier = get_locked_supplier(
            db,
            supplier_id
        )

        # Validate duplicate information
        validate_duplicate_supplier(
            db=db,
            company_name=supplier_data.company_name,
            gstin=supplier_data.gstin,
            exclude_supplier_id=supplier_id
        )

        # Update supplier information
        supplier.company_name = (
            supplier_data.company_name
        )

        supplier.contact_person = (
            supplier_data.contact_person
        )

        supplier.email = supplier_data.email

        supplier.phone = supplier_data.phone

        supplier.gstin = supplier_data.gstin

        supplier.address = supplier_data.address

        supplier.city = supplier_data.city

        supplier.state = supplier_data.state

        supplier.postal_code = (
            supplier_data.postal_code
        )

        # Execute UPDATE statement
        db.flush()

        db.refresh(supplier)

        response = build_supplier_response(
            supplier
        )

        # Commit changes
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(
            db,
            error
        )

    except Exception:

        db.rollback()

        raise


# ======================================
# 13. ACTIVATE SUPPLIER
# ======================================

def activate_supplier(
    db: Session,
    supplier_id: int
) -> SupplierResponse:

    try:

        supplier = get_locked_supplier(
            db,
            supplier_id
        )

        # Activate supplier
        supplier.is_active = True

        db.flush()

        db.refresh(supplier)

        response = build_supplier_response(
            supplier
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 14. DEACTIVATE SUPPLIER
# ======================================

def deactivate_supplier(
    db: Session,
    supplier_id: int
) -> SupplierResponse:

    try:

        supplier = get_locked_supplier(
            db,
            supplier_id
        )

        # Soft deactivate supplier
        supplier.is_active = False

        db.flush()

        db.refresh(supplier)

        response = build_supplier_response(
            supplier
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise