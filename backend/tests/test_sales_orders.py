# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from decimal import Decimal

import pytest

from pydantic import ValidationError

from fastapi.testclient import TestClient

from main import app

from sales_orders.schemas import SalesOrderCreate

from sales_orders.service import calculate_line_total


client = TestClient(app)


# ======================================
# 2. VALID SALES REQUEST
# ======================================

def test_valid_sales_order():

    order = SalesOrderCreate(

        customer_id=1,

        warehouse_id=1,

        order_date="2026-12-10",

        items=[

            {
                "product_id": 1,
                "ordered_quantity": 5
            }

        ]

    )

    assert order.items[0].ordered_quantity == 5


# ======================================
# 3. DECIMAL PRICE CALCULATION
# ======================================

def test_sales_total():

    assert calculate_line_total(

        5,

        Decimal("45000.00")

    ) == Decimal("225000.00")


# ======================================
# 4. INVALID QUANTITY
# ======================================

@pytest.mark.parametrize("quantity", [0, -1, 1.5])
def test_invalid_quantity(quantity):

    with pytest.raises(ValidationError):

        SalesOrderCreate(

            customer_id=1,

            warehouse_id=1,

            order_date="2026-12-10",

            items=[

                {
                    "product_id": 1,
                    "ordered_quantity": quantity
                }

            ]

        )


# ======================================
# 5. DUPLICATE PRODUCT
# ======================================

def test_duplicate_product():

    with pytest.raises(ValidationError):

        SalesOrderCreate(

            customer_id=1,

            warehouse_id=1,

            order_date="2026-12-10",

            items=[

                {
                    "product_id": 1,
                    "ordered_quantity": 2
                },

                {
                    "product_id": 1,
                    "ordered_quantity": 3
                }

            ]

        )


# ======================================
# 6. PREVENT PRICE MANIPULATION
# ======================================

def test_client_price_rejected():

    with pytest.raises(ValidationError):

        SalesOrderCreate(

            customer_id=1,

            warehouse_id=1,

            order_date="2026-12-10",

            items=[

                {
                    "product_id": 1,
                    "ordered_quantity": 5,
                    "unit_price": "1.00"
                }

            ]

        )


# ======================================
# 7. UNAUTHORIZED ACCESS
# ======================================

@pytest.mark.parametrize(

    "endpoint",

    [
        "/sales-orders",
        "/sales-orders/1"
    ]

)
def test_unauthorized_access(endpoint):

    response = client.get(endpoint)

    assert response.status_code == 401