# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from decimal import Decimal
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from pydantic import ValidationError
from fastapi.testclient import TestClient

from main import app

from purchase_orders.schemas import PurchaseOrderCreate

from purchase_orders.service import (
    build_purchase_response,
    calculate_line_total
)

from stock_in.schemas import StockReceiptCreate

from stock_in.service import (
    update_purchase_status,
    validate_receipt_items,
    ReceiptValidationError,
    generate_request_hash
)


# ======================================
# 2. CREATE TEST CLIENT
# ======================================

client = TestClient(app)


# ======================================
# 3. PURCHASE AMOUNT TEST
# ======================================

def test_purchase_total():

    assert calculate_line_total(

        10,

        Decimal("40000.00")

    ) == Decimal("400000.00")


def test_purchase_response_uses_supplier_company_name():

    order = SimpleNamespace(
        id=1,
        order_number="PO-QA-001",
        supplier_id=2,
        supplier=SimpleNamespace(company_name="QA Supplier"),
        warehouse_id=3,
        warehouse=SimpleNamespace(warehouse_name="QA Warehouse"),
        order_date=date(2026, 12, 11),
        expected_delivery_date=None,
        total_amount=Decimal("0.00"),
        status="DRAFT",
        notes=None,
        created_by=4,
        created_at=datetime.now(timezone.utc),
        items=[]
    )

    response = build_purchase_response(order)

    assert response.supplier_name == "QA Supplier"


# ======================================
# 4. DECIMAL PRECISION TEST
# ======================================

def test_decimal_precision():

    assert calculate_line_total(

        3,

        Decimal("0.10")

    ) == Decimal("0.30")


# ======================================
# 5. DUPLICATE PRODUCT VALIDATION
# ======================================

def test_duplicate_products():

    with pytest.raises(ValidationError):

        PurchaseOrderCreate(

            supplier_id=1,

            warehouse_id=1,

            order_date="2026-12-10",

            items=[

                {

                    "product_id": 1,

                    "ordered_quantity": 10,

                    "unit_price": "500.00"

                },

                {

                    "product_id": 1,

                    "ordered_quantity": 5,

                    "unit_price": "500.00"

                }

            ]

        )


# ======================================
# 6. INVALID RECEIVED QUANTITY
# ======================================

@pytest.mark.parametrize("quantity", [0, -1, 1.5])
def test_invalid_receipt_quantity(quantity):

    with pytest.raises(ValidationError):

        StockReceiptCreate(

            purchase_order_id=1,

            items=[

                {

                    "purchase_order_item_id": 1,

                    "received_quantity": quantity

                }

            ]

        )


# ======================================
# 7. PARTIAL RECEIVING TEST
# ======================================

def test_partial_receiving():

    order = SimpleNamespace(

        status="APPROVED",

        items=[

            SimpleNamespace(

                ordered_quantity=10,

                received_quantity=5

            )

        ]

    )

    update_purchase_status(order)

    assert order.status == "PARTIALLY_RECEIVED"


# ======================================
# 8. FULL RECEIVING TEST
# ======================================

def test_full_receiving():

    order = SimpleNamespace(

        status="PARTIALLY_RECEIVED",

        items=[

            SimpleNamespace(

                ordered_quantity=10,

                received_quantity=10

            )

        ]

    )

    update_purchase_status(order)

    assert order.status == "RECEIVED"


# ======================================
# 9. PREVENT EXCESS STOCK RECEIVING
# ======================================

def test_excess_receiving():

    order = SimpleNamespace(

        items=[

            SimpleNamespace(

                id=1,

                product_id=1,

                pending_quantity=5

            )

        ]

    )

    data = StockReceiptCreate(

        purchase_order_id=1,

        items=[

            {

                "purchase_order_item_id": 1,

                "received_quantity": 6

            }

        ]

    )

    with pytest.raises(ReceiptValidationError):

        validate_receipt_items(order, data)


# ======================================
# 10. REQUEST HASH TEST
# ======================================

def test_request_hash():

    data = StockReceiptCreate(

        purchase_order_id=1,

        items=[

            {

                "purchase_order_item_id": 1,

                "received_quantity": 5

            }

        ]

    )

    assert generate_request_hash(data) == (

        generate_request_hash(data)

    )


# ======================================
# 11. UNAUTHORIZED ACCESS TEST
# ======================================

@pytest.mark.parametrize(

    "endpoint",

    [

        "/purchase-orders",

        "/purchase-orders/1",

        "/stock-in",

        "/stock-in/1",

        "/stock-in/purchase-orders/1/pending-items"

    ]

)
def test_unauthorized_access(endpoint):

    response = client.get(endpoint)

    assert response.status_code == 401
