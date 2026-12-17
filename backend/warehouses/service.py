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

from core.database import has_committed_match
from models.warehouse import Warehouse
from models.inventory import Inventory
from models.purchase_order import PurchaseOrder
from models.sales_order import SalesOrder

from warehouses.schemas import (
    WarehouseCreate,
    WarehouseUpdate,
    WarehouseResponse,
    WarehouseListResponse
)


# ======================================
# 2. CUSTOM BUSINESS EXCEPTIONS
# ======================================

class WarehouseNotFoundError(Exception):

    pass


class DuplicateWarehouseError(Exception):

    pass


class WarehouseDeactivationError(Exception):

    pass


# ======================================
# 3. BUILD WAREHOUSE RESPONSE
# ======================================

def build_warehouse_response(
    warehouse: Warehouse
) -> WarehouseResponse:

    created_at = warehouse.created_at

    updated_at = warehouse.updated_at

    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    if updated_at.tzinfo is None:

        updated_at = updated_at.replace(
            tzinfo=timezone.utc
        )

    return WarehouseResponse(
        id=warehouse.id,
        warehouse_code=warehouse.warehouse_code,
        warehouse_name=warehouse.warehouse_name,
        manager_name=warehouse.manager_name,
        email=warehouse.email,
        phone=warehouse.phone,
        address=warehouse.address,
        city=warehouse.city,
        state=warehouse.state,
        postal_code=warehouse.postal_code,
        is_active=warehouse.is_active,
        created_at=created_at,
        updated_at=updated_at
    )


# ======================================
# 4. GET WAREHOUSE BY CODE
# ======================================

def get_warehouse_by_code(
    db: Session,
    warehouse_code: str
) -> Warehouse | None:

    statement = select(Warehouse).where(
        Warehouse.warehouse_code == warehouse_code
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 5. GET WAREHOUSE BY ID
# ======================================

def get_warehouse_by_id(
    db: Session,
    warehouse_id: int
) -> Warehouse:

    statement = select(Warehouse).where(
        Warehouse.id == warehouse_id
    )

    warehouse = db.execute(
        statement
    ).scalar_one_or_none()

    if warehouse is None:

        raise WarehouseNotFoundError(
            "Warehouse not found"
        )

    return warehouse


# ======================================
# 6. GET WAREHOUSE WITH ROW LOCK
# ======================================

def get_locked_warehouse(
    db: Session,
    warehouse_id: int
) -> Warehouse:

    statement = (
        select(Warehouse)
        .where(Warehouse.id == warehouse_id)
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    warehouse = db.execute(
        statement
    ).scalar_one_or_none()

    if warehouse is None:

        raise WarehouseNotFoundError(
            "Warehouse not found"
        )

    return warehouse


# ======================================
# 7. VALIDATE DUPLICATE WAREHOUSE CODE
# ======================================

def validate_duplicate_warehouse(
    db: Session,
    warehouse_code: str,
    exclude_warehouse_id: int | None = None
):

    existing_warehouse = get_warehouse_by_code(
        db,
        warehouse_code
    )

    if (
        existing_warehouse is not None
        and existing_warehouse.id != exclude_warehouse_id
    ):

        raise DuplicateWarehouseError(
            "Warehouse code already exists"
        )


# ======================================
# 8. HANDLE DATABASE INTEGRITY ERROR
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

        raise DuplicateWarehouseError(
            "Warehouse code already exists"
        ) from None

    raise error


# ======================================
# 9. CREATE WAREHOUSE
# ======================================

def create_warehouse(
    db: Session,
    warehouse_data: WarehouseCreate
) -> WarehouseResponse:

    try:

        # Validate unique warehouse code
        validate_duplicate_warehouse(
            db=db,
            warehouse_code=warehouse_data.warehouse_code
        )

        # Create warehouse object
        new_warehouse = Warehouse(
            warehouse_code=warehouse_data.warehouse_code,
            warehouse_name=warehouse_data.warehouse_name,
            manager_name=warehouse_data.manager_name,
            email=warehouse_data.email,
            phone=warehouse_data.phone,
            address=warehouse_data.address,
            city=warehouse_data.city,
            state=warehouse_data.state,
            postal_code=warehouse_data.postal_code,
            is_active=True
        )

        # Add warehouse to database
        db.add(new_warehouse)

        # Execute INSERT
        db.flush()

        # Retrieve generated values
        db.refresh(new_warehouse)

        response = build_warehouse_response(
            new_warehouse
        )

        # Persist warehouse
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(db, error)

    except Exception:

        db.rollback()

        raise


# ======================================
# 10. GET ALL WAREHOUSES
# ======================================

def get_all_warehouses(
    db: Session,
    search: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20
) -> WarehouseListResponse:

    # Create warehouse query
    statement = select(Warehouse)

    # Create count query
    count_statement = select(
        func.count(Warehouse.id)
    )

    filters = []

    # Search warehouse details
    if search and search.strip():

        search_value = search.strip()

        filters.append(
            or_(
                Warehouse.warehouse_code.icontains(
                    search_value,
                    autoescape=True
                ),
                Warehouse.warehouse_name.icontains(
                    search_value,
                    autoescape=True
                ),
                Warehouse.city.icontains(
                    search_value,
                    autoescape=True
                ),
                Warehouse.state.icontains(
                    search_value,
                    autoescape=True
                ),
                Warehouse.manager_name.icontains(
                    search_value,
                    autoescape=True
                )
            )
        )

    # Filter warehouse status
    if is_active is not None:

        filters.append(
            Warehouse.is_active == is_active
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

    # Apply pagination
    offset = (page - 1) * page_size

    statement = (
        statement
        .order_by(Warehouse.id.desc())
        .offset(offset)
        .limit(page_size)
    )

    # Execute SELECT
    warehouses = db.execute(
        statement
    ).scalars().all()

    # Convert database records into responses
    items = [
        build_warehouse_response(warehouse)
        for warehouse in warehouses
    ]

    return WarehouseListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )


# ======================================
# 11. UPDATE WAREHOUSE
# ======================================

def update_warehouse(
    db: Session,
    warehouse_id: int,
    warehouse_data: WarehouseUpdate
) -> WarehouseResponse:

    try:

        # Retrieve warehouse
        warehouse = get_locked_warehouse(
            db,
            warehouse_id
        )

        # Check duplicate warehouse code
        validate_duplicate_warehouse(
            db=db,
            warehouse_code=warehouse_data.warehouse_code,
            exclude_warehouse_id=warehouse_id
        )

        # Update warehouse information
        warehouse.warehouse_code = (
            warehouse_data.warehouse_code
        )

        warehouse.warehouse_name = (
            warehouse_data.warehouse_name
        )

        warehouse.manager_name = (
            warehouse_data.manager_name
        )

        warehouse.email = warehouse_data.email

        warehouse.phone = warehouse_data.phone

        warehouse.address = warehouse_data.address

        warehouse.city = warehouse_data.city

        warehouse.state = warehouse_data.state

        warehouse.postal_code = (
            warehouse_data.postal_code
        )

        # Execute UPDATE
        db.flush()

        db.refresh(warehouse)

        response = build_warehouse_response(
            warehouse
        )

        # Persist changes
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(db, error)

    except Exception:

        db.rollback()

        raise


# ======================================
# 12. ACTIVATE WAREHOUSE
# ======================================

def activate_warehouse(
    db: Session,
    warehouse_id: int
) -> WarehouseResponse:

    try:

        warehouse = get_locked_warehouse(
            db,
            warehouse_id
        )

        warehouse.is_active = True

        db.flush()

        db.refresh(warehouse)

        response = build_warehouse_response(
            warehouse
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 13. DEACTIVATE WAREHOUSE
# ======================================

def deactivate_warehouse(
    db: Session,
    warehouse_id: int
) -> WarehouseResponse:

    try:

        warehouse = get_locked_warehouse(
            db,
            warehouse_id
        )

        # Lock Inventory after Warehouse (matches global Product -> Warehouse -> Inventory order)
        has_stock = db.execute(
            select(Inventory.id)
            .where(
                Inventory.warehouse_id == warehouse_id,
                or_(
                    Inventory.physical_quantity > 0,
                    Inventory.reserved_quantity > 0
                )
            )
            .limit(1)
            .with_for_update()
        ).scalar_one_or_none()

        if has_stock is not None:

            raise WarehouseDeactivationError(
                "Cannot deactivate warehouse with active or reserved stock"
            )

        if has_committed_match(
            db,
            select(PurchaseOrder.id)
            .where(
                PurchaseOrder.warehouse_id == warehouse_id,
                PurchaseOrder.status.in_(
                    ("DRAFT", "APPROVED", "PARTIALLY_RECEIVED")
                )
            )
            .limit(1)
        ):

            raise WarehouseDeactivationError(
                "Cannot deactivate warehouse with open purchase orders"
            )

        if has_committed_match(
            db,
            select(SalesOrder.id)
            .where(
                SalesOrder.warehouse_id == warehouse_id,
                SalesOrder.status.in_(
                    ("DRAFT", "CONFIRMED", "PARTIALLY_DISPATCHED")
                )
            )
            .limit(1)
        ):

            raise WarehouseDeactivationError(
                "Cannot deactivate warehouse with open sales orders"
            )

        warehouse.is_active = False

        db.flush()

        db.refresh(warehouse)

        response = build_warehouse_response(
            warehouse
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise