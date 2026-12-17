# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import timezone

from sqlalchemy import select, func, or_

from sqlalchemy.orm import Session, joinedload

from sqlalchemy.exc import IntegrityError

from core.database import has_committed_match
from models.product import Product
from models.category import Category
from models.supplier import Supplier
from models.inventory import Inventory
from models.purchase_order import PurchaseOrder
from models.purchase_order_item import PurchaseOrderItem
from models.sales_order import SalesOrder
from models.sales_order_item import SalesOrderItem

from products.schemas import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListResponse
)


# ======================================
# 2. CUSTOM BUSINESS EXCEPTIONS
# ======================================

class ProductNotFoundError(Exception):

    pass


class DuplicateProductError(Exception):

    pass


class InvalidCategoryError(Exception):

    pass


class InvalidSupplierError(Exception):

    pass


class ProductDeactivationError(Exception):

    pass


# ======================================
# 3. BUILD PRODUCT RESPONSE
# ======================================

def build_product_response(
    product: Product,
    include_purchase_price: bool = False
) -> ProductResponse:

    created_at = product.created_at

    updated_at = product.updated_at

    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    if updated_at.tzinfo is None:

        updated_at = updated_at.replace(
            tzinfo=timezone.utc
        )

    return ProductResponse(

        id=product.id,

        sku=product.sku,

        product_name=product.product_name,

        barcode=product.barcode,

        category_id=product.category_id,

        category_name=product.category.name,

        supplier_id=product.supplier_id,

        supplier_name=(
            product.supplier.company_name
            if product.supplier
            else None
        ),

        description=product.description,

        purchase_price=(
            product.purchase_price
            if include_purchase_price
            else None
        ),

        selling_price=product.selling_price,

        unit=product.unit,

        reorder_level=product.reorder_level,

        is_active=product.is_active,

        created_at=created_at,

        updated_at=updated_at

    )


# ======================================
# 4. VALIDATE CATEGORY
# ======================================

def validate_category(
    db: Session,
    category_id: int
):

    statement = (
        select(Category)
        .where(Category.id == category_id)
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    category = db.execute(
        statement
    ).scalar_one_or_none()

    if category is None:

        raise InvalidCategoryError(
            "Category not found"
        )

    if not category.is_active:

        raise InvalidCategoryError(
            "Selected category is inactive"
        )

    return category


# ======================================
# 5. VALIDATE SUPPLIER
# ======================================

def validate_supplier(
    db: Session,
    supplier_id: int | None
):

    if supplier_id is None:

        return None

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

        raise InvalidSupplierError(
            "Supplier not found"
        )

    if not supplier.is_active:

        raise InvalidSupplierError(
            "Selected supplier is inactive"
        )

    return supplier


# ======================================
# 6. VALIDATE DUPLICATE SKU
# ======================================

def validate_duplicate_sku(
    db: Session,
    sku: str,
    exclude_product_id: int | None = None
):

    statement = select(Product).where(
        Product.sku == sku
    )

    existing_product = db.execute(
        statement
    ).scalar_one_or_none()

    if (
        existing_product is not None
        and existing_product.id != exclude_product_id
    ):

        raise DuplicateProductError(
            "Product SKU already exists"
        )


# ======================================
# 7. VALIDATE DUPLICATE BARCODE
# ======================================

def validate_duplicate_barcode(
    db: Session,
    barcode: str | None,
    exclude_product_id: int | None = None
):

    if barcode is None:

        return

    statement = select(Product).where(
        Product.barcode == barcode
    )

    existing_product = db.execute(
        statement
    ).scalar_one_or_none()

    if (
        existing_product is not None
        and existing_product.id != exclude_product_id
    ):

        raise DuplicateProductError(
            "Product barcode already exists"
        )


# ======================================
# 8. GET PRODUCT BY ID
# ======================================

def get_product_by_id(
    db: Session,
    product_id: int
) -> Product:

    statement = (
        select(Product)
        .options(
            joinedload(Product.category),
            joinedload(Product.supplier)
        )
        .where(Product.id == product_id)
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
# 9. GET PRODUCT WITH ROW LOCK
# ======================================

def get_locked_product(
    db: Session,
    product_id: int
) -> Product:

    statement = (
        select(Product)
        .where(Product.id == product_id)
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

        raise DuplicateProductError(
            "Product SKU or barcode already exists"
        ) from None

    raise error


# ======================================
# 11. CREATE PRODUCT
# ======================================

def create_product(
    db: Session,
    product_data: ProductCreate
) -> ProductResponse:

    try:

        # Validate unique SKU
        validate_duplicate_sku(
            db,
            product_data.sku
        )

        # Validate unique barcode
        validate_duplicate_barcode(
            db,
            product_data.barcode
        )

        # Validate category
        category = validate_category(
            db,
            product_data.category_id
        )

        # Validate supplier
        supplier = validate_supplier(
            db,
            product_data.supplier_id
        )

        # Create product object
        new_product = Product(

            sku=product_data.sku,

            product_name=product_data.product_name,

            barcode=product_data.barcode,

            category=category,

            supplier=supplier,

            description=product_data.description,

            purchase_price=product_data.purchase_price,

            selling_price=product_data.selling_price,

            unit=product_data.unit,

            reorder_level=product_data.reorder_level,

            is_active=True

        )

        # Add product to database
        db.add(new_product)

        # Execute INSERT
        db.flush()

        # Retrieve generated values
        db.refresh(new_product)

        # Build response
        response = build_product_response(
            new_product,
            include_purchase_price=True
        )

        # Save product permanently
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(db, error)

    except Exception:

        db.rollback()

        raise


# ======================================
# 12. GET ALL PRODUCTS
# ======================================

def get_all_products(
    db: Session,
    search: str | None = None,
    category_id: int | None = None,
    supplier_id: int | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20,
    include_purchase_price: bool = False
) -> ProductListResponse:

    # Product query
    statement = select(Product).options(

        joinedload(Product.category),

        joinedload(Product.supplier)

    )

    # Count query
    count_statement = select(
        func.count(Product.id)
    )

    filters = []

    # Search by product name, SKU or barcode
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
                ),

                Product.barcode.icontains(
                    search_value,
                    autoescape=True
                )

            )

        )

    # Filter by category
    if category_id is not None:

        filters.append(
            Product.category_id == category_id
        )

    # Filter by supplier
    if supplier_id is not None:

        filters.append(
            Product.supplier_id == supplier_id
        )

    # Filter by status
    if is_active is not None:

        filters.append(
            Product.is_active == is_active
        )

    # Apply filters
    if filters:

        statement = statement.where(*filters)

        count_statement = count_statement.where(
            *filters
        )

    # Count matching products
    total = db.execute(
        count_statement
    ).scalar_one()

    # Apply pagination
    offset = (page - 1) * page_size

    statement = (

        statement

        .order_by(Product.id.desc())

        .offset(offset)

        .limit(page_size)

    )

    # Execute SELECT
    products = db.execute(
        statement
    ).scalars().all()

    # Build product responses
    items = [

        build_product_response(
            product,
            include_purchase_price
        )

        for product in products

    ]

    return ProductListResponse(

        items=items,

        total=total,

        page=page,

        page_size=page_size

    )


# ======================================
# 13. UPDATE PRODUCT
# ======================================

def update_product(
    db: Session,
    product_id: int,
    product_data: ProductUpdate
) -> ProductResponse:

    try:

        # Retrieve product with row lock
        product = get_locked_product(
            db,
            product_id
        )

        # Validate SKU
        validate_duplicate_sku(
            db,
            product_data.sku,
            product_id
        )

        # Validate barcode
        validate_duplicate_barcode(
            db,
            product_data.barcode,
            product_id
        )

        # Validate category
        category = validate_category(
            db,
            product_data.category_id
        )

        # Validate supplier
        supplier = validate_supplier(
            db,
            product_data.supplier_id
        )

        # Update product information
        product.sku = product_data.sku

        product.product_name = (
            product_data.product_name
        )

        product.barcode = product_data.barcode

        product.category = category

        product.supplier = supplier

        product.description = (
            product_data.description
        )

        product.purchase_price = (
            product_data.purchase_price
        )

        product.selling_price = (
            product_data.selling_price
        )

        product.unit = product_data.unit

        product.reorder_level = (
            product_data.reorder_level
        )

        # Execute UPDATE
        db.flush()

        db.refresh(product)

        response = build_product_response(
            product,
            include_purchase_price=True
        )

        # Save changes
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(db, error)

    except Exception:

        db.rollback()

        raise


# ======================================
# 14. ACTIVATE PRODUCT
# ======================================

def activate_product(
    db: Session,
    product_id: int
) -> ProductResponse:

    try:

        product = get_locked_product(
            db,
            product_id
        )

        # Validate related master data
        validate_category(
            db,
            product.category_id
        )

        validate_supplier(
            db,
            product.supplier_id
        )

        # Activate product
        product.is_active = True

        db.flush()

        db.refresh(product)

        response = build_product_response(
            product,
            include_purchase_price=True
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 15. DEACTIVATE PRODUCT
# ======================================

def deactivate_product(
    db: Session,
    product_id: int
) -> ProductResponse:

    try:

        product = get_locked_product(
            db,
            product_id
        )

        # Lock Inventory after Product (matches global Product -> Warehouse -> Inventory order)
        has_stock = db.execute(
            select(Inventory.id)
            .where(
                Inventory.product_id == product_id,
                or_(
                    Inventory.physical_quantity > 0,
                    Inventory.reserved_quantity > 0
                )
            )
            .limit(1)
            .with_for_update()
        ).scalar_one_or_none()

        if has_stock is not None:

            raise ProductDeactivationError(
                "Cannot deactivate product with active or reserved stock"
            )

        if has_committed_match(
            db,
            select(PurchaseOrderItem.id)
            .join(
                PurchaseOrder,
                PurchaseOrderItem.purchase_order_id == PurchaseOrder.id
            )
            .where(
                PurchaseOrderItem.product_id == product_id,
                PurchaseOrder.status.in_(
                    ("DRAFT", "APPROVED", "PARTIALLY_RECEIVED")
                )
            )
            .limit(1)
        ):

            raise ProductDeactivationError(
                "Cannot deactivate product with open purchase orders"
            )

        if has_committed_match(
            db,
            select(SalesOrderItem.id)
            .join(
                SalesOrder,
                SalesOrderItem.sales_order_id == SalesOrder.id
            )
            .where(
                SalesOrderItem.product_id == product_id,
                SalesOrder.status.in_(
                    ("DRAFT", "CONFIRMED", "PARTIALLY_DISPATCHED")
                )
            )
            .limit(1)
        ):

            raise ProductDeactivationError(
                "Cannot deactivate product with open sales orders"
            )

        product.is_active = False

        db.flush()

        db.refresh(product)

        response = build_product_response(
            product,
            include_purchase_price=True
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise
