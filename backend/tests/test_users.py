# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import pytest

from pydantic import ValidationError

from fastapi.testclient import TestClient

from main import app

from users.schemas import (
    UserCreate,
    UserUpdate,
    UserRoleUpdate,
    UserResponse
)


# ======================================
# 2. CREATE TEST CLIENT
# ======================================

client = TestClient(app)


# ======================================
# 3. VALID USER SCHEMA TEST
# ======================================

def test_valid_user_create():

    user = UserCreate(
        name="  Test User  ",
        email="TEST@example.com",
        password="TestOnlyPassword123!",
        role="SALES_STAFF"
    )

    assert user.name == "Test User"

    assert user.email == "test@example.com"

    assert user.role == "SALES_STAFF"

    assert user.is_active is True


# ======================================
# 4. INVALID EMAIL TEST
# ======================================

def test_invalid_email():

    with pytest.raises(ValidationError):

        UserCreate(
            name="Test User",
            email="invalid-email",
            password="TestOnlyPassword123!",
            role="SALES_STAFF"
        )


# ======================================
# 5. INVALID PASSWORD TEST
# ======================================

def test_short_password():

    with pytest.raises(ValidationError):

        UserCreate(
            name="Test User",
            email="test@example.com",
            password="123",
            role="SALES_STAFF"
        )


# ======================================
# 6. BLANK PASSWORD TEST
# ======================================

def test_blank_password():

    with pytest.raises(ValidationError):

        UserCreate(
            name="Test User",
            email="test@example.com",
            password="        ",
            role="SALES_STAFF"
        )


# ======================================
# 7. INVALID ROLE TEST
# ======================================

def test_invalid_role():

    with pytest.raises(ValidationError):

        UserRoleUpdate(
            role="INVALID_ROLE"
        )


# ======================================
# 8. INVALID NAME TEST
# ======================================

def test_blank_name():

    with pytest.raises(ValidationError):

        UserUpdate(
            name="    ",
            email="test@example.com"
        )


# ======================================
# 9. UNEXPECTED FIELD TEST
# ======================================

def test_unexpected_update_field():

    with pytest.raises(ValidationError):

        UserUpdate(
            name="Test User",
            email="test@example.com",
            role="ADMIN"
        )


# ======================================
# 10. PASSWORD RESPONSE PROTECTION
# ======================================

def test_password_not_in_response():

    assert (
        "hashed_password"
        not in UserResponse.model_fields
    )

    assert (
        "password"
        not in UserResponse.model_fields
    )


# ======================================
# 11. UNAUTHENTICATED API TESTS
# ======================================

@pytest.mark.parametrize(
    "method, endpoint",
    [
        ("GET", "/users"),
        ("GET", "/users/1"),
        ("GET", "/roles"),
        ("PATCH", "/users/1/activate"),
        ("PATCH", "/users/1/deactivate")
    ]
)
def test_unauthenticated_access(
    method,
    endpoint
):

    response = client.request(
        method,
        endpoint
    )

    assert response.status_code == 401


# ======================================
# 12. INVALID TOKEN TEST
# ======================================

def test_invalid_token():

    response = client.get(
        "/users",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401