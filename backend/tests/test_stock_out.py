# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from types import SimpleNamespace

import pytest

from fastapi.testclient import TestClient

from main import app

from stock_out.schemas import StockDispatchCreate

from stock_out.service import (
    update_dispatch_status,
    validate_dispatch_items,
    DispatchValidationError,
    generate_request_hash
)


client = TestClient(app)


# ======================================
# 2. PARTIAL DISPATCH TEST
# ======================================

def test_partial_dispatch():

    order = SimpleNamespace(

        status="CONFIRMED",

        items=[

            SimpleNamespace(

                ordered_quantity=10,

                dispatched_quantity=4

            )

        ]

    )

    update_dispatch_status(order)

    assert order.status == "PARTIALLY_DISPATCHED"


# ======================================
# 3. FULL DISPATCH TEST
# ======================================

def test_full_dispatch():

    order = SimpleNamespace(

        status="PARTIALLY_DISPATCHED",

        items=[

            SimpleNamespace(

                ordered_quantity=10,

                dispatched_quantity=10

            )

        ]

    )

    update_dispatch_status(order)

    assert order.status == "DISPATCHED"


# ======================================
# 4. EXCESS DISPATCH TEST
# ======================================

def test_excess_dispatch():

    order = SimpleNamespace(

        items=[

            SimpleNamespace(

                id=1,

                product_id=1,

                pending_quantity=5

            )

        ]

    )

    data = StockDispatchCreate(

        sales_order_id=1,

        items=[

            {
                "sales_order_item_id": 1,
                "dispatched_quantity": 6
            }

        ]

    )

    with pytest.raises(DispatchValidationError):

        validate_dispatch_items(order, data)


# ======================================
# 5. REQUEST HASH TEST
# ======================================

def test_request_hash():

    data = StockDispatchCreate(

        sales_order_id=1,

        items=[

            {
                "sales_order_item_id": 1,
                "dispatched_quantity": 5
            }

        ]

    )

    assert generate_request_hash(data) == (

        generate_request_hash(data)

    )


# ======================================
# 6. UNAUTHORIZED ACCESS
# ======================================

@pytest.mark.parametrize(

    "endpoint",

    [

        "/stock-out",

        "/stock-out/1",

        "/stock-out/eligible-orders",

        "/stock-out/sales-orders/1/pending-items"

    ]

)
def test_unauthorized_access(endpoint):

    response = client.get(endpoint)

    assert response.status_code == 401