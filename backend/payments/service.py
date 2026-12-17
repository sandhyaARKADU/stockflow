# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import hashlib
import json

from datetime import timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError

from models.payment import Payment

from billing.service import (
    get_invoice_by_id,
    calculate_invoice_balance
)

from payments.schemas import (
    PaymentResponse,
    PaymentListResponse
)


# ======================================
# 2. BUSINESS EXCEPTIONS
# ======================================

class PaymentNotFoundError(Exception):

    pass


class PaymentValidationError(Exception):

    pass


class DuplicatePaymentError(Exception):

    pass


# ======================================
# 3. GENERATE PAYMENT NUMBER
# ======================================

def generate_payment_number():

    return f"PAY-{uuid4().hex.upper()}"


# ======================================
# 4. GENERATE REQUEST HASH
# ======================================

def generate_request_hash(data):

    payload = data.model_dump(mode="json")

    payload["amount"] = format(

        data.amount.quantize(
            Decimal("0.01")
        ),

        "f"

    )

    serialized = json.dumps(

        payload,

        sort_keys=True,

        separators=(",", ":")

    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


# ======================================
# 5. GET EXISTING PAYMENT REQUEST
# ======================================

def get_existing_payment(
    db,
    user_id,
    idempotency_key,
    lock=False
):

    statement = select(Payment).where(

        Payment.received_by == user_id,

        Payment.idempotency_key == idempotency_key

    )

    if lock:

        statement = statement.with_for_update()

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 6. BUILD PAYMENT RESPONSE
# ======================================

def build_payment_response(payment):

    created_at = payment.created_at

    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    return PaymentResponse(

        id=payment.id,

        payment_number=payment.payment_number,

        invoice_id=payment.invoice_id,

        invoice_number=payment.invoice.invoice_number,

        amount=payment.amount,

        payment_method=payment.payment_method,

        payment_date=payment.payment_date,

        transaction_reference=(
            payment.transaction_reference
        ),

        notes=payment.notes,

        received_by=payment.received_by,

        created_at=created_at

    )


# ======================================
# 7. VALIDATE PAYMENT AMOUNT
# ======================================

def validate_payment_amount(
    amount,
    outstanding_balance
):

    if amount <= 0:

        raise PaymentValidationError(
            "Payment amount must be positive"
        )

    if outstanding_balance <= 0:

        raise PaymentValidationError(
            "Invoice is already fully paid"
        )

    if amount > outstanding_balance:

        raise PaymentValidationError(
            f"Payment exceeds outstanding balance: "
            f"{outstanding_balance}"
        )


# ======================================
# 8. VALIDATE REPEATED REQUEST
# ======================================

def validate_existing_payment(
    payment,
    request_hash
):

    if payment.request_hash != request_hash:

        raise DuplicatePaymentError(
            "Idempotency key used with different data"
        )

    return build_payment_response(payment)


# ======================================
# 9. RECORD PAYMENT
# ======================================

def create_payment(
    db,
    data,
    user_id,
    idempotency_key
):

    request_hash = generate_request_hash(data)

    try:

        # Check previous successful request
        existing = get_existing_payment(

            db,

            user_id,

            idempotency_key

        )

        if existing:

            response = validate_existing_payment(
                existing,
                request_hash
            )

            db.commit()

            return response

        # Lock invoice to serialize payments
        invoice = get_invoice_by_id(

            db,

            data.invoice_id,

            lock=True

        )

        # Check duplicate again after invoice lock
        existing = get_existing_payment(

            db,

            user_id,

            idempotency_key,

            lock=True

        )

        if existing:

            response = validate_existing_payment(
                existing,
                request_hash
            )

            db.commit()

            return response

        # Read latest committed payment amounts
        balance = calculate_invoice_balance(

            db,

            invoice,

            lock_payments=True

        )

        # Prevent overpayment
        validate_payment_amount(

            data.amount,

            balance.outstanding_balance

        )

        # Create payment record
        payment = Payment(

            payment_number=generate_payment_number(),

            invoice_id=invoice.id,

            amount=data.amount,

            payment_method=data.payment_method,

            payment_date=data.payment_date,

            transaction_reference=(
                data.transaction_reference
            ),

            notes=data.notes,

            received_by=user_id,

            idempotency_key=idempotency_key,

            request_hash=request_hash

        )

        db.add(payment)

        db.flush()

        db.refresh(payment)

        response = build_payment_response(
            payment
        )

        db.commit()

        return response

    except IntegrityError:

        db.rollback()

        existing = get_existing_payment(

            db,

            user_id,

            idempotency_key

        )

        if existing:

            response = validate_existing_payment(
                existing,
                request_hash
            )

            db.commit()

            return response

        raise

    except Exception:

        db.rollback()

        raise


# ======================================
# 10. GET ALL PAYMENTS
# ======================================

def get_all_payments(
    db,
    invoice_id=None,
    page=1,
    page_size=20
):

    statement = select(Payment)

    count_statement = select(
        func.count(Payment.id)
    )

    if invoice_id is not None:

        statement = statement.where(
            Payment.invoice_id == invoice_id
        )

        count_statement = count_statement.where(
            Payment.invoice_id == invoice_id
        )

    total = db.execute(
        count_statement
    ).scalar_one()

    payments = db.execute(

        statement

        .options(selectinload(Payment.invoice))

        .order_by(Payment.id.desc())

        .offset((page - 1) * page_size)

        .limit(page_size)

    ).scalars().all()

    return PaymentListResponse(

        items=[

            build_payment_response(payment)

            for payment in payments

        ],

        total=total,

        page=page,

        page_size=page_size

    )


# ======================================
# 11. GET PAYMENT DETAILS
# ======================================

def get_payment_details(db, payment_id):

    payment = db.execute(
        select(Payment)
        .options(selectinload(Payment.invoice))
        .where(Payment.id == payment_id)
    ).scalar_one_or_none()

    if payment is None:

        raise PaymentNotFoundError(
            "Payment not found"
        )

    return build_payment_response(payment)