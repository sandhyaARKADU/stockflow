# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import pytest

from decimal import Decimal
from datetime import datetime, timezone
from types import SimpleNamespace

from pydantic import ValidationError

from fastapi.testclient import TestClient

from main import app

from products.schemas import (
    ProductCreate,
    ProductUpdate
)

from products.service import build_product_response


# ======================================
# 2. CREATE TEST CLIENT
# ======================================

client = TestClient(app)


# ======================================
# 3. VALID PRODUCT TEST DATA
# ======================================

def valid_product_data():

    return {

        "sku": "LAP-001",

        "product_name": "Dell Laptop",

        "barcode": "8901234567890",

        "category_id": 1,

        "supplier_id": 1,

        "description": "Test laptop",

        "purchase_price": "40000.00",

        "selling_price": "45000.00",

        "unit": "PIECE",

        "reorder_level": 10

    }


# ======================================
# 4. VALID PRODUCT TEST
# ======================================

def test_valid_product():

    product = ProductCreate(
        **valid_product_data()
    )

    assert product.sku == "LAP-001"

    assert product.product_name == "Dell Laptop"

    assert product.purchase_price == (
        Decimal("40000.00")
    )


# ======================================
# 5. SKU NORMALIZATION TEST
# ======================================

def test_sku_normalization():

    data = valid_product_data()

    data["sku"] = " lap-001 "

    product = ProductCreate(**data)

    assert product.sku == "LAP-001"


# ======================================
# 6. PRODUCT NAME NORMALIZATION
# ======================================

def test_product_name_normalization():

    data = valid_product_data()

    data["product_name"] = "  Dell   Laptop  "

    product = ProductCreate(**data)

    assert product.product_name == "Dell Laptop"


# ======================================
# 7. OPTIONAL SUPPLIER TEST
# ======================================

def test_optional_supplier():

    data = valid_product_data()

    data["supplier_id"] = None

    product = ProductCreate(**data)

    assert product.supplier_id is None


def test_product_response_uses_supplier_company_name():

    now = datetime.now(timezone.utc)

    product = SimpleNamespace(
        id=1,
        sku="QA-001",
        product_name="QA Product",
        barcode=None,
        category_id=1,
        category=SimpleNamespace(name="QA Category"),
        supplier_id=2,
        supplier=SimpleNamespace(company_name="QA Supplier"),
        description=None,
        purchase_price=Decimal("10.00"),
        selling_price=Decimal("12.00"),
        unit="PIECE",
        reorder_level=1,
        is_active=True,
        created_at=now,
        updated_at=now
    )

    response = build_product_response(
        product,
        include_purchase_price=True
    )

    assert response.supplier_name == "QA Supplier"


def test_product_response_without_supplier():

    now = datetime.now(timezone.utc)

    product = SimpleNamespace(
        id=1,
        sku="QA-002",
        product_name="QA Product Without Supplier",
        barcode=None,
        category_id=1,
        category=SimpleNamespace(name="QA Category"),
        supplier_id=None,
        supplier=None,
        description=None,
        purchase_price=Decimal("10.00"),
        selling_price=Decimal("12.00"),
        unit="PIECE",
        reorder_level=1,
        is_active=True,
        created_at=now,
        updated_at=now
    )

    response = build_product_response(product)

    assert response.supplier_name is None


# ======================================
# 8. OPTIONAL BARCODE TEST
# ======================================

def test_optional_barcode():

    data = valid_product_data()

    data["barcode"] = ""

    product = ProductCreate(**data)

    assert product.barcode is None


# ======================================
# 9. DECIMAL PRICE TEST
# ======================================

def test_decimal_price():

    data = valid_product_data()

    data["purchase_price"] = "99.99"

    data["selling_price"] = "120.50"

    product = ProductCreate(**data)

    assert product.purchase_price == (
        Decimal("99.99")
    )

    assert product.selling_price == (
        Decimal("120.50")
    )


# ======================================
# 10. UNIT NORMALIZATION TEST
# ======================================

def test_unit_normalization():

    data = valid_product_data()

    data["unit"] = " piece "

    product = ProductCreate(**data)

    assert product.unit == "PIECE"


# ======================================
# 11. INVALID PRODUCT DATA TESTS
# ======================================

@pytest.mark.parametrize(

    "field, value",

    [

        ("sku", ""),

        ("sku", "LAP 001"),

        ("sku", "LAP@001"),

        ("sku", "A" * 51),

        ("product_name", ""),

        ("product_name", "A"),

        ("category_id", 0),

        ("category_id", -1),

        ("supplier_id", -1),

        ("purchase_price", "-100.00"),

        ("selling_price", "-100.00"),

        ("purchase_price", "100.123"),

        ("purchase_price", "NaN"),

        ("selling_price", "Infinity"),

        ("unit", "INVALID"),

        ("reorder_level", -1),

        ("reorder_level", 1.5)

    ]

)
def test_invalid_product_fields(
    field,
    value
):

    data = valid_product_data()

    data[field] = value

    with pytest.raises(ValidationError):

        ProductCreate(**data)


# ======================================
# 12. UNEXPECTED STOCK FIELD TEST
# ======================================

def test_unexpected_stock_quantity():

    data = valid_product_data()

    data["stock_quantity"] = 100

    with pytest.raises(ValidationError):

        ProductCreate(**data)


# ======================================
# 13. UPDATE PRODUCT TEST
# ======================================

def test_product_update():

    data = valid_product_data()

    data["product_name"] = "Updated Laptop"

    product = ProductUpdate(**data)

    assert product.product_name == (
        "Updated Laptop"
    )


# ======================================
# 14. UNAUTHENTICATED API TESTS
# ======================================

@pytest.mark.parametrize(

    "method, endpoint, body",

    [

        ("GET", "/products", None),

        ("GET", "/products/1", None),

        (
            "POST",
            "/products",
            valid_product_data()
        ),

        (
            "PUT",
            "/products/1",
            valid_product_data()
        ),

        (
            "PATCH",
            "/products/1/activate",
            None
        ),

        (
            "PATCH",
            "/products/1/deactivate",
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
# 15. INVALID TOKEN TEST
# ======================================

def test_invalid_token():

    response = client.get(

        "/products",

        headers={

            "Authorization": "Bearer invalid-token"

        }

    )

    assert response.status_code == 401
