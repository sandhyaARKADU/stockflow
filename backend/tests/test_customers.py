# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pydantic import ValidationError, SecretStr

from fastapi.testclient import TestClient

from main import app
from core.config import settings
from core.database import get_db
from authentication import dependencies, security

import customers.router as customer_router
from customers.schemas import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse
)


# ======================================
# 2. CREATE TEST CLIENT
# ======================================

client = TestClient(app)


# ======================================
# 3. VALID CUSTOMER TEST DATA
# ======================================

def valid_customer_data():

    return {

        "customer_name": "Test Customer",

        "customer_type": "INDIVIDUAL",

        "email": "customer@example.com",

        "phone": "+919876543210",

        "city": "Hyderabad",

        "state": "Telangana",

        "postal_code": "500001"

    }


# ======================================
# 4. VALID CUSTOMER TEST
# ======================================

def test_valid_customer():

    customer = CustomerCreate(
        **valid_customer_data()
    )

    assert customer.customer_name == (
        "Test Customer"
    )

    assert customer.customer_type == (
        "INDIVIDUAL"
    )


# ======================================
# 5. CUSTOMER NAME NORMALIZATION
# ======================================

def test_customer_name_normalization():

    data = valid_customer_data()

    data["customer_name"] = (
        "  Test   Customer  "
    )

    customer = CustomerCreate(**data)

    assert customer.customer_name == (
        "Test Customer"
    )


# ======================================
# 6. CUSTOMER TYPE NORMALIZATION
# ======================================

def test_customer_type_normalization():

    data = valid_customer_data()

    data["customer_type"] = "business"

    customer = CustomerCreate(**data)

    assert customer.customer_type == "BUSINESS"


# ======================================
# 7. EMAIL NORMALIZATION
# ======================================

def test_email_normalization():

    data = valid_customer_data()

    data["email"] = "CUSTOMER@EXAMPLE.COM"

    customer = CustomerCreate(**data)

    assert customer.email == (
        "customer@example.com"
    )


# ======================================
# 8. PHONE NORMALIZATION
# ======================================

def test_phone_normalization():

    data = valid_customer_data()

    data["phone"] = "+91 98765-43210"

    customer = CustomerCreate(**data)

    assert customer.phone == (
        "+919876543210"
    )


# ======================================
# 9. OPTIONAL GSTIN TEST
# ======================================

def test_optional_gstin():

    customer = CustomerCreate(
        **valid_customer_data()
    )

    assert customer.gstin is None


# ======================================
# 10. INVALID CUSTOMER DATA TESTS
# ======================================

@pytest.mark.parametrize(
    "field, value",
    [
        ("customer_name", ""),
        ("customer_name", "A"),
        ("customer_name", "A" * 151),
        ("customer_type", "UNKNOWN"),
        ("email", "invalid-email"),
        ("phone", "123"),
        ("phone", "abcdef"),
        ("gstin", "INVALIDGSTIN"),
        ("postal_code", "12345"),
        ("billing_address", "A" * 501)
    ]
)
def test_invalid_customer_fields(
    field,
    value
):

    data = valid_customer_data()

    data[field] = value

    with pytest.raises(ValidationError):

        CustomerCreate(**data)


# ======================================
# 11. UNEXPECTED FIELD TEST
# ======================================

def test_unexpected_field():

    data = valid_customer_data()

    data["is_active"] = False

    with pytest.raises(ValidationError):

        CustomerCreate(**data)


# ======================================
# 12. UPDATE CUSTOMER TEST
# ======================================

def test_customer_update():

    data = valid_customer_data()

    data["customer_name"] = (
        "Updated Customer"
    )

    customer = CustomerUpdate(**data)

    assert customer.customer_name == (
        "Updated Customer"
    )


# ======================================
# 13. UNAUTHENTICATED API TESTS
# ======================================

@pytest.mark.parametrize(
    "method, endpoint, body",
    [
        ("GET", "/customers", None),

        ("GET", "/customers/1", None),

        (
            "POST",
            "/customers",
            valid_customer_data()
        ),

        (
            "PUT",
            "/customers/1",
            valid_customer_data()
        ),

        (
            "PATCH",
            "/customers/1/activate",
            None
        ),

        (
            "PATCH",
            "/customers/1/deactivate",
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
        "/customers",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401


# ======================================
# 15. ROLE-BASED AUTHORIZATION REGRESSIONS
# ======================================

def _customer_response():

    now = datetime.now(timezone.utc)
    return CustomerResponse(
        id=1,
        customer_name="Sample Customer",
        customer_type="INDIVIDUAL",
        contact_person=None,
        email="customer@example.com",
        phone="+919876543210",
        gstin=None,
        billing_address=None,
        city=None,
        state=None,
        postal_code=None,
        is_active=True,
        created_at=now,
        updated_at=now,
    )


def test_customer_update_rejects_is_active_field():

    data = valid_customer_data()
    data["is_active"] = False

    with pytest.raises(ValidationError):
        CustomerUpdate(**data)


@pytest.mark.parametrize(
    "role_name, expected_status",
    [
        ("ADMIN", 200),
        ("MANAGER", 200),
        ("SALES_STAFF", 200),
        ("WAREHOUSE_STAFF", 403),
    ],
)
def test_customer_update_role_permissions(monkeypatch, role_name, expected_status):

    monkeypatch.setattr(
        settings,
        "jwt_secret_key",
        SecretStr("test-only-signing-key-at-least-32-chars-long-0001"),
    )
    token = security.create_access_token(user_id=1)
    user = SimpleNamespace(
        id=1,
        name="Test User",
        email="test@example.com",
        role=SimpleNamespace(id=1, name=role_name),
        is_active=True,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=user))
    monkeypatch.setattr(customer_router, "update_customer", Mock(return_value=_customer_response()))
    app.dependency_overrides[get_db] = lambda: Mock()

    try:
        res = client.put(
            "/customers/1",
            headers={"Authorization": f"Bearer {token}"},
            json=valid_customer_data(),
        )
        assert res.status_code == expected_status

        # Direct attempt to inject is_active in PUT payload is always rejected (422 if authorized, 403 if forbidden)
        bad_payload = valid_customer_data()
        bad_payload["is_active"] = False
        res_bad = client.put(
            "/customers/1",
            headers={"Authorization": f"Bearer {token}"},
            json=bad_payload,
        )
        assert res_bad.status_code in (403, 422)
        if expected_status == 200:
            assert res_bad.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "role_name, expected_status",
    [
        ("ADMIN", 200),
        ("MANAGER", 200),
        ("SALES_STAFF", 403),
        ("WAREHOUSE_STAFF", 403),
    ],
)
@pytest.mark.parametrize("action", ["activate", "deactivate"])
def test_customer_status_endpoints_forbid_sales_and_warehouse_staff(
    monkeypatch,
    role_name,
    expected_status,
    action,
):

    monkeypatch.setattr(
        settings,
        "jwt_secret_key",
        SecretStr("test-only-signing-key-at-least-32-chars-long-0001"),
    )
    token = security.create_access_token(user_id=2)
    user = SimpleNamespace(
        id=2,
        name="Test User",
        email="test@example.com",
        role=SimpleNamespace(id=2, name=role_name),
        is_active=True,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=user))
    monkeypatch.setattr(customer_router, "activate_customer", Mock(return_value=_customer_response()))
    monkeypatch.setattr(customer_router, "deactivate_customer", Mock(return_value=_customer_response()))
    app.dependency_overrides[get_db] = lambda: Mock()

    try:
        res = client.patch(
            f"/customers/1/{action}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == expected_status
    finally:
        app.dependency_overrides.clear()