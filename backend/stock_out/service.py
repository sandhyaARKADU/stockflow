# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import hashlib
import json

from uuid import uuid4
from datetime import timezone

from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError

from models.sales_order import SalesOrder
from models.sales_order_item import SalesOrderItem
from models.stock_dispatch import StockDispatch
from models.stock_dispatch_item import StockDispatchItem

from inventory.service import dispatch_sales_stock

from sales_orders.service import (
    get_sales_order,
    record_sales_movement,
    SalesStatusError
)

from stock_out.schemas import (
    StockDispatchResponse,
    DispatchItemResponse,
    StockDispatchListResponse,
    PendingDispatchItem,
    EligibleOrderResponse,
    EligibleOrderListResponse
)


# ======================================
# 2. BUSINESS EXCEPTIONS
# ======================================

class DispatchValidationError(Exception):

    pass


class DispatchNotFoundError(Exception):

    pass


class DuplicateDispatchError(Exception):

    pass


# ======================================
# 3. GENERATE DISPATCH NUMBER
# ======================================

def generate_dispatch_number():

    return f"OUT-{uuid4().hex.upper()}"


# ======================================
# 4. GENERATE REQUEST HASH
# ======================================

def generate_request_hash(data):

    payload = data.model_dump(mode="json")

    payload["items"] = sorted(

        payload["items"],

        key=lambda item: item["sales_order_item_id"]

    )

    serialized = json.dumps(

        payload,

        sort_keys=True,

        separators=(",", ":")

    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


# ======================================
# 5. GET EXISTING DISPATCH
# ======================================

def get_existing_dispatch(
    db,
    user_id,
    key,
    lock=False
):

    statement = (
        select(StockDispatch)
        .options(
            selectinload(StockDispatch.sales_order),
            selectinload(StockDispatch.warehouse),
            selectinload(StockDispatch.items).selectinload(
                StockDispatchItem.product
            )
        )
        .where(
            StockDispatch.dispatched_by == user_id,
            StockDispatch.idempotency_key == key
        )
    )

    if lock:

        statement = (
            statement
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 6. BUILD DISPATCH RESPONSE
# ======================================

def build_dispatch_response(dispatch):

    dispatched_at = dispatch.dispatched_at

    if dispatched_at.tzinfo is None:

        dispatched_at = dispatched_at.replace(
            tzinfo=timezone.utc
        )

    return StockDispatchResponse(

        id=dispatch.id,

        dispatch_number=dispatch.dispatch_number,

        sales_order_id=dispatch.sales_order_id,

        order_number=dispatch.sales_order.order_number,

        warehouse_id=dispatch.warehouse_id,

        warehouse_name=dispatch.warehouse.warehouse_name,

        dispatched_by=dispatch.dispatched_by,

        dispatched_at=dispatched_at,

        delivery_reference=dispatch.delivery_reference,

        notes=dispatch.notes,

        items=[

            DispatchItemResponse(

                id=item.id,

                sales_order_item_id=item.sales_order_item_id,

                product_id=item.product_id,

                product_name=item.product.product_name,

                dispatched_quantity=item.dispatched_quantity

            )

            for item in dispatch.items

        ]

    )


# ======================================
# 7. VALIDATE REPEATED REQUEST
# ======================================

def validate_existing_dispatch(
    dispatch,
    request_hash
):

    if dispatch.request_hash != request_hash:

        raise DuplicateDispatchError(
            "Idempotency key used with different data"
        )

    return build_dispatch_response(dispatch)


# ======================================
# 8. VALIDATE DISPATCH ITEMS
# ======================================

def validate_dispatch_items(order, data):

    order_items = {
        item.id: item
        for item in order.items
    }

    validated = []

    for requested_item in data.items:

        order_item = order_items.get(
            requested_item.sales_order_item_id
        )

        if order_item is None:

            raise DispatchValidationError(
                "Item does not belong to sales order"
            )

        if (
            requested_item.dispatched_quantity
            > order_item.pending_quantity
        ):

            raise DispatchValidationError(
                "Dispatch quantity exceeds pending quantity"
            )

        validated.append(
            (order_item, requested_item)
        )

    return sorted(
        validated,
        key=lambda pair: pair[0].product_id
    )


# ======================================
# 9. UPDATE SALES ORDER STATUS
# ======================================

def update_dispatch_status(order):

    if all(

        item.dispatched_quantity
        == item.ordered_quantity

        for item in order.items

    ):

        order.status = "DISPATCHED"

    else:

        order.status = "PARTIALLY_DISPATCHED"


# ======================================
# 10. CREATE STOCK DISPATCH
# ======================================

def create_stock_dispatch(
    db,
    data,
    user_id,
    idempotency_key
):

    request_hash = generate_request_hash(data)

    try:

        existing = get_existing_dispatch(
            db,
            user_id,
            idempotency_key
        )

        if existing:

            response = validate_existing_dispatch(
                existing,
                request_hash
            )

            db.commit()

            return response

        # Lock sales order and order items
        order = get_sales_order(
            db,
            data.sales_order_id,
            lock=True
        )

        # Check again after acquiring order lock
        existing = get_existing_dispatch(

            db,

            user_id,

            idempotency_key,

            lock=True

        )

        if existing:

            response = validate_existing_dispatch(
                existing,
                request_hash
            )

            db.commit()

            return response

        if order.status not in (

            "CONFIRMED",

            "PARTIALLY_DISPATCHED"

        ):

            raise SalesStatusError(
                "Sales order is not eligible for dispatch"
            )

        validated_items = validate_dispatch_items(
            order,
            data
        )

        dispatch = StockDispatch(

            dispatch_number=generate_dispatch_number(),

            sales_order_id=order.id,

            warehouse_id=order.warehouse_id,

            dispatched_by=user_id,

            idempotency_key=idempotency_key,

            request_hash=request_hash,

            delivery_reference=data.delivery_reference,

            notes=data.notes,

            items=[]

        )

        db.add(dispatch)

        db.flush()

        for order_item, requested_item in validated_items:

            quantity = requested_item.dispatched_quantity

            # Save dispatch item
            dispatch.items.append(

                StockDispatchItem(

                    sales_order_item_id=order_item.id,

                    product_id=order_item.product_id,

                    dispatched_quantity=quantity

                )

            )

            # Reduce physical and reserved stock
            inventory = dispatch_sales_stock(

                db=db,

                product_id=order_item.product_id,

                warehouse_id=order.warehouse_id,

                quantity=quantity

            )

            order_item.dispatched_quantity += quantity

            # Save stock movement
            record_sales_movement(

                db,

                inventory,

                "SALES_DISPATCH",

                -quantity,

                -quantity,

                "STOCK_DISPATCH",

                dispatch.id,

                user_id

            )

        update_dispatch_status(order)

        db.flush()

        db.refresh(dispatch)

        response = build_dispatch_response(dispatch)

        db.commit()

        return response

    except IntegrityError:

        db.rollback()

        existing = get_existing_dispatch(
            db,
            user_id,
            idempotency_key
        )

        if existing:

            response = validate_existing_dispatch(
                existing,
                request_hash
            )

            db.commit()

            return response

        raise

    except Exception:

        db.rollback()

        raise


# ======================================
# 11. GET ELIGIBLE SALES ORDERS
# ======================================

def get_eligible_orders(
    db,
    page=1,
    page_size=20
):

    condition = SalesOrder.status.in_([

        "CONFIRMED",

        "PARTIALLY_DISPATCHED"

    ])

    total = db.execute(

        select(func.count(SalesOrder.id))

        .where(condition)

    ).scalar_one()

    orders = db.execute(

        select(SalesOrder)

        .options(
            selectinload(SalesOrder.customer),
            selectinload(SalesOrder.warehouse)
        )

        .where(condition)

        .order_by(SalesOrder.id.desc())

        .offset((page - 1) * page_size)

        .limit(page_size)

    ).scalars().all()

    return EligibleOrderListResponse(

        items=[

            EligibleOrderResponse(

                id=order.id,

                order_number=order.order_number,

                customer_name=order.customer.customer_name,

                warehouse_name=order.warehouse.warehouse_name,

                status=order.status

            )

            for order in orders

        ],

        total=total,

        page=page,

        page_size=page_size

    )


# ======================================
# 12. GET PENDING DISPATCH ITEMS
# ======================================

def get_pending_dispatch_items(db, order_id):

    order = get_sales_order(
        db,
        order_id
    )

    if order.status not in (

        "CONFIRMED",

        "PARTIALLY_DISPATCHED"

    ):

        raise SalesStatusError(
            "Order is not eligible for dispatch"
        )

    items = db.execute(
        select(SalesOrderItem)
        .options(selectinload(SalesOrderItem.product))
        .where(SalesOrderItem.sales_order_id == order.id)
        .order_by(SalesOrderItem.id.asc())
    ).scalars().all()

    return [

        PendingDispatchItem(

            sales_order_item_id=item.id,

            product_id=item.product_id,

            product_name=item.product.product_name,

            ordered_quantity=item.ordered_quantity,

            dispatched_quantity=item.dispatched_quantity,

            pending_quantity=item.pending_quantity

        )

        for item in items

        if item.pending_quantity > 0

    ]


# ======================================
# 13. GET ALL STOCK DISPATCHES
# ======================================

def get_all_dispatches(
    db,
    page=1,
    page_size=20
):

    total = db.execute(

        select(func.count(StockDispatch.id))

    ).scalar_one()

    dispatches = db.execute(

        select(StockDispatch)

        .options(
            selectinload(StockDispatch.sales_order),
            selectinload(StockDispatch.warehouse),
            selectinload(StockDispatch.items).selectinload(StockDispatchItem.product)
        )

        .order_by(StockDispatch.id.desc())

        .offset((page - 1) * page_size)

        .limit(page_size)

    ).scalars().all()

    return StockDispatchListResponse(

        items=[

            build_dispatch_response(dispatch)

            for dispatch in dispatches

        ],

        total=total,

        page=page,

        page_size=page_size

    )


# ======================================
# 14. GET DISPATCH DETAILS
# ======================================

def get_dispatch_details(db, dispatch_id):

    dispatch = db.execute(
        select(StockDispatch)
        .options(
            selectinload(StockDispatch.sales_order),
            selectinload(StockDispatch.warehouse),
            selectinload(StockDispatch.items).selectinload(StockDispatchItem.product)
        )
        .where(StockDispatch.id == dispatch_id)
    ).scalar_one_or_none()

    if dispatch is None:

        raise DispatchNotFoundError(
            "Stock dispatch not found"
        )

    return build_dispatch_response(dispatch)