# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import hashlib
import json

from uuid import uuid4
from datetime import timezone

from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.exc import IntegrityError

from models.purchase_order_item import PurchaseOrderItem
from models.stock_receipt import StockReceipt
from models.stock_receipt_item import StockReceiptItem
from models.stock_movement import StockMovement

from purchase_orders.service import (
    get_purchase_order,
    PurchaseStatusError
)

from inventory.service import (
    receive_stock,
    validate_active_master_data_batch
)

from stock_in.schemas import (
    StockReceiptCreate,
    StockReceiptResponse,
    StockReceiptItemResponse,
    PendingItemResponse,
    StockReceiptListResponse
)


# ======================================
# 2. BUSINESS EXCEPTIONS
# ======================================

class ReceiptValidationError(Exception):

    pass


class ReceiptNotFoundError(Exception):

    pass


class DuplicateReceiptError(Exception):

    pass


# ======================================
# 3. GENERATE RECEIPT NUMBER
# ======================================

def generate_receipt_number():

    return f"GRN-{uuid4().hex.upper()}"


# ======================================
# 4. GENERATE REQUEST HASH
# ======================================

def generate_request_hash(data):

    payload = data.model_dump(mode="json")

    payload["items"] = sorted(

        payload["items"],

        key=lambda item: item[
            "purchase_order_item_id"
        ]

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
# 5. GET EXISTING RECEIPT REQUEST
# ======================================

def get_existing_receipt(
    db,
    user_id,
    idempotency_key
):

    statement = (
        select(StockReceipt)
        .options(
            selectinload(StockReceipt.purchase_order),
            selectinload(StockReceipt.warehouse),
            selectinload(StockReceipt.items).selectinload(
                StockReceiptItem.product
            )
        )
        .where(
            StockReceipt.received_by == user_id,
            StockReceipt.idempotency_key == idempotency_key
        )
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 6. BUILD STOCK RECEIPT RESPONSE
# ======================================

def build_receipt_response(receipt):

    received_at = receipt.received_at

    if received_at.tzinfo is None:

        received_at = received_at.replace(
            tzinfo=timezone.utc
        )

    return StockReceiptResponse(

        id=receipt.id,

        receipt_number=receipt.receipt_number,

        purchase_order_id=receipt.purchase_order_id,

        order_number=receipt.purchase_order.order_number,

        warehouse_id=receipt.warehouse_id,

        warehouse_name=receipt.warehouse.warehouse_name,

        received_by=receipt.received_by,

        received_at=received_at,

        delivery_reference=receipt.delivery_reference,

        notes=receipt.notes,

        items=[

            StockReceiptItemResponse(

                id=item.id,

                purchase_order_item_id=(
                    item.purchase_order_item_id
                ),

                product_id=item.product_id,

                product_name=item.product.product_name,

                received_quantity=item.received_quantity

            )

            for item in receipt.items

        ]

    )


# ======================================
# 7. VALIDATE DUPLICATE REQUEST
# ======================================

def validate_existing_receipt(
    receipt,
    request_hash
):

    if receipt.request_hash != request_hash:

        raise DuplicateReceiptError(
            "Idempotency key already used "
            "with different receipt data"
        )

    return build_receipt_response(receipt)


# ======================================
# 8. VALIDATE RECEIPT ITEMS
# ======================================

def validate_receipt_items(order, data):

    order_items = {

        item.id: item

        for item in order.items

    }

    validated_items = []

    for requested_item in data.items:

        order_item = order_items.get(
            requested_item.purchase_order_item_id
        )

        if order_item is None:

            raise ReceiptValidationError(
                "Item does not belong to this purchase order"
            )

        if (
            requested_item.received_quantity
            > order_item.pending_quantity
        ):

            raise ReceiptValidationError(
                "Received quantity exceeds pending quantity"
            )

        validated_items.append(
            (order_item, requested_item)
        )

    # Consistent product lock ordering
    return sorted(

        validated_items,

        key=lambda pair: pair[0].product_id

    )


# ======================================
# 9. CREATE STOCK MOVEMENT
# ======================================

def create_stock_movement(
    db,
    receipt,
    inventory,
    quantity,
    user_id
):

    movement = StockMovement(

        product_id=inventory.product_id,

        warehouse_id=inventory.warehouse_id,

        movement_type="PURCHASE_RECEIPT",

        physical_delta=quantity,

        reserved_delta=0,

        physical_quantity_after=(
            inventory.physical_quantity
        ),

        reserved_quantity_after=(
            inventory.reserved_quantity
        ),

        reference_type="STOCK_RECEIPT",

        reference_id=receipt.id,

        created_by=user_id

    )

    db.add(movement)


# ======================================
# 10. UPDATE PURCHASE ORDER STATUS
# ======================================

def update_purchase_status(order):

    if all(

        item.received_quantity
        == item.ordered_quantity

        for item in order.items

    ):

        order.status = "RECEIVED"

    else:

        order.status = "PARTIALLY_RECEIVED"


# ======================================
# 11. CREATE STOCK RECEIPT
# ======================================

def create_stock_receipt(

    db: Session,

    data: StockReceiptCreate,

    user_id: int,

    idempotency_key: str

):

    request_hash = generate_request_hash(data)

    try:

        # Check repeated request
        existing = get_existing_receipt(

            db,

            user_id,

            idempotency_key

        )

        if existing:

            response = validate_existing_receipt(
                existing,
                request_hash
            )

            db.commit()

            return response

        # Lock purchase order
        order = get_purchase_order(

            db,

            data.purchase_order_id,

            lock=True

        )

        # Check again using a current locking read
        existing = db.execute(

            select(StockReceipt)

            .options(
                selectinload(StockReceipt.purchase_order),
                selectinload(StockReceipt.warehouse),
                selectinload(StockReceipt.items).selectinload(
                    StockReceiptItem.product
                )
            )

            .where(

                StockReceipt.received_by == user_id,

                StockReceipt.idempotency_key == idempotency_key

            )

            .with_for_update()

            .execution_options(populate_existing=True)

        ).scalar_one_or_none()

        if existing:

            response = validate_existing_receipt(
                existing,
                request_hash
            )

            db.commit()

            return response

        # Validate purchase status
        if order.status not in (

            "APPROVED",

            "PARTIALLY_RECEIVED"

        ):

            raise PurchaseStatusError(
                "Purchase order is not eligible for receiving"
            )

        # Validate every item before updating stock
        validated_items = validate_receipt_items(
            order,
            data
        )

        # Pre-lock products in sorted order before warehouse to prevent AB-BA deadlocks
        validate_active_master_data_batch(
            db=db,
            product_ids=[
                order_item.product_id
                for order_item, _ in validated_items
            ],
            warehouse_id=order.warehouse_id
        )

        # Create receipt header (pass items=[] to avoid unnecessary lazy SELECT on append)
        receipt = StockReceipt(

            receipt_number=generate_receipt_number(),

            purchase_order_id=order.id,

            warehouse_id=order.warehouse_id,

            received_by=user_id,

            idempotency_key=idempotency_key,

            request_hash=request_hash,

            delivery_reference=data.delivery_reference,

            notes=data.notes,

            items=[]

        )

        db.add(receipt)

        db.flush()

        # Process receipt items
        for order_item, requested_item in validated_items:

            quantity = requested_item.received_quantity

            # Create stock receipt item
            receipt_item = StockReceiptItem(

                purchase_order_item_id=order_item.id,

                product_id=order_item.product_id,

                received_quantity=quantity

            )

            receipt.items.append(receipt_item)

            # Connect Inventory Management module
            inventory = receive_stock(

                db=db,

                product_id=order_item.product_id,

                warehouse_id=order.warehouse_id,

                quantity=quantity,

                validate_master_data=False

            )

            # Update received quantity
            order_item.received_quantity += quantity

            # Record stock movement
            create_stock_movement(

                db,

                receipt,

                inventory,

                quantity,

                user_id

            )

        # Update purchase order status
        update_purchase_status(order)

        db.flush()

        db.refresh(receipt)

        response = build_receipt_response(receipt)

        # Commit all operations together
        db.commit()

        return response

    except IntegrityError:

        db.rollback()

        # Handle concurrent duplicate request
        existing = get_existing_receipt(

            db,

            user_id,

            idempotency_key

        )

        if existing:

            response = validate_existing_receipt(
                existing,
                request_hash
            )

            db.commit()

            return response

        raise

    except Exception:

        # Undo every stock and receipt change
        db.rollback()

        raise


# ======================================
# 12. GET PENDING PURCHASE ITEMS
# ======================================

def get_pending_items(
    db: Session,
    order_id: int
):

    order = get_purchase_order(
        db,
        order_id
    )

    if order.status not in (

        "APPROVED",

        "PARTIALLY_RECEIVED"

    ):

        raise PurchaseStatusError(
            "Purchase order is not eligible for receiving"
        )

    items = db.execute(
        select(PurchaseOrderItem)
        .options(selectinload(PurchaseOrderItem.product))
        .where(PurchaseOrderItem.purchase_order_id == order.id)
        .order_by(PurchaseOrderItem.id.asc())
    ).scalars().all()

    return [

        PendingItemResponse(

            purchase_order_item_id=item.id,

            product_id=item.product_id,

            product_name=item.product.product_name,

            ordered_quantity=item.ordered_quantity,

            received_quantity=item.received_quantity,

            pending_quantity=item.pending_quantity

        )

        for item in items

        if item.pending_quantity > 0

    ]


# ======================================
# 13. GET ALL STOCK RECEIPTS
# ======================================

def get_all_receipts(
    db: Session,
    page=1,
    page_size=20
):

    total = db.execute(

        select(func.count(StockReceipt.id))

    ).scalar_one()

    receipts = db.execute(

        select(StockReceipt)

        .options(
            selectinload(StockReceipt.purchase_order),
            selectinload(StockReceipt.warehouse),
            selectinload(StockReceipt.items).selectinload(StockReceiptItem.product)
        )

        .order_by(StockReceipt.id.desc())

        .offset((page - 1) * page_size)

        .limit(page_size)

    ).scalars().all()

    return StockReceiptListResponse(

        items=[

            build_receipt_response(receipt)

            for receipt in receipts

        ],

        total=total,

        page=page,

        page_size=page_size

    )


# ======================================
# 14. GET STOCK RECEIPT DETAILS
# ======================================

def get_receipt_details(db, receipt_id):

    receipt = db.execute(
        select(StockReceipt)
        .options(
            selectinload(StockReceipt.purchase_order),
            selectinload(StockReceipt.warehouse),
            selectinload(StockReceipt.items).selectinload(StockReceiptItem.product)
        )
        .where(StockReceipt.id == receipt_id)
    ).scalar_one_or_none()

    if receipt is None:

        raise ReceiptNotFoundError(
            "Stock receipt not found"
        )

    return build_receipt_response(receipt)