# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import pytest

from pydantic import ValidationError

from fastapi.testclient import TestClient

from main import app

from suppliers.schemas import (
    SupplierCreate,
    SupplierUpdate
)


# ======================================
# 2. CREATE TEST CLIENT
# ======================================

client = TestClient(app)


# ======================================
# 3. VALID SUPPLIER TEST DATA
# ======================================

def valid_supplier_data():

    return {

        "company_name": "ABC Electronics",

        "contact_person": "Test Contact",

        "email": "supplier@example.com",

        "phone": "+919876543210",

        "city": "Hyderabad",

        "state": "Telangana",

        "postal_code": "500001"

    }


# ======================================
# 4. VALID SUPPLIER TEST
# ======================================

def test_valid_supplier():

    supplier = SupplierCreate(
        **valid_supplier_data()
    )

    assert supplier.company_name == (
        "ABC Electronics"
    )

    assert supplier.phone == (
        "+919876543210"
    )


# ======================================
# 5. COMPANY NAME NORMALIZATION TEST
# ======================================

def test_company_name_normalization():

    data = valid_supplier_data()

    data["company_name"] = (
        "  ABC   Electronics  "
    )

    supplier = SupplierCreate(**data)

    assert supplier.company_name == (
        "ABC Electronics"
    )


# ======================================
# 6. EMAIL NORMALIZATION TEST
# ======================================

def test_email_normalization():

    data = valid_supplier_data()

    data["email"] = "SUPPLIER@EXAMPLE.COM"

    supplier = SupplierCreate(**data)

    assert supplier.email == (
        "supplier@example.com"
    )


# ======================================
# 7. PHONE NORMALIZATION TEST
# ======================================

def test_phone_normalization():

    data = valid_supplier_data()

    data["phone"] = "+91 98765-43210"

    supplier = SupplierCreate(**data)

    assert supplier.phone == (
        "+919876543210"
    )


# ======================================
# 8. OPTIONAL GSTIN TEST
# ======================================

def test_optional_gstin():

    supplier = SupplierCreate(
        **valid_supplier_data()
    )

    assert supplier.gstin is None


# ======================================
# 9. INVALID FIELD VALIDATION TEST
# ======================================

@pytest.mark.parametrize(
    "field, value",
    [
        ("company_name", ""),
        ("company_name", "A"),
        ("company_name", "A" * 151),
        ("contact_person", ""),
        ("email", "invalid-email"),
        ("phone", "abcdef"),
        ("phone", "123"),
        ("gstin", "INVALIDGSTIN"),
        ("postal_code", "ABC123"),
        ("postal_code", "12345"),
        ("address", "A" * 501)
    ]
)
def test_invalid_supplier_fields(
    field,
    value
):

    data = valid_supplier_data()

    data[field] = value

    with pytest.raises(ValidationError):

        SupplierCreate(**data)


# ======================================
# 10. UNEXPECTED FIELD TEST
# ======================================

def test_unexpected_field():

    data = valid_supplier_data()

    data["is_active"] = False

    with pytest.raises(ValidationError):

        SupplierCreate(**data)


# ======================================
# 11. UPDATE SUPPLIER TEST
# ======================================

def test_supplier_update():

    data = valid_supplier_data()

    data["company_name"] = (
        "Updated Supplier"
    )

    supplier = SupplierUpdate(**data)

    assert supplier.company_name == (
        "Updated Supplier"
    )


# ======================================
# 12. UNAUTHENTICATED API TESTS
# ======================================

@pytest.mark.parametrize(
    "method, endpoint, body",
    [
        (
            "GET",
            "/suppliers",
            None
        ),
        (
            "GET",
            "/suppliers/1",
            None
        ),
        (
            "POST",
            "/suppliers",
            valid_supplier_data()
        ),
        (
            "PUT",
            "/suppliers/1",
            valid_supplier_data()
        ),
        (
            "PATCH",
            "/suppliers/1/activate",
            None
        ),
        (
            "PATCH",
            "/suppliers/1/deactivate",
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
# 13. INVALID TOKEN TEST
# ======================================

def test_invalid_token():

    response = client.get(
        "/suppliers",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401