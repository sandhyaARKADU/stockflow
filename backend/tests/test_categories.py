# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import pytest

from pydantic import ValidationError

from fastapi.testclient import TestClient

from main import app

from categories.schemas import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse
)


# ======================================
# 2. CREATE TEST CLIENT
# ======================================

client = TestClient(app)


# ======================================
# 3. VALID CATEGORY TEST
# ======================================

def test_valid_category():

    category = CategoryCreate(
        name="Electronics",
        description="Electronic products"
    )

    assert category.name == "Electronics"

    assert category.description == (
        "Electronic products"
    )


# ======================================
# 4. CATEGORY NAME NORMALIZATION TEST
# ======================================

def test_category_name_normalization():

    category = CategoryCreate(
        name="  Home   Appliances  "
    )

    assert category.name == "Home Appliances"


# ======================================
# 5. OPTIONAL DESCRIPTION TEST
# ======================================

def test_optional_description():

    category = CategoryCreate(
        name="Furniture"
    )

    assert category.description is None


# ======================================
# 6. BLANK DESCRIPTION TEST
# ======================================

def test_blank_description():

    category = CategoryCreate(
        name="Furniture",
        description="   "
    )

    assert category.description is None


# ======================================
# 7. INVALID CATEGORY NAME TEST
# ======================================

@pytest.mark.parametrize(
    "name",
    [
        "",
        " ",
        "A",
        "A" * 101
    ]
)
def test_invalid_category_name(name):

    with pytest.raises(ValidationError):

        CategoryCreate(
            name=name
        )


# ======================================
# 8. INVALID DESCRIPTION TEST
# ======================================

def test_long_description():

    with pytest.raises(ValidationError):

        CategoryCreate(
            name="Electronics",
            description="A" * 256
        )


# ======================================
# 9. UNEXPECTED FIELD TEST
# ======================================

def test_unexpected_field():

    with pytest.raises(ValidationError):

        CategoryCreate(
            name="Electronics",
            is_active=False
        )


# ======================================
# 10. UPDATE CATEGORY VALIDATION
# ======================================

def test_category_update():

    category = CategoryUpdate(
        name="Updated Electronics",
        description="Updated description"
    )

    assert category.name == (
        "Updated Electronics"
    )


# ======================================
# 11. RESPONSE FIELD TEST
# ======================================

def test_response_fields():

    expected_fields = {

        "id",
        "name",
        "description",
        "is_active",
        "created_at",
        "updated_at"

    }

    assert set(
        CategoryResponse.model_fields
    ) == expected_fields


# ======================================
# 12. UNAUTHENTICATED API TESTS
# ======================================

@pytest.mark.parametrize(
    "method, endpoint, body",
    [
        (
            "GET",
            "/categories",
            None
        ),
        (
            "GET",
            "/categories/1",
            None
        ),
        (
            "POST",
            "/categories",
            {"name": "Test Category"}
        ),
        (
            "PUT",
            "/categories/1",
            {"name": "Updated Category"}
        ),
        (
            "PATCH",
            "/categories/1/activate",
            None
        ),
        (
            "PATCH",
            "/categories/1/deactivate",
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
        "/categories",
        headers={
            "Authorization": "Bearer invalid-token"
        }
    )

    assert response.status_code == 401