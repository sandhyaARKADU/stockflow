# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import pytest

from pydantic import ValidationError

from fastapi.testclient import TestClient

from main import app

from warehouses.schemas import (
    WarehouseCreate,
    WarehouseUpdate
)


# ======================================
# 2. CREATE TEST CLIENT
# ======================================

client = TestClient(app)


# ======================================
# 3. VALID WAREHOUSE TEST DATA
# ======================================

def valid_warehouse_data():

    return {

        "warehouse_code": "WH-001",

        "warehouse_name": "Central Warehouse",

        "manager_name": "Test Manager",

        "email": "warehouse@example.com",

        "phone": "+919876543210",

        "address": "Test Industrial Area",

        "city": "Hyderabad",

        "state": "Telangana",

        "postal_code": "500001"

    }


# ======================================
# 4. VALID WAREHOUSE TEST
# ======================================

def test_valid_warehouse():

    warehouse = WarehouseCreate(
        **valid_warehouse_data()
    )

    assert warehouse.warehouse_code == "WH-001"

    assert warehouse.warehouse_name == (
        "Central Warehouse"
    )


# ======================================
# 5. WAREHOUSE CODE NORMALIZATION
# ======================================

def test_warehouse_code_normalization():

    data = valid_warehouse_data()

    data["warehouse_code"] = " wh-001 "

    warehouse = WarehouseCreate(**data)

    assert warehouse.warehouse_code == "WH-001"


# ======================================
# 6. WAREHOUSE NAME NORMALIZATION
# ======================================

def test_warehouse_name_normalization():

    data = valid_warehouse_data()

    data["warehouse_name"] = (
        "  Central   Warehouse  "
    )

    warehouse = WarehouseCreate(**data)

    assert warehouse.warehouse_name == (
        "Central Warehouse"
    )


# ======================================
# 7. EMAIL NORMALIZATION
# ======================================

def test_email_normalization():

    data = valid_warehouse_data()

    data["email"] = "WAREHOUSE@EXAMPLE.COM"

    warehouse = WarehouseCreate(**data)

    assert warehouse.email == (
        "warehouse@example.com"
    )


# ======================================
# 8. PHONE NORMALIZATION
# ======================================

def test_phone_normalization():

    data = valid_warehouse_data()

    data["phone"] = "+91 98765-43210"

    warehouse = WarehouseCreate(**data)

    assert warehouse.phone == (
        "+919876543210"
    )


# ======================================
# 9. OPTIONAL FIELDS TEST
# ======================================

def test_optional_fields():

    data = valid_warehouse_data()

    data["manager_name"] = ""

    data["email"] = ""

    data["phone"] = ""

    data["postal_code"] = ""

    warehouse = WarehouseCreate(**data)

    assert warehouse.manager_name is None

    assert warehouse.email is None

    assert warehouse.phone is None

    assert warehouse.postal_code is None


# ======================================
# 10. INVALID WAREHOUSE DATA TESTS
# ======================================

@pytest.mark.parametrize(
    "field, value",
    [
        ("warehouse_code", ""),
        ("warehouse_code", "WH 001"),
        ("warehouse_code", "WH@001"),
        ("warehouse_code", "A" * 31),
        ("warehouse_name", ""),
        ("warehouse_name", "A"),
        ("email", "invalid-email"),
        ("phone", "123"),
        ("address", "abc"),
        ("city", ""),
        ("state", ""),
        ("postal_code", "12345")
    ]
)
def test_invalid_warehouse_fields(
    field,
    value
):

    data = valid_warehouse_data()

    data[field] = value

    with pytest.raises(ValidationError):

        WarehouseCreate(**data)


# ======================================
# 11. UNEXPECTED FIELD TEST
# ======================================

def test_unexpected_field():

    data = valid_warehouse_data()

    data["is_active"] = False

    with pytest.raises(ValidationError):

        WarehouseCreate(**data)


# ======================================
# 12. UPDATE WAREHOUSE TEST
# ======================================

def test_warehouse_update():

    data = valid_warehouse_data()

    data["warehouse_name"] = (
        "Updated Warehouse"
    )

    warehouse = WarehouseUpdate(**data)

    assert warehouse.warehouse_name == (
        "Updated Warehouse"
    )


# ======================================
# 13. UNAUTHENTICATED API TESTS
# ======================================

@pytest.mark.parametrize(
    "method, endpoint, body",
    [
        ("GET", "/warehouses", None),

        ("GET", "/warehouses/1", None),

        (
            "POST",
            "/warehouses",
            valid_warehouse_data()
        ),

        (
            "PUT",
            "/warehouses/1",
            valid_warehouse_data()
        ),

        (
            "PATCH",
            "/warehouses/1/activate",
            None
        ),

        (
            "PATCH",
            "/warehouses/1/deactivate",
            None
        )
    ]
)
def test_unauthenticated_access(
    method,
    endpoint,
    body
):

    response = client.request(
        method,
        endpoint,
        json=body
    )

    assert response.status_code == 401


# ======================================
# 14. INVALID TOKEN TEST
# ======================================

def test_invalid_token():

    response = client.get(
        "/warehouses",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401