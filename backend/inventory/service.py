# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import timezone

from sqlalchemy import (
    select,
    func,
    or_,
    case
)

from sqlalchemy.orm import Session, contains_eager

from sqlalchemy.dialects.mysql import insert

from models.inventory import Inventory
from models.product import Product
from models.warehouse import Warehouse

from inventory.schemas import (
    InventoryResponse,
    InventoryListResponse,
    AvailabilityResponse,
    InventorySummaryResponse,
    StockStatus
)


# ======================================
# 2. CUSTOM BUSINESS EXCEPTIONS
# ======================================

class ProductNotFoundError(Exception):

    pass


class WarehouseNotFoundError(Exception):

    pass


class InvalidStockQuantityError(Exception):

    pass


class InsufficientStockError(Exception):

    pass


class InactiveMasterDataError(Exception):

    pass


class InventoryNotFoundError(Exception):

    pass


# ======================================
# 3. STOCK QUANTITY LIMIT
# ======================================

MAX_STOCK_QUANTITY = 2147483647


# ======================================
# 4. CALCULATE STOCK STATUS
# ======================================

def calculate_stock_status(
    available_quantity: int,
    reorder_level: int
) -> StockStatus:

    # No available stock
    if available_quantity == 0:

        return "OUT_OF_STOCK"

    # Stock reached reorder level
    if available_quantity <= reorder_level:

        return "LOW_STOCK"

    # Sufficient available stock
    return "IN_STOCK"


# ======================================
# 5. BUILD INVENTORY RESPONSE
# ======================================

def build_inventory_response(
    inventory: Inventory
) -> InventoryResponse:

    created_at = inventory.created_at

    updated_at = inventory.updated_at

    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    if updated_at.tzinfo is None:

        updated_at = updated_at.replace(
            tzinfo=timezone.utc
        )

    return InventoryResponse(

        id=inventory.id,

        product_id=inventory.product_id,

        sku=inventory.product.sku,

        product_name=(
            inventory.product.product_name
        ),

        warehouse_id=inventory.warehouse_id,

        warehouse_name=(
            inventory.warehouse.warehouse_name
        ),

        unit=inventory.product.unit,

        physical_quantity=(
            inventory.physical_quantity
        ),

        reserved_quantity=(
            inventory.reserved_quantity
        ),

        available_quantity=(
            inventory.available_quantity
        ),

        reorder_level=(
            inventory.product.reorder_level
        ),

        stock_status=calculate_stock_status(

            inventory.available_quantity,

            inventory.product.reorder_level

        ),

        product_is_active=(
            inventory.product.is_active
        ),

        warehouse_is_active=(
            inventory.warehouse.is_active
        ),

        created_at=created_at,

        updated_at=updated_at

    )


# ======================================
# 6. GET PRODUCT BY ID
# ======================================

def get_product(
    db: Session,
    product_id: int,
    lock: bool = False
):

    statement = select(Product).where(
        Product.id == product_id
    )

    if lock:

        statement = (
            statement
            .with_for_update()
            .execution_options(
                populate_existing=True
            )
        )

    product = db.execute(
        statement
    ).scalar_one_or_none()

    if product is None:

        raise ProductNotFoundError(
            "Product not found"
        )

    return product


# ======================================
# 7. GET WAREHOUSE BY ID
# ======================================

def get_warehouse(
    db: Session,
    warehouse_id: int,
    lock: bool = False
):

    statement = select(Warehouse).where(
        Warehouse.id == warehouse_id
    )

    if lock:

        statement = (
            statement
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
# 8. GET INVENTORY RECORD
# ======================================

def get_inventory_record(
    db: Session,
    product_id: int,
    warehouse_id: int
):

    statement = select(Inventory).where(

        Inventory.product_id == product_id,

        Inventory.warehouse_id == warehouse_id

    )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 9. BUILD STOCK STATUS FILTER
# ======================================

def build_stock_status_filter(
    stock_status: StockStatus
):

    available = Inventory.available_quantity

    if stock_status == "OUT_OF_STOCK":

        return available == 0

    if stock_status == "LOW_STOCK":

        return (

            (available > 0) &

            (available <= Product.reorder_level)

        )

    return available > Product.reorder_level


# ======================================
# 10. GET ALL INVENTORY RECORDS
# ======================================

def get_all_inventory(

    db: Session,

    search: str | None = None,

    product_id: int | None = None,

    warehouse_id: int | None = None,

    stock_status: StockStatus | None = None,

    page: int = 1,

    page_size: int = 20,

    needs_reorder: bool = False

) -> InventoryListResponse:

    # Main inventory query
    statement = (

        select(Inventory)

        .join(Product, Inventory.product_id == Product.id)

        .join(
            Warehouse,
            Inventory.warehouse_id == Warehouse.id
        )

        .options(

            contains_eager(Inventory.product),

            contains_eager(Inventory.warehouse)

        )

    )

    # Count query
    count_statement = (

        select(func.count(Inventory.id))

        .select_from(Inventory)

        .join(Product, Inventory.product_id == Product.id)

        .join(
            Warehouse,
            Inventory.warehouse_id == Warehouse.id
        )

    )

    filters = []

    # Search product name or SKU
    if search and search.strip():

        search_value = search.strip()

        filters.append(

            or_(

                Product.product_name.icontains(
                    search_value,
                    autoescape=True
                ),

                Product.sku.icontains(
                    search_value,
                    autoescape=True
                )

            )

        )

    # Product filter
    if product_id is not None:

        filters.append(
            Inventory.product_id == product_id
        )

    # Warehouse filter
    if warehouse_id is not None:

        filters.append(
            Inventory.warehouse_id == warehouse_id
        )

    # Stock status filter
    if stock_status is not None:

        filters.append(
            build_stock_status_filter(stock_status)
        )

    # Reorder filter includes out-of-stock records
    if needs_reorder:

        filters.extend([

            Inventory.available_quantity
            <= Product.reorder_level,

            Product.is_active.is_(True),

            Warehouse.is_active.is_(True)

        ])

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

    # Calculate pagination offset
    offset = (page - 1) * page_size

    statement = (

        statement

        .order_by(Inventory.id.desc())

        .offset(offset)

        .limit(page_size)

    )

    # Execute SELECT query
    records = db.execute(
        statement
    ).scalars().all()

    # Build response
    items = [

        build_inventory_response(record)

        for record in records

    ]

    return InventoryListResponse(

        items=items,

        total=total,

        page=page,

        page_size=page_size

    )


# ======================================
# 11. GET PRODUCT-WISE INVENTORY
# ======================================

def get_product_inventory(
    db: Session,
    product_id: int,
    page: int = 1,
    page_size: int = 20
):

    # Validate product
    get_product(db, product_id)

    return get_all_inventory(

        db=db,

        product_id=product_id,

        page=page,

        page_size=page_size

    )


# ======================================
# 12. GET WAREHOUSE-WISE INVENTORY
# ======================================

def get_warehouse_inventory(
    db: Session,
    warehouse_id: int,
    page: int = 1,
    page_size: int = 20
):

    # Validate warehouse
    get_warehouse(db, warehouse_id)

    return get_all_inventory(

        db=db,

        warehouse_id=warehouse_id,

        page=page,

        page_size=page_size

    )


# ======================================
# 13. GET PRODUCT AVAILABILITY
# ======================================

def get_product_availability(
    db: Session,
    product_id: int,
    warehouse_id: int
):

    product = get_product(
        db,
        product_id
    )

    warehouse = get_warehouse(
        db,
        warehouse_id
    )

    inventory = get_inventory_record(

        db,

        product_id,

        warehouse_id

    )

    # No stock transaction yet
    if inventory is None:

        physical_quantity = 0

        reserved_quantity = 0

    else:

        physical_quantity = (
            inventory.physical_quantity
        )

        reserved_quantity = (
            inventory.reserved_quantity
        )

    available_quantity = (

        physical_quantity -

        reserved_quantity

    )

    return AvailabilityResponse(

        product_id=product_id,

        warehouse_id=warehouse_id,

        inventory_exists=inventory is not None,

        physical_quantity=physical_quantity,

        reserved_quantity=reserved_quantity,

        available_quantity=available_quantity,

        reorder_level=product.reorder_level,

        stock_status=calculate_stock_status(

            available_quantity,

            product.reorder_level

        ),

        product_is_active=product.is_active,

        warehouse_is_active=warehouse.is_active

    )


# ======================================
# 14. GET LOW STOCK INVENTORY
# ======================================

def get_low_stock_inventory(
    db: Session,
    warehouse_id: int | None = None,
    page: int = 1,
    page_size: int = 20
):

    return get_all_inventory(

        db=db,

        warehouse_id=warehouse_id,

        page=page,

        page_size=page_size,

        needs_reorder=True

    )


# ======================================
# 15. GET INVENTORY SUMMARY
# ======================================

def get_inventory_summary(
    db: Session
) -> InventorySummaryResponse:

    available = Inventory.available_quantity

    statement = (

        select(

            func.count(Inventory.id).label(
                "total_inventory_records"
            ),

            func.count(
                func.distinct(Inventory.product_id)
            ).label("total_products"),

            func.count(
                func.distinct(Inventory.warehouse_id)
            ).label("total_warehouses"),

            func.coalesce(

                func.sum(

                    case(

                        (
                            available >
                            Product.reorder_level,
                            1
                        ),

                        else_=0

                    )

                ),

                0

            ).label("in_stock_records"),

            func.coalesce(

                func.sum(

                    case(

                        (

                            (available > 0) &

                            (
                                available <=
                                Product.reorder_level
                            ),

                            1

                        ),

                        else_=0

                    )

                ),

                0

            ).label("low_stock_records"),

            func.coalesce(

                func.sum(

                    case(

                        (available == 0, 1),

                        else_=0

                    )

                ),

                0

            ).label("out_of_stock_records")

        )

        .select_from(Inventory)

        .join(
            Product,
            Inventory.product_id == Product.id
        )

        .join(
            Warehouse,
            Inventory.warehouse_id == Warehouse.id
        )

        .where(
            Product.is_active.is_(True),
            Warehouse.is_active.is_(True)
        )

    )

    result = db.execute(
        statement
    ).mappings().one()

    return InventorySummaryResponse(
        **result
    )


# ======================================
# 16. VALIDATE STOCK QUANTITY
# ======================================

def validate_stock_quantity(
    quantity: int
):

    if (

        type(quantity) is not int or

        quantity <= 0 or

        quantity > MAX_STOCK_QUANTITY

    ):

        raise InvalidStockQuantityError(
            "Stock quantity must be a valid positive integer"
        )


# ======================================
# 17. VALIDATE ACTIVE MASTER DATA
# ======================================

def validate_active_master_data(
    db: Session,
    product_id: int,
    warehouse_id: int
):

    product = get_product(

        db,

        product_id,

        lock=True

    )

    warehouse = get_warehouse(

        db,

        warehouse_id,

        lock=True

    )

    if not product.is_active:

        raise InactiveMasterDataError(
            "Product is inactive"
        )

    if not warehouse.is_active:

        raise InactiveMasterDataError(
            "Warehouse is inactive"
        )


def validate_active_master_data_batch(
    db: Session,
    product_ids: list[int],
    warehouse_id: int
):
    """Lock products in sorted ID order before locking warehouse to prevent AB-BA deadlocks."""

    for product_id in sorted(set(product_ids)):

        product = get_product(
            db,
            product_id,
            lock=True
        )

        if not product.is_active:

            raise InactiveMasterDataError(
                "Product is inactive"
            )

    warehouse = get_warehouse(
        db,
        warehouse_id,
        lock=True
    )

    if not warehouse.is_active:

        raise InactiveMasterDataError(
            "Warehouse is inactive"
        )


# ======================================
# 18. GET INVENTORY WITH ROW LOCK
# ======================================

def get_locked_inventory(
    db: Session,
    product_id: int,
    warehouse_id: int
):

    statement = (

        select(Inventory)

        .where(

            Inventory.product_id == product_id,

            Inventory.warehouse_id == warehouse_id

        )

        .with_for_update()

        .execution_options(
            populate_existing=True
        )

    )

    inventory = db.execute(
        statement
    ).scalar_one_or_none()

    if inventory is None:

        raise InventoryNotFoundError(
            "Inventory record not found"
        )

    return inventory


# ======================================
# 19. GET OR CREATE INVENTORY RECORD
# ======================================

def get_or_create_inventory(
    db: Session,
    product_id: int,
    warehouse_id: int
):

    # MySQL atomic insert
    statement = insert(Inventory).values(

        product_id=product_id,

        warehouse_id=warehouse_id,

        physical_quantity=0,

        reserved_quantity=0

    )

    # Existing record must not be overwritten
    statement = statement.on_duplicate_key_update(

        id=Inventory.id

    )

    db.execute(statement)

    # Lock inventory row
    return get_locked_inventory(

        db,

        product_id,

        warehouse_id

    )


# ======================================
# 20. RECEIVE STOCK
# ======================================

def receive_stock(
    db: Session,
    product_id: int,
    warehouse_id: int,
    quantity: int,
    validate_master_data: bool = True
):

    validate_stock_quantity(quantity)

    if validate_master_data:

        validate_active_master_data(

            db,

            product_id,

            warehouse_id

        )

    inventory = get_or_create_inventory(

        db,

        product_id,

        warehouse_id

    )

    new_quantity = (

        inventory.physical_quantity +

        quantity

    )

    if new_quantity > MAX_STOCK_QUANTITY:

        raise InvalidStockQuantityError(
            "Maximum stock quantity exceeded"
        )

    # Increase physical quantity
    inventory.physical_quantity = new_quantity

    db.flush()

    return inventory


# ======================================
# SALES INVENTORY TRANSACTION HELPERS
# ======================================

class SalesInventoryError(Exception):

    pass


def _validate_sales_quantity(quantity: int):

    try:

        validate_stock_quantity(quantity)

    except InvalidStockQuantityError as error:

        raise SalesInventoryError(str(error)) from None


def lock_sales_inventory(
    db,
    product_id,
    warehouse_id
):

    statement = (

        select(Inventory)

        .where(
            Inventory.product_id == product_id,
            Inventory.warehouse_id == warehouse_id
        )

        .with_for_update()

        .execution_options(populate_existing=True)

    )

    inventory = db.execute(
        statement
    ).scalar_one_or_none()

    if inventory is None:

        raise SalesInventoryError(
            "Inventory record not found"
        )

    return inventory


# ======================================
# RESERVE STOCK
# ======================================

def reserve_sales_stock(
    db,
    product_id,
    warehouse_id,
    quantity,
    validate_master_data: bool = True
):

    _validate_sales_quantity(quantity)

    if validate_master_data:

        validate_active_master_data(
            db,
            product_id,
            warehouse_id
        )

    inventory = lock_sales_inventory(
        db,
        product_id,
        warehouse_id
    )

    available = (
        inventory.physical_quantity -
        inventory.reserved_quantity
    )

    if quantity > available:

        raise SalesInventoryError(
            f"Insufficient stock. Available: {available}"
        )

    inventory.reserved_quantity += quantity

    db.flush()

    return inventory


# ======================================
# RELEASE RESERVED STOCK
# ======================================

def release_sales_stock(
    db,
    product_id,
    warehouse_id,
    quantity
):

    _validate_sales_quantity(quantity)

    inventory = lock_sales_inventory(
        db,
        product_id,
        warehouse_id
    )

    if quantity > inventory.reserved_quantity:

        raise SalesInventoryError(
            "Invalid reservation release quantity"
        )

    inventory.reserved_quantity -= quantity

    db.flush()

    return inventory


# ======================================
# DISPATCH RESERVED STOCK
# ======================================

def dispatch_sales_stock(
    db,
    product_id,
    warehouse_id,
    quantity
):

    _validate_sales_quantity(quantity)

    inventory = lock_sales_inventory(
        db,
        product_id,
        warehouse_id
    )

    if (
        quantity > inventory.reserved_quantity
        or quantity > inventory.physical_quantity
    ):

        raise SalesInventoryError(
            "Insufficient reserved or physical stock"
        )

    inventory.physical_quantity -= quantity

    inventory.reserved_quantity -= quantity

    db.flush()

    return inventory