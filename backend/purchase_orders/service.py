# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.attributes import set_committed_value

from models.purchase_order import PurchaseOrder
from models.purchase_order_item import PurchaseOrderItem

from models.supplier import Supplier
from models.warehouse import Warehouse
from models.product import Product

from purchase_orders.schemas import (
    PurchaseOrderCreate,
    PurchaseOrderUpdate,
    PurchaseOrderResponse,
    PurchaseItemResponse,
    PurchaseOrderListResponse
)


# ======================================
# 2. BUSINESS EXCEPTIONS
# ======================================

class PurchaseNotFoundError(Exception):

    pass


class PurchaseValidationError(Exception):

    pass


class PurchaseStatusError(Exception):

    pass


# ======================================
# 3. GENERATE ORDER NUMBER
# ======================================

def generate_order_number():

    return f"PO-{uuid4().hex.upper()}"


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

    statement = (
        select(model)
        .where(model.id == record_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    record = db.execute(
        statement
    ).scalar_one_or_none()

    if record is None:

        raise PurchaseValidationError(
            f"{model.__name__} not found"
        )

    if not record.is_active:

        raise PurchaseValidationError(
            f"{model.__name__} is inactive"
        )

    return record


# ======================================
# 6. VALIDATE PURCHASE MASTER DATA
# ======================================

def validate_purchase_data(db, data):

    # Lock products in consistent ID order
    for item in sorted(
        data.items,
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
        data.warehouse_id
    )

    get_active_record(
        db,
        Supplier,
        data.supplier_id
    )


# ======================================
# 7. GET PURCHASE ORDER
# ======================================

def get_purchase_order(
    db: Session,
    order_id: int,
    lock: bool = False
):

    statement = select(PurchaseOrder).where(
        PurchaseOrder.id == order_id
    )

    if lock:

        statement = (
            statement
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    else:

        statement = statement.options(
            selectinload(PurchaseOrder.supplier),
            selectinload(PurchaseOrder.warehouse),
            selectinload(PurchaseOrder.items).selectinload(
                PurchaseOrderItem.product
            )
        )

    order = db.execute(
        statement
    ).scalar_one_or_none()

    if order is None:

        raise PurchaseNotFoundError(
            "Purchase order not found"
        )

    if lock:

        # Perform a current locking read on child items so InnoDB REPEATABLE READ
        # cannot serve a stale pre-lock snapshot of received_quantity.
        items = db.execute(
            select(PurchaseOrderItem)
            .where(
                PurchaseOrderItem.purchase_order_id == order.id
            )
            .order_by(PurchaseOrderItem.product_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalars().all()

        set_committed_value(order, "items", items)

    return order


# ======================================
# 8. BUILD PURCHASE RESPONSE
# ======================================

def build_purchase_response(order):

    created_at = order.created_at

    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    return PurchaseOrderResponse(

        id=order.id,

        order_number=order.order_number,

        supplier_id=order.supplier_id,

        supplier_name=order.supplier.company_name,

        warehouse_id=order.warehouse_id,

        warehouse_name=order.warehouse.warehouse_name,

        order_date=order.order_date,

        expected_delivery_date=order.expected_delivery_date,

        total_amount=order.total_amount,

        status=order.status,

        notes=order.notes,

        created_by=order.created_by,

        created_at=created_at,

        items=[

            PurchaseItemResponse(

                id=item.id,

                product_id=item.product_id,

                product_name=item.product.product_name,

                ordered_quantity=item.ordered_quantity,

                received_quantity=item.received_quantity,

                pending_quantity=item.pending_quantity,

                unit_price=item.unit_price,

                line_total=item.line_total

            )

            for item in order.items

        ]

    )


# ======================================
# 9. BUILD PURCHASE ITEMS
# ======================================

def build_purchase_items(data):

    items = []

    total_amount = Decimal("0.00")

    for item in data.items:

        line_total = calculate_line_total(

            item.ordered_quantity,

            item.unit_price

        )

        total_amount += line_total

        items.append(

            PurchaseOrderItem(

                product_id=item.product_id,

                ordered_quantity=item.ordered_quantity,

                received_quantity=0,

                unit_price=item.unit_price,

                line_total=line_total

            )

        )

    if total_amount > Decimal("9999999999999999.99"):

        raise PurchaseValidationError(
            "Maximum purchase amount exceeded"
        )

    return items, total_amount


# ======================================
# 10. CREATE PURCHASE ORDER
# ======================================

def create_purchase_order(
    db: Session,
    data: PurchaseOrderCreate,
    user_id: int
):

    try:

        validate_purchase_data(db, data)

        items, total_amount = build_purchase_items(data)

        order = PurchaseOrder(

            order_number=generate_order_number(),

            supplier_id=data.supplier_id,

            warehouse_id=data.warehouse_id,

            order_date=data.order_date,

            expected_delivery_date=data.expected_delivery_date,

            notes=data.notes,

            total_amount=total_amount,

            status="DRAFT",

            created_by=user_id,

            items=items

        )

        db.add(order)

        db.flush()

        db.refresh(order)

        response = build_purchase_response(order)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 11. GET ALL PURCHASE ORDERS
# ======================================

def get_all_purchase_orders(
    db: Session,
    status=None,
    page=1,
    page_size=20
):

    statement = select(PurchaseOrder).options(

        selectinload(PurchaseOrder.supplier),

        selectinload(PurchaseOrder.warehouse),

        selectinload(
            PurchaseOrder.items
        ).selectinload(
            PurchaseOrderItem.product
        )

    )

    count_statement = select(
        func.count(PurchaseOrder.id)
    )

    if status:

        statement = statement.where(
            PurchaseOrder.status == status
        )

        count_statement = count_statement.where(
            PurchaseOrder.status == status
        )

    total = db.execute(
        count_statement
    ).scalar_one()

    records = db.execute(

        statement
        .order_by(PurchaseOrder.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)

    ).scalars().all()

    return PurchaseOrderListResponse(

        items=[
            build_purchase_response(order)
            for order in records
        ],

        total=total,

        page=page,

        page_size=page_size

    )


# ======================================
# 12. GET PURCHASE ORDER DETAILS
# ======================================

def get_purchase_details(db, order_id):

    order = get_purchase_order(db, order_id)

    return build_purchase_response(order)


# ======================================
# 13. UPDATE DRAFT PURCHASE ORDER
# ======================================

def update_purchase_order(
    db: Session,
    order_id: int,
    data: PurchaseOrderUpdate
):

    try:

        order = get_purchase_order(
            db,
            order_id,
            lock=True
        )

        if order.status != "DRAFT":

            raise PurchaseStatusError(
                "Only draft orders can be edited"
            )

        validate_purchase_data(db, data)

        items, total_amount = build_purchase_items(data)

        # Remove old draft items
        order.items.clear()

        db.flush()

        # Update order details
        order.supplier_id = data.supplier_id

        order.warehouse_id = data.warehouse_id

        order.order_date = data.order_date

        order.expected_delivery_date = (
            data.expected_delivery_date
        )

        order.notes = data.notes

        order.total_amount = total_amount

        order.items = items

        db.flush()

        db.refresh(order)

        response = build_purchase_response(order)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 14. APPROVE PURCHASE ORDER
# ======================================

def approve_purchase_order(
    db: Session,
    order_id: int,
    user_id: int
):

    try:

        order = get_purchase_order(
            db,
            order_id,
            lock=True
        )

        # Safe repeat approval
        if order.status == "APPROVED":

            response = build_purchase_response(order)

            db.commit()

            return response

        if order.status != "DRAFT":

            raise PurchaseStatusError(
                "Only draft orders can be approved"
            )

        validate_purchase_data(db, order)

        order.status = "APPROVED"

        order.approved_by = user_id

        order.approved_at = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        db.flush()

        response = build_purchase_response(order)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 15. CANCEL PURCHASE ORDER
# ======================================

def cancel_purchase_order(
    db: Session,
    order_id: int
):

    try:

        order = get_purchase_order(
            db,
            order_id,
            lock=True
        )

        if order.status not in (
            "DRAFT",
            "APPROVED",
            "CANCELLED"
        ):

            raise PurchaseStatusError(
                "Orders with received stock cannot be cancelled"
            )

        if any(
            item.received_quantity > 0
            for item in order.items
        ):

            raise PurchaseStatusError(
                "Stock has already been received"
            )

        order.status = "CANCELLED"

        db.flush()

        response = build_purchase_response(order)

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise
