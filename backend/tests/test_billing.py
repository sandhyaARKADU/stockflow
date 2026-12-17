# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from decimal import Decimal

import pytest

from pydantic import ValidationError

from fastapi.testclient import TestClient

from main import app

from billing.schemas import InvoiceCreate

from billing.service import (
    calculate_payment_status,
    generate_invoice_number
)


client = TestClient(app)


# ======================================
# 2. VALID INVOICE REQUEST
# ======================================

def test_valid_invoice_request():

    data = InvoiceCreate(
        sales_order_id=1
    )

    assert data.sales_order_id == 1


# ======================================
# 3. INVALID SALES ORDER ID
# ======================================

@pytest.mark.parametrize("order_id", [0, -1])
def test_invalid_order_id(order_id):

    with pytest.raises(ValidationError):

        InvoiceCreate(
            sales_order_id=order_id
        )


# ======================================
# 4. REJECT CLIENT-SUPPLIED AMOUNT
# ======================================

def test_client_amount_rejected():

    with pytest.raises(ValidationError):

        InvoiceCreate(

            sales_order_id=1,

            total_amount="1.00"

        )


# ======================================
# 5. PAYMENT STATUS CALCULATION
# ======================================

@pytest.mark.parametrize(

    "total, paid, expected",

    [

        ("50000", "0", "UNPAID"),

        ("50000", "20000", "PARTIALLY_PAID"),

        ("50000", "50000", "PAID"),

        ("0", "0", "PAID")

    ]

)
def test_payment_status(total, paid, expected):

    assert calculate_payment_status(

        Decimal(total),

        Decimal(paid)

    ) == expected


# ======================================
# 6. UNIQUE INVOICE NUMBER
# ======================================

def test_invoice_number():

    first = generate_invoice_number()

    second = generate_invoice_number()

    assert first.startswith("INV-")

    assert first != second


# ======================================
# 7. UNAUTHORIZED ACCESS
# ======================================

@pytest.mark.parametrize(

    "endpoint",

    [

        "/invoices",

        "/invoices/1",

        "/invoices/1/balance",

        "/invoices/eligible-orders"

    ]

)
def test_unauthorized_access(endpoint):

    response = client.get(endpoint)

    assert response.status_code == 401