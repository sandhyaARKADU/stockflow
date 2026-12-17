# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import date
from decimal import Decimal

import pytest

from pydantic import ValidationError

from fastapi.testclient import TestClient

from main import app

from payments.schemas import PaymentCreate

from payments.service import (
    validate_payment_amount,
    PaymentValidationError,
    generate_request_hash
)


client = TestClient(app)


# ======================================
# 2. VALID PAYMENT REQUEST
# ======================================

def test_valid_payment():

    data = PaymentCreate(

        invoice_id=1,

        amount="1000.00",

        payment_method="UPI",

        payment_date=date.today()

    )

    assert data.amount == Decimal("1000.00")


# ======================================
# 3. INVALID PAYMENT AMOUNT
# ======================================

@pytest.mark.parametrize(

    "amount",

    ["0", "-100", "10.123"]

)
def test_invalid_payment_amount(amount):

    with pytest.raises(ValidationError):

        PaymentCreate(

            invoice_id=1,

            amount=amount,

            payment_method="CASH",

            payment_date=date.today()

        )


# ======================================
# 4. INVALID PAYMENT METHOD
# ======================================

def test_invalid_payment_method():

    with pytest.raises(ValidationError):

        PaymentCreate(

            invoice_id=1,

            amount="100.00",

            payment_method="INVALID",

            payment_date=date.today()

        )


# ======================================
# 5. VALID PARTIAL PAYMENT
# ======================================

def test_partial_payment():

    validate_payment_amount(

        Decimal("20000.00"),

        Decimal("50000.00")

    )


# ======================================
# 6. VALID FULL PAYMENT
# ======================================

def test_full_payment():

    validate_payment_amount(

        Decimal("50000.00"),

        Decimal("50000.00")

    )


# ======================================
# 7. PREVENT OVERPAYMENT
# ======================================

def test_overpayment():

    with pytest.raises(PaymentValidationError):

        validate_payment_amount(

            Decimal("60000.00"),

            Decimal("50000.00")

        )


# ======================================
# 8. PREVENT PAYMENT ON PAID INVOICE
# ======================================

def test_already_paid_invoice():

    with pytest.raises(PaymentValidationError):

        validate_payment_amount(

            Decimal("100.00"),

            Decimal("0.00")

        )


# ======================================
# 9. IDEMPOTENCY HASH
# ======================================

def test_request_hash():

    first = PaymentCreate(

        invoice_id=1,

        amount="100.0",

        payment_method="CASH",

        payment_date=date.today()

    )

    second = PaymentCreate(

        invoice_id=1,

        amount="100.00",

        payment_method="CASH",

        payment_date=date.today()

    )

    assert generate_request_hash(first) == (

        generate_request_hash(second)

    )


# ======================================
# 10. UNAUTHORIZED ACCESS
# ======================================

@pytest.mark.parametrize(

    "endpoint",

    ["/payments", "/payments/1"]

)
def test_unauthorized_access(endpoint):

    response = client.get(endpoint)

    assert response.status_code == 401