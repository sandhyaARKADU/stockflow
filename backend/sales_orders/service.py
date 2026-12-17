# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from models.sales_order import SalesOrder
from models.sales_order_item import SalesOrderItem

from models.customer import Customer
from models.warehouse import Warehouse
from models.product import Product
from models.stock_movement import StockMovement

from inventory.service import (
    reserve_sales_stock,
    release_sales_stock
)

from sales_orders.schemas import (
    SalesOrderResponse,
    SalesItemResponse,
    SalesOrderListResponse
)


# ======================================
# 2. BUSINESS EXCEPTIONS
# ======================================

class SalesNotFoundError(Exception):

    pass


class SalesValidationError(Exception):

    pass


class SalesStatusError(Exception):

    pass


# ======================================
# 3. GENERATE ORDER NUMBER
# ======================================

def generate_sales_order_number():

    return f"SO-{uuid4().hex.upper()}"


# ======================================
# 4. CALCULATE LINE TOTAL
# ======================================

def calculate_line_total(quantity, unit_price):

    return (
        Decimal(quantity) * Decimal(unit_price)
    ).quantize(Decimal("0.01"))


# ======================================
# 5. GET ACTIVE MASTER RECORD
# ======================================

def get_active_record(db, model, record_id):

    record = db.execute(

        select(model)

        .where(model.id == record_id)

        .with_for_update()

        .execution_options(populate_existing=True)

    ).scalar_one_or_none()

    if record is None:

        raise SalesValidationError(
            f"{model.__name__} not found"
        )

    if not record.is_active:

        raise SalesValidationError(
            f"{model.__name__} is inactive"
        )

    return record


# ======================================
# 6. GET SALES ORDER
# ======================================

def get_sales_order(
    db,
    order_id,
    lock=False
):

    statement = select(SalesOrder).where(
        SalesOrder.id == order_id
    )

    if lock:

        statement = (

            statement.with_for_update()

            .execution_options(
                populate_existing=True
            )

        )

    else:

        statement = statement.options(
            selectinload(SalesOrder.customer),
            selectinload(SalesOrder.warehouse),
            selectinload(SalesOrder.items).selectinload(
                SalesOrderItem.product
            )
        )

    order = db.execute(
        statement
    ).scalar_one_or_none()

    if order is None:

        raise SalesNotFoundError(
            "Sales order not found"
        )

    if lock:

        # Current locking read of order items
        items = db.execute(

            select(SalesOrderItem)

            .where(
                SalesOrderItem.sales_order_id == order.id
            )

            .order_by(SalesOrderItem.product_id)

            .with_for_update()

            .execution_options(populate_existing=True)

        ).scalars().all()

        from sqlalchemy.orm.attributes import (
            set_committed_value
        )

        set_committed_value(order, "items", items)

    return order


# ======================================
# 7. BUILD SALES RESPONSE
# ======================================

def build_sales_response(order):

    created_at = order.created_at

    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    return SalesOrderResponse(

        id=order.id,

        order_number=order.order_number,

        customer_id=order.customer_id,

        customer_name=order.customer.customer_name,

        warehouse_id=order.warehouse_id,

        warehouse_name=order.warehouse.warehouse_name,

        order_date=order.order_date,

        total_amount=order.total_amount,

        status=order.status,

        notes=order.notes,

        created_by=order.created_by,

        created_at=created_at,

        items=[

            SalesItemResponse(

                id=item.id,

                product_id=item.product_id,

                product_name=item.product.product_name,

                ordered_quantity=item.ordered_quantity,

                dispatched_quantity=item.dispatched_quantity,

                pending_quantity=item.pending_quantity,

                unit_price=item.unit_price,

                line_total=item.line_total

            )

            for item in order.items

        ]

    )


# ======================================
# 8. VALIDATE MASTER DATA AND BUILD ITEMS
# ======================================

def build_sales_items(db, data):

    items = []

    total_amount = Decimal("0.00")

    for requested_item in sorted(
        data.items,
        key=lambda item: item.product_id
    ):

        product = get_active_record(
            db,
            Product,
            requested_item.product_id
        )

        # Authoritative price from database
        unit_price = Decimal(product.selling_price)

        line_total = calculate_line_total(
            requested_item.ordered_quantity,
            unit_price
        )

        if (
            unit_price < 0
            or line_total > Decimal("9999999999999999.99")
        ):

            raise SalesValidationError(
                "Invalid sales price or amount"
            )

        total_amount += line_total

        items.append(

            SalesOrderItem(

                product_id=product.id,

                ordered_quantity=(
                    requested_item.ordered_quantity
                ),

                dispatched_quantity=0,

                unit_price=unit_price,

                line_total=line_total

            )

        )

    get_active_record(
        db,
        Warehouse,
        data.warehouse_id
    )

    get_active_record(
        db,
        Customer,
        data.customer_id
    )

    if total_amount > Decimal("9999999999999999.99"):

        raise SalesValidationError(
            "Maximum sales amount exceeded"
        )

    return items, total_amount


# ======================================
# 9. CREATE SALES ORDER
# ======================================

def create_sales_order(
    db: Session,
    data,
    user_id
):

    try:

        items, total = build_sales_items(
            db,
            data
        )

        order = SalesOrder(

            order_number=generate_sales_order_number(),

            customer_id=data.customer_id,

            warehouse_id=data.warehouse_id,

            order_date=data.order_date,

            notes=data.notes,

            total_amount=total,

            status="DRAFT",

            created_by=user_id,

            items=items

        )

        db.add(order)

        db.flush()

        db.refresh(order)

        response = build_sales_response(order)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 10. GET ALL SALES ORDERS
# ======================================

def get_all_sales_orders(
    db,
    status=None,
    page=1,
    page_size=20
):

    statement = select(SalesOrder).options(

        selectinload(SalesOrder.customer),

        selectinload(SalesOrder.warehouse),

        selectinload(
            SalesOrder.items
        ).selectinload(
            SalesOrderItem.product
        )

    )

    count_statement = select(
        func.count(SalesOrder.id)
    )

    if status:

        statement = statement.where(
            SalesOrder.status == status
        )

        count_statement = count_statement.where(
            SalesOrder.status == status
        )

    total = db.execute(
        count_statement
    ).scalar_one()

    orders = db.execute(

        statement

        .order_by(SalesOrder.id.desc())

        .offset((page - 1) * page_size)

        .limit(page_size)

    ).scalars().all()

    return SalesOrderListResponse(

        items=[
            build_sales_response(order)
            for order in orders
        ],

        total=total,

        page=page,

        page_size=page_size

    )


# ======================================
# 11. GET SALES ORDER DETAILS
# ======================================

def get_sales_details(db, order_id):

    order = get_sales_order(db, order_id)

    return build_sales_response(order)


# ======================================
# 12. UPDATE DRAFT SALES ORDER
# ======================================

def update_sales_order(
    db,
    order_id,
    data
):

    try:

        order = get_sales_order(
            db,
            order_id,
            lock=True
        )

        if order.status != "DRAFT":

            raise SalesStatusError(
                "Only draft orders can be edited"
            )

        items, total = build_sales_items(
            db,
            data
        )

        order.items.clear()

        db.flush()

        order.customer_id = data.customer_id

        order.warehouse_id = data.warehouse_id

        order.order_date = data.order_date

        order.notes = data.notes

        order.total_amount = total

        order.items = items

        db.flush()

        db.refresh(order)

        response = build_sales_response(order)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 13. CREATE STOCK MOVEMENT
# ======================================

def record_sales_movement(
    db,
    inventory,
    movement_type,
    physical_delta,
    reserved_delta,
    reference_type,
    reference_id,
    user_id
):

    movement = StockMovement(

        product_id=inventory.product_id,

        warehouse_id=inventory.warehouse_id,

        movement_type=movement_type,

        physical_delta=physical_delta,

        reserved_delta=reserved_delta,

        physical_quantity_after=(
            inventory.physical_quantity
        ),

        reserved_quantity_after=(
            inventory.reserved_quantity
        ),

        reference_type=reference_type,

        reference_id=reference_id,

        created_by=user_id

    )

    db.add(movement)


# ======================================
# 14. CONFIRM SALES ORDER
# ======================================

def confirm_sales_order(
    db,
    order_id,
    user_id
):

    try:

        order = get_sales_order(
            db,
            order_id,
            lock=True
        )

        # Prevent duplicate reservation
        if order.status == "CONFIRMED":

            response = build_sales_response(order)

            db.commit()

            return response

        if order.status != "DRAFT":

            raise SalesStatusError(
                "Only draft orders can be confirmed"
            )

        if not order.items:

            raise SalesValidationError(
                "Order must contain products"
            )

        # Validate active products
        for item in sorted(
            order.items,
            key=lambda item: item.product_id
        ):

            get_active_record(
                db,
                Product,
                item.product_id
            )

        get_active_record(
            db,
            Warehouse,
            order.warehouse_id
        )

        get_active_record(
            db,
            Customer,
            order.customer_id
        )

        # Reserve every ordered product
        for item in sorted(
            order.items,
            key=lambda item: item.product_id
        ):

            inventory = reserve_sales_stock(

                db=db,

                product_id=item.product_id,

                warehouse_id=order.warehouse_id,

                quantity=item.ordered_quantity,

                validate_master_data=False

            )

            record_sales_movement(

                db,

                inventory,

                "SALES_RESERVATION",

                0,

                item.ordered_quantity,

                "SALES_ORDER",

                order.id,

                user_id

            )

        order.status = "CONFIRMED"

        order.confirmed_by = user_id

        order.confirmed_at = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        db.flush()

        response = build_sales_response(order)

        db.commit()

        return response

    except Exception:

        # Rollback all reservations if any item fails
        db.rollback()

        raise


# ======================================
# 15. CANCEL SALES ORDER
# ======================================

def cancel_sales_order(
    db,
    order_id,
    user_id
):

    try:

        order = get_sales_order(
            db,
            order_id,
            lock=True
        )

        if order.status not in (

            "DRAFT",

            "CONFIRMED",

            "CANCELLED"

        ):

            raise SalesStatusError(
                "Dispatched orders cannot be cancelled"
            )

        if any(
            item.dispatched_quantity > 0
            for item in order.items
        ):

            raise SalesStatusError(
                "Stock has already been dispatched"
            )

        # Release stock only for confirmed orders
        if order.status == "CONFIRMED":

            for item in sorted(
                order.items,
                key=lambda item: item.product_id
            ):

                inventory = release_sales_stock(

                    db=db,

                    product_id=item.product_id,

                    warehouse_id=order.warehouse_id,

                    quantity=item.ordered_quantity

                )

                record_sales_movement(

                    db,

                    inventory,

                    "SALES_RESERVATION_RELEASE",

                    0,

                    -item.ordered_quantity,

                    "SALES_ORDER",

                    order.id,

                    user_id

                )

        order.status = "CANCELLED"

        db.flush()

        response = build_sales_response(order)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise