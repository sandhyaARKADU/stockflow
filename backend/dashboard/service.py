# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import text

from dashboard.schemas import (
    DashboardSummaryResponse,
    LowStockResponse,
    RecentTransactionResponse,
    MonthlyTrendResponse
)


# ======================================
# 2. ROLE CONFIGURATION
# ======================================

MANAGEMENT_ROLES = {
    "ADMIN",
    "MANAGER"
}

SALES_ROLES = {
    "ADMIN",
    "MANAGER",
    "SALES_STAFF"
}

SUPPLIER_ROLES = {
    "ADMIN",
    "MANAGER",
    "WAREHOUSE_STAFF"
}


# ======================================
# 3. EXECUTE SCALAR QUERY
# ======================================

def get_scalar(db, query, parameters=None):

    result = db.execute(

        text(query),

        parameters or {}

    ).scalar_one()

    return result


# ======================================
# 4. GET TOTAL PRODUCTS
# ======================================

def get_total_products(db):

    return get_scalar(

        db,

        """
        SELECT COUNT(*)
        FROM products
        WHERE is_active = 1
        """

    )


# ======================================
# 5. GET TOTAL CATEGORIES
# ======================================

def get_total_categories(db):

    return get_scalar(

        db,

        """
        SELECT COUNT(*)
        FROM categories
        WHERE is_active = 1
        """

    )


# ======================================
# 6. GET TOTAL SUPPLIERS
# ======================================

def get_total_suppliers(db):

    return get_scalar(

        db,

        """
        SELECT COUNT(*)
        FROM suppliers
        WHERE is_active = 1
        """

    )


# ======================================
# 7. GET TOTAL CUSTOMERS
# ======================================

def get_total_customers(db):

    return get_scalar(

        db,

        """
        SELECT COUNT(*)
        FROM customers
        WHERE is_active = 1
        """

    )


# ======================================
# 8. GET TOTAL WAREHOUSES
# ======================================

def get_total_warehouses(db):

    return get_scalar(

        db,

        """
        SELECT COUNT(*)
        FROM warehouses
        WHERE is_active = 1
        """

    )


# ======================================
# 9. GET TOTAL SALES
# ======================================

def get_total_sales(db):

    return get_scalar(

        db,

        """
        SELECT COALESCE(SUM(total_amount), 0)
        FROM sales_orders
        WHERE status = 'DISPATCHED'
        """

    )


# ======================================
# 10. GET TOTAL PURCHASES
# ======================================

def get_total_purchases(db):

    return get_scalar(

        db,

        """
        SELECT COALESCE(SUM(total_amount), 0)
        FROM purchase_orders
        WHERE status = 'RECEIVED'
        """

    )


# ======================================
# 11. GET PAYMENT SUMMARY
# ======================================

def get_payment_summary(db):

    total_invoiced = get_scalar(

        db,

        """
        SELECT COALESCE(SUM(total_amount), 0)
        FROM invoices
        """

    )

    total_payments = get_scalar(

        db,

        """
        SELECT COALESCE(SUM(amount), 0)
        FROM payments
        """

    )

    outstanding_balance = (

        Decimal(total_invoiced)

        - Decimal(total_payments)

    )

    return {

        "total_invoiced": total_invoiced,

        "total_payments": total_payments,

        "outstanding_balance": outstanding_balance

    }


# ======================================
# 12. GET INVENTORY SUMMARY
# ======================================

def get_inventory_summary(db):

    result = db.execute(

        text(
            """
            SELECT

                COALESCE(
                    SUM(i.physical_quantity), 0
                ) AS physical_stock,

                COALESCE(
                    SUM(i.reserved_quantity), 0
                ) AS reserved_stock,

                COALESCE(
                    SUM(
                        i.physical_quantity -
                        i.reserved_quantity
                    ), 0
                ) AS available_stock

            FROM inventory i

            INNER JOIN products p
                ON p.id = i.product_id

            INNER JOIN warehouses w
                ON w.id = i.warehouse_id

            WHERE p.is_active = 1
              AND w.is_active = 1
            """
        )

    ).mappings().one()

    return {

        "physical_stock": int(
            result["physical_stock"]
        ),

        "reserved_stock": int(
            result["reserved_stock"]
        ),

        "available_stock": int(
            result["available_stock"]
        )

    }


# ======================================
# 13. LOW STOCK BASE QUERY
# ======================================

LOW_STOCK_BASE_QUERY = """
    FROM inventory i

    INNER JOIN products p
        ON p.id = i.product_id

    INNER JOIN warehouses w
        ON w.id = i.warehouse_id

    WHERE p.is_active = 1

      AND w.is_active = 1

      AND (
          i.physical_quantity -
          i.reserved_quantity
      ) <= p.reorder_level
"""


# ======================================
# 14. GET LOW STOCK COUNT
# ======================================

def get_low_stock_count(db):

    return get_scalar(

        db,

        "SELECT COUNT(*) " + LOW_STOCK_BASE_QUERY

    )


# ======================================
# 15. GET LOW STOCK PRODUCTS
# ======================================

def get_low_stock_products(db, limit=10):

    query = """
        SELECT

            p.id AS product_id,

            p.product_name,

            p.sku,

            w.id AS warehouse_id,

            w.warehouse_name,

            i.physical_quantity,

            i.reserved_quantity,

            (
                i.physical_quantity -
                i.reserved_quantity
            ) AS available_quantity,

            p.reorder_level

    """ + LOW_STOCK_BASE_QUERY + """

        ORDER BY
            available_quantity ASC,
            p.id ASC,
            w.id ASC

        LIMIT :limit
    """

    rows = db.execute(

        text(query),

        {"limit": limit}

    ).mappings().all()

    return [

        LowStockResponse(**dict(row))

        for row in rows

    ]


# ======================================
# 16. GET PENDING SALES ORDERS
# ======================================

def get_pending_sales_orders(db):

    return get_scalar(

        db,

        """
        SELECT COUNT(*)
        FROM sales_orders

        WHERE status IN (

            'DRAFT',

            'CONFIRMED',

            'PARTIALLY_DISPATCHED'

        )
        """

    )


# ======================================
# 17. GET PENDING PURCHASE ORDERS
# ======================================

def get_pending_purchase_orders(db):

    return get_scalar(

        db,

        """
        SELECT COUNT(*)
        FROM purchase_orders

        WHERE status IN (

            'DRAFT',

            'APPROVED',

            'PARTIALLY_RECEIVED'

        )
        """

    )


# ======================================
# 18. BUILD DASHBOARD SUMMARY
# ======================================

def get_dashboard_summary(db, role):

    inventory = get_inventory_summary(db)

    summary = {

        "total_products": get_total_products(db),

        "total_categories": get_total_categories(db),

        "total_warehouses": get_total_warehouses(db),

        "physical_stock": inventory["physical_stock"],

        "reserved_stock": inventory["reserved_stock"],

        "available_stock": inventory["available_stock"],

        "low_stock_count": get_low_stock_count(db),

        "generated_at": datetime.now(timezone.utc)

    }

    # Supplier information

    if role in SUPPLIER_ROLES:

        summary["total_suppliers"] = (
            get_total_suppliers(db)
        )

    # Sales and payment information

    if role in SALES_ROLES:

        summary["total_customers"] = (
            get_total_customers(db)
        )

        summary["total_sales"] = (
            get_total_sales(db)
        )

        summary["pending_sales_orders"] = (
            get_pending_sales_orders(db)
        )

        summary.update(
            get_payment_summary(db)
        )

    # Purchase financial information

    if role in MANAGEMENT_ROLES:

        summary["total_purchases"] = (
            get_total_purchases(db)
        )

    # Operational purchase information

    if role in SUPPLIER_ROLES:

        summary["pending_purchase_orders"] = (
            get_pending_purchase_orders(db)
        )

    # Warehouse staff require dispatch workload

    if role == "WAREHOUSE_STAFF":

        summary["pending_sales_orders"] = (
            get_pending_sales_orders(db)
        )

    return DashboardSummaryResponse(
        **summary
    )


# ======================================
# 19. GET RECENT STOCK TRANSACTIONS
# ======================================

def get_recent_transactions(db, limit=10):

    rows = db.execute(

        text(
            """
            SELECT

                sm.id,

                p.product_name,

                w.warehouse_name,

                sm.movement_type,

                sm.physical_delta AS physical_change,

                sm.reserved_delta AS reserved_change,

                sm.created_at

            FROM stock_movements sm

            INNER JOIN products p
                ON p.id = sm.product_id

            INNER JOIN warehouses w
                ON w.id = sm.warehouse_id

            ORDER BY
                sm.created_at DESC,
                sm.id DESC

            LIMIT :limit
            """
        ),

        {"limit": limit}

    ).mappings().all()

    transactions = []

    for row in rows:

        data = dict(row)

        created_at = data["created_at"]

        if created_at.tzinfo is None:

            data["created_at"] = created_at.replace(
                tzinfo=timezone.utc
            )

        transactions.append(

            RecentTransactionResponse(**data)

        )

    return transactions


# ======================================
# 20. GENERATE LAST SIX MONTHS
# ======================================

def get_last_six_months():

    today = datetime.now(timezone.utc).date()

    months = []

    current_index = (

        today.year * 12

        + today.month - 1

    )

    for offset in range(5, -1, -1):

        month_index = current_index - offset

        year, month = divmod(
            month_index,
            12
        )

        months.append(
            f"{year:04d}-{month + 1:02d}"
        )

    return months


# ======================================
# 21. BUILD MONTHLY TREND
# ======================================

def build_monthly_trend(rows, months):

    records = {

        row["month"]: row

        for row in rows

    }

    result = []

    for month in months:

        record = records.get(month)

        result.append(

            MonthlyTrendResponse(

                month=month,

                total_amount=(

                    record["total_amount"]

                    if record

                    else Decimal("0.00")

                ),

                total_orders=(

                    record["total_orders"]

                    if record

                    else 0

                )

            )

        )

    return result


# ======================================
# 22. GET MONTHLY SALES TREND
# ======================================

def get_sales_trend(db):

    months = get_last_six_months()

    start_date = months[0] + "-01"

    rows = db.execute(

        text(
            """
            SELECT

                DATE_FORMAT(
                    order_date,
                    '%Y-%m'
                ) AS month,

                COALESCE(
                    SUM(total_amount), 0
                ) AS total_amount,

                COUNT(*) AS total_orders

            FROM sales_orders

            WHERE status = 'DISPATCHED'

              AND order_date >= :start_date

            GROUP BY
                DATE_FORMAT(order_date, '%Y-%m')

            ORDER BY month ASC
            """
        ),

        {"start_date": start_date}

    ).mappings().all()

    return build_monthly_trend(
        rows,
        months
    )


# ======================================
# 23. GET MONTHLY PURCHASE TREND
# ======================================

def get_purchase_trend(db):

    months = get_last_six_months()

    start_date = months[0] + "-01"

    rows = db.execute(

        text(
            """
            SELECT

                DATE_FORMAT(
                    order_date,
                    '%Y-%m'
                ) AS month,

                COALESCE(
                    SUM(total_amount), 0
                ) AS total_amount,

                COUNT(*) AS total_orders

            FROM purchase_orders

            WHERE status = 'RECEIVED'

              AND order_date >= :start_date

            GROUP BY
                DATE_FORMAT(order_date, '%Y-%m')

            ORDER BY month ASC
            """
        ),

        {"start_date": start_date}

    ).mappings().all()

    return build_monthly_trend(
        rows,
        months
    )
