# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select, func, exists
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError

from models.invoice import Invoice
from models.invoice_item import InvoiceItem
from models.payment import Payment
from models.sales_order import SalesOrder

from sales_orders.service import (
    get_sales_order,
    SalesNotFoundError
)

from billing.schemas import (
    InvoiceResponse,
    InvoiceItemResponse,
    InvoiceBalanceResponse,
    InvoiceListResponse,
    EligibleInvoiceOrder,
    EligibleInvoiceOrderList
)


# ======================================
# 2. BUSINESS EXCEPTIONS
# ======================================

class InvoiceNotFoundError(Exception):

    pass


class InvoiceValidationError(Exception):

    pass


class DuplicateInvoiceError(Exception):

    pass


# ======================================
# 3. GENERATE INVOICE NUMBER
# ======================================

def generate_invoice_number():

    return f"INV-{uuid4().hex.upper()}"


# ======================================
# 4. GET INVOICE BY ID
# ======================================

def get_invoice_by_id(
    db,
    invoice_id,
    lock=False
):

    statement = select(Invoice).where(
        Invoice.id == invoice_id
    )

    if lock:

        statement = (

            statement.with_for_update()

            .execution_options(
                populate_existing=True
            )

        )

    else:

        statement = statement.options(
            selectinload(Invoice.sales_order),
            selectinload(Invoice.items)
        )

    invoice = db.execute(
        statement
    ).scalar_one_or_none()

    if invoice is None:

        raise InvoiceNotFoundError(
            "Invoice not found"
        )

    return invoice


# ======================================
# 5. GET INVOICE BY SALES ORDER
# ======================================

def get_invoice_by_sales_order(
    db,
    sales_order_id,
    lock=False
):

    statement = select(Invoice).where(
        Invoice.sales_order_id == sales_order_id
    )

    if lock:

        statement = statement.with_for_update()

    return db.execute(
        statement
    ).scalar_one_or_none()


# ======================================
# 6. CALCULATE PAYMENT STATUS
# ======================================

def calculate_payment_status(
    total_amount,
    paid_amount
):

    if paid_amount >= total_amount:

        return "PAID"

    if paid_amount == Decimal("0.00"):

        return "UNPAID"

    return "PARTIALLY_PAID"


# ======================================
# 7. CALCULATE INVOICE BALANCE
# ======================================

def calculate_invoice_balance(
    db,
    invoice,
    lock_payments=False
):

    if lock_payments:

        # Current locking read for payment transactions
        amounts = db.execute(

            select(Payment.amount)

            .where(
                Payment.invoice_id == invoice.id
            )

            .with_for_update()

        ).scalars().all()

        paid_amount = sum(
            amounts,
            Decimal("0.00")
        )

    else:

        paid_amount = db.execute(

            select(
                func.coalesce(
                    func.sum(Payment.amount),
                    0
                )
            )

            .where(
                Payment.invoice_id == invoice.id
            )

        ).scalar_one()

    total_amount = Decimal(invoice.total_amount)

    paid_amount = Decimal(paid_amount)

    outstanding = total_amount - paid_amount

    return InvoiceBalanceResponse(

        invoice_id=invoice.id,

        total_amount=total_amount,

        paid_amount=paid_amount,

        outstanding_balance=outstanding,

        payment_status=calculate_payment_status(
            total_amount,
            paid_amount
        )

    )


# ======================================
# 8. BUILD INVOICE RESPONSE
# ======================================

def build_invoice_response(db, invoice, paid_amount=None):

    if paid_amount is None:

        balance = calculate_invoice_balance(
            db,
            invoice
        )

        paid_amount = balance.paid_amount
        outstanding_balance = balance.outstanding_balance
        payment_status = balance.payment_status

    else:

        total_amount = Decimal(invoice.total_amount)
        paid_amount = Decimal(paid_amount)
        outstanding_balance = total_amount - paid_amount
        payment_status = calculate_payment_status(
            total_amount,
            paid_amount
        )

    created_at = invoice.created_at

    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    return InvoiceResponse(

        id=invoice.id,

        invoice_number=invoice.invoice_number,

        sales_order_id=invoice.sales_order_id,

        order_number=invoice.sales_order.order_number,

        customer_id=invoice.customer_id,

        customer_name=invoice.customer_name,

        total_amount=invoice.total_amount,

        paid_amount=paid_amount,

        outstanding_balance=outstanding_balance,

        payment_status=payment_status,

        created_by=invoice.created_by,

        created_at=created_at,

        items=[

            InvoiceItemResponse.model_validate(item)

            for item in invoice.items

        ]

    )


# ======================================
# 9. GENERATE INVOICE
# ======================================

def create_invoice(
    db,
    data,
    user_id
):

    try:

        # Lock existing sales order
        order = get_sales_order(

            db,

            data.sales_order_id,

            lock=True

        )

        # Validate dispatch status
        if order.status != "DISPATCHED":

            raise InvoiceValidationError(
                "Only fully dispatched orders can be invoiced"
            )

        if not order.items:

            raise InvoiceValidationError(
                "Sales order has no products"
            )

        if any(

            item.dispatched_quantity
            != item.ordered_quantity

            for item in order.items

        ):

            raise InvoiceValidationError(
                "All products must be dispatched"
            )

        # Prevent duplicate invoice
        existing = get_invoice_by_sales_order(

            db,

            order.id,

            lock=True

        )

        if existing:

            raise DuplicateInvoiceError(
                "Invoice already exists for this sales order"
            )

        invoice_items = []

        total_amount = Decimal("0.00")

        # Copy authoritative sales order prices
        for item in order.items:

            line_total = (

                Decimal(item.ordered_quantity)

                * Decimal(item.unit_price)

            ).quantize(Decimal("0.01"))

            if line_total != item.line_total:

                raise InvoiceValidationError(
                    "Sales order item amount mismatch"
                )

            total_amount += line_total

            invoice_items.append(

                InvoiceItem(

                    product_id=item.product_id,

                    product_name=item.product.product_name,

                    sku=item.product.sku,

                    quantity=item.ordered_quantity,

                    unit_price=item.unit_price,

                    line_total=line_total

                )

            )

        if total_amount != order.total_amount:

            raise InvoiceValidationError(
                "Sales order total amount mismatch"
            )

        # Create invoice header
        invoice = Invoice(

            invoice_number=generate_invoice_number(),

            sales_order_id=order.id,

            customer_id=order.customer_id,

            customer_name=order.customer.customer_name,

            total_amount=total_amount,

            created_by=user_id,

            items=invoice_items

        )

        db.add(invoice)

        db.flush()

        db.refresh(invoice)

        response = build_invoice_response(
            db,
            invoice
        )

        # Save header and items together
        db.commit()

        return response

    except SalesNotFoundError as error:

        db.rollback()

        raise InvoiceNotFoundError(
            str(error)
        ) from error

    except IntegrityError:

        db.rollback()

        existing = get_invoice_by_sales_order(
            db,
            data.sales_order_id
        )

        if existing:

            raise DuplicateInvoiceError(
                "Invoice already exists"
            )

        raise

    except Exception:

        db.rollback()

        raise


# ======================================
# 10. GET ALL INVOICES
# ======================================

def get_all_invoices(
    db,
    page=1,
    page_size=20
):

    total = db.execute(

        select(func.count(Invoice.id))

    ).scalar_one()

    invoices = db.execute(

        select(Invoice)

        .options(
            selectinload(Invoice.sales_order),
            selectinload(Invoice.items)
        )

        .order_by(Invoice.id.desc())

        .offset((page - 1) * page_size)

        .limit(page_size)

    ).scalars().all()

    paid_totals = {}

    if invoices:

        invoice_ids = [inv.id for inv in invoices]

        rows = db.execute(
            select(
                Payment.invoice_id,
                func.coalesce(func.sum(Payment.amount), 0)
            )
            .where(Payment.invoice_id.in_(invoice_ids))
            .group_by(Payment.invoice_id)
        ).all()

        paid_totals = {
            row[0]: Decimal(row[1])
            for row in rows
        }

    return InvoiceListResponse(

        items=[

            build_invoice_response(
                db,
                invoice,
                paid_amount=paid_totals.get(
                    invoice.id,
                    Decimal("0.00")
                )
            )

            for invoice in invoices

        ],

        total=total,

        page=page,

        page_size=page_size

    )


# ======================================
# 11. GET INVOICE DETAILS
# ======================================

def get_invoice_details(db, invoice_id):

    invoice = get_invoice_by_id(
        db,
        invoice_id
    )

    return build_invoice_response(
        db,
        invoice
    )


# ======================================
# 12. GET INVOICE BALANCE
# ======================================

def get_invoice_balance(db, invoice_id):

    invoice = get_invoice_by_id(
        db,
        invoice_id
    )

    return calculate_invoice_balance(
        db,
        invoice
    )


# ======================================
# 13. GET ELIGIBLE SALES ORDERS
# ======================================

def get_eligible_invoice_orders(
    db,
    page=1,
    page_size=20
):

    condition = (

        SalesOrder.status == "DISPATCHED",

        ~exists().where(
            Invoice.sales_order_id == SalesOrder.id
        )

    )

    total = db.execute(

        select(func.count(SalesOrder.id))

        .where(*condition)

    ).scalar_one()

    orders = db.execute(

        select(SalesOrder)

        .options(selectinload(SalesOrder.customer))

        .where(*condition)

        .order_by(SalesOrder.id.desc())

        .offset((page - 1) * page_size)

        .limit(page_size)

    ).scalars().all()

    return EligibleInvoiceOrderList(

        items=[

            EligibleInvoiceOrder(

                id=order.id,

                order_number=order.order_number,

                customer_name=order.customer.customer_name,

                total_amount=order.total_amount

            )

            for order in orders

        ],

        total=total,

        page=page,

        page_size=page_size

    )