# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import pytest

from fastapi.testclient import TestClient

from main import app

from models.inventory import Inventory

from inventory.service import (
    calculate_stock_status,
    validate_stock_quantity,
    InvalidStockQuantityError,
    MAX_STOCK_QUANTITY
)


# ======================================
# 2. CREATE TEST CLIENT
# ======================================

client = TestClient(app)


# ======================================
# 3. AVAILABLE QUANTITY TEST
# ======================================

def test_available_quantity():

    inventory = Inventory(

        physical_quantity=100,

        reserved_quantity=30

    )

    assert inventory.available_quantity == 70


# ======================================
# 4. FULLY RESERVED STOCK TEST
# ======================================

def test_fully_reserved_stock():

    inventory = Inventory(

        physical_quantity=100,

        reserved_quantity=100

    )

    assert inventory.available_quantity == 0


# ======================================
# 5. EMPTY STOCK TEST
# ======================================

def test_empty_stock():

    inventory = Inventory(

        physical_quantity=0,

        reserved_quantity=0

    )

    assert inventory.available_quantity == 0


# ======================================
# 6. STOCK STATUS TESTS
# ======================================

@pytest.mark.parametrize(

    "available, reorder_level, expected",

    [

        (100, 10, "IN_STOCK"),

        (11, 10, "IN_STOCK"),

        (10, 10, "LOW_STOCK"),

        (5, 10, "LOW_STOCK"),

        (1, 10, "LOW_STOCK"),

        (0, 10, "OUT_OF_STOCK"),

        (0, 0, "OUT_OF_STOCK"),

        (1, 0, "IN_STOCK")

    ]

)
def test_stock_status(
    available,
    reorder_level,
    expected
):

    result = calculate_stock_status(

        available,

        reorder_level

    )

    assert result == expected


# ======================================
# 7. VALID STOCK QUANTITY TESTS
# ======================================

@pytest.mark.parametrize(

    "quantity",

    [

        1,

        100,

        MAX_STOCK_QUANTITY

    ]

)
def test_valid_stock_quantity(quantity):

    validate_stock_quantity(quantity)


# ======================================
# 8. INVALID STOCK QUANTITY TESTS
# ======================================

@pytest.mark.parametrize(

    "quantity",

    [

        0,

        -1,

        -100,

        1.5,

        "10",

        True,

        False,

        None,

        MAX_STOCK_QUANTITY + 1

    ]

)
def test_invalid_stock_quantity(quantity):

    with pytest.raises(
        InvalidStockQuantityError
    ):

        validate_stock_quantity(quantity)


# ======================================
# 9. UNAUTHENTICATED API TESTS
# ======================================

@pytest.mark.parametrize(

    "endpoint",

    [

        "/inventory",

        "/inventory/products/1",

        "/inventory/warehouses/1",

        "/inventory/availability?product_id=1&warehouse_id=1",

        "/inventory/low-stock",

        "/inventory/summary"

    ]

)
def test_unauthenticated_access(endpoint):

    response = client.get(endpoint)

    assert response.status_code == 401


# ======================================
# 10. INVALID TOKEN TEST
# ======================================

def test_invalid_token():

    response = client.get(

        "/inventory",

        headers={

            "Authorization": "Bearer invalid-token"

        }

    )

    assert response.status_code == 401


# ======================================
# 11. DIRECT STOCK CREATION NOT ALLOWED
# ======================================

def test_direct_stock_creation_not_allowed():

    response = client.post(

        "/inventory",

        json={

            "product_id": 1,

            "warehouse_id": 1,

            "physical_quantity": 100

        }

    )

    assert response.status_code == 405


# ======================================
# 12. DIRECT STOCK UPDATE NOT ALLOWED
# ======================================

def test_direct_stock_update_not_allowed():

    response = client.put(

        "/inventory",

        json={

            "physical_quantity": 500

        }

    )

    assert response.status_code == 405