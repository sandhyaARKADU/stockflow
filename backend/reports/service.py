# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

import csv
import io

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from math import ceil

from sqlalchemy import text

from reports.schemas import (
    ReportColumn,
    ReportSummary,
    ReportResponse
)


# ======================================
# 2. CUSTOM EXCEPTIONS
# ======================================

class ReportValidationError(Exception):
    pass


class ReportExportLimitError(Exception):
    pass


# ======================================
# 3. REPORT CONFIGURATION
# ======================================

MAX_EXPORT_ROWS = 50000


REPORT_CONFIG = {

    "sales": {
        "title": "Sales Report",
        "date_column": "so.order_date",
        "warehouse_column": "so.warehouse_id",
        "amount_column": "total_amount",
        "order_by": "order_date DESC, id DESC",
        "columns": [
            ("order_number", "Order Number", "text"),
            ("customer_name", "Customer", "text"),
            ("warehouse_name", "Warehouse", "text"),
            ("order_date", "Order Date", "date"),
            ("status", "Status", "text"),
            ("total_amount", "Total Amount", "currency")
        ],
        "query": """
            SELECT
                so.id,
                so.order_number,
                c.customer_name,
                w.warehouse_name,
                so.order_date,
                so.status,
                so.total_amount

            FROM sales_orders so

            INNER JOIN customers c
                ON c.id = so.customer_id

            INNER JOIN warehouses w
                ON w.id = so.warehouse_id

            WHERE so.status = 'DISPATCHED'
        """
    },

    "purchases": {
        "title": "Purchase Report",
        "date_column": "po.order_date",
        "warehouse_column": "po.warehouse_id",
        "amount_column": "total_amount",
        "order_by": "order_date DESC, id DESC",
        "columns": [
            ("order_number", "Order Number", "text"),
            ("company_name", "Supplier", "text"),
            ("warehouse_name", "Warehouse", "text"),
            ("order_date", "Order Date", "date"),
            ("status", "Status", "text"),
            ("total_amount", "Total Amount", "currency")
        ],
        "query": """
            SELECT
                po.id,
                po.order_number,
                s.company_name,
                w.warehouse_name,
                po.order_date,
                po.status,
                po.total_amount

            FROM purchase_orders po

            INNER JOIN suppliers s
                ON s.id = po.supplier_id

            INNER JOIN warehouses w
                ON w.id = po.warehouse_id

            WHERE po.status = 'RECEIVED'
        """
    },

    "inventory": {
        "title": "Inventory Report",
        "date_column": None,
        "warehouse_column": "i.warehouse_id",
        "amount_column": None,
        "order_by": "product_id ASC, warehouse_id ASC",
        "columns": [
            ("sku", "SKU", "text"),
            ("product_name", "Product", "text"),
            ("warehouse_name", "Warehouse", "text"),
            ("physical_quantity", "Physical", "number"),
            ("reserved_quantity", "Reserved", "number"),
            ("available_quantity", "Available", "number"),
            ("reorder_level", "Reorder Level", "number"),
            ("stock_status", "Stock Status", "text")
        ],
        "query": """
            SELECT
                p.id AS product_id,
                w.id AS warehouse_id,
                p.sku,
                p.product_name,
                w.warehouse_name,
                i.physical_quantity,
                i.reserved_quantity,

                (
                    i.physical_quantity -
                    i.reserved_quantity
                ) AS available_quantity,

                p.reorder_level,

                CASE
                    WHEN i.physical_quantity -
                         i.reserved_quantity = 0
                    THEN 'OUT OF STOCK'

                    WHEN i.physical_quantity -
                         i.reserved_quantity <= p.reorder_level
                    THEN 'LOW STOCK'

                    ELSE 'IN STOCK'

                END AS stock_status

            FROM inventory i

            INNER JOIN products p
                ON p.id = i.product_id

            INNER JOIN warehouses w
                ON w.id = i.warehouse_id

            -- Intentionally keep all rows for historical audit completeness;
            -- active-only totals are shown on Dashboard cards.
            WHERE 1 = 1
        """
    },

    "stock-movements": {
        "title": "Stock Movement Report",
        "date_column": "sm.created_at",
        "warehouse_column": "sm.warehouse_id",
        "amount_column": None,
        "order_by": "created_at DESC, id DESC",
        "columns": [
            ("sku", "SKU", "text"),
            ("product_name", "Product", "text"),
            ("warehouse_name", "Warehouse", "text"),
            ("movement_type", "Movement Type", "text"),
            ("physical_change", "Physical Change", "number"),
            ("reserved_change", "Reserved Change", "number"),
            ("created_at", "Transaction Date", "datetime")
        ],
        "query": """
            SELECT
                sm.id,
                p.sku,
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

            WHERE 1 = 1
        """
    },

    "payments": {
        "title": "Payment Report",
        "date_column": "pay.payment_date",
        "warehouse_column": "so.warehouse_id",
        "amount_column": "amount",
        "order_by": "payment_date DESC, id DESC",
        "columns": [
            ("id", "Payment ID", "number"),
            ("invoice_number", "Invoice Number", "text"),
            ("customer_name", "Customer", "text"),
            ("payment_method", "Payment Method", "text"),
            ("payment_date", "Payment Date", "date"),
            ("amount", "Amount", "currency")
        ],
        "query": """
            SELECT
                pay.id,
                inv.invoice_number,
                c.customer_name,
                pay.payment_method,
                pay.payment_date,
                pay.amount

            FROM payments pay

            INNER JOIN invoices inv
                ON inv.id = pay.invoice_id

            INNER JOIN sales_orders so
                ON so.id = inv.sales_order_id

            INNER JOIN customers c
                ON c.id = so.customer_id

            WHERE 1 = 1
        """
    },

    "outstanding": {
        "title": "Outstanding Balance Report",
        "date_column": "inv.created_at",
        "warehouse_column": "so.warehouse_id",
        "amount_column": "outstanding_amount",
        "order_by": "outstanding_amount DESC, id DESC",
        "columns": [
            ("invoice_number", "Invoice Number", "text"),
            ("customer_name", "Customer", "text"),
            ("invoice_date", "Invoice Date", "date"),
            ("total_amount", "Invoice Amount", "currency"),
            ("paid_amount", "Paid Amount", "currency"),
            ("outstanding_amount", "Outstanding", "currency")
        ],
        "query": """
            SELECT
                inv.id,
                inv.invoice_number,
                c.customer_name,
                DATE(inv.created_at) AS invoice_date,
                inv.total_amount,

                COALESCE(
                    payment_totals.paid_amount, 0
                ) AS paid_amount,

                (
                    inv.total_amount -
                    COALESCE(payment_totals.paid_amount, 0)
                ) AS outstanding_amount

            FROM invoices inv

            INNER JOIN sales_orders so
                ON so.id = inv.sales_order_id

            INNER JOIN customers c
                ON c.id = so.customer_id

            LEFT JOIN (

                SELECT
                    p.invoice_id,
                    SUM(p.amount) AS paid_amount

                FROM payments p

                INNER JOIN invoices inv_f
                    ON inv_f.id = p.invoice_id

                INNER JOIN sales_orders so_f
                    ON so_f.id = inv_f.sales_order_id

                WHERE 1 = 1
                /*OUTSTANDING_PAYMENT_FILTERS*/

                GROUP BY p.invoice_id

            ) payment_totals

                ON payment_totals.invoice_id = inv.id

            WHERE inv.total_amount >
                COALESCE(payment_totals.paid_amount, 0)
        """
    }
}


# ======================================
# 4. VALIDATE REPORT FILTERS
# ======================================

def validate_filters(
    report_type,
    start_date,
    end_date
):

    config = REPORT_CONFIG[report_type]

    if start_date and end_date:

        if start_date > end_date:

            raise ReportValidationError(
                "Start date cannot be after end date"
            )

    if end_date == date.max:

        raise ReportValidationError(
            "End date is outside supported range"
        )

    if config["date_column"] is None:

        if start_date or end_date:

            raise ReportValidationError(
                "Date filters are not supported "
                "for current inventory reports"
            )


# ======================================
# 5. BUILD FILTERED SQL QUERY
# ======================================

def build_report_query(
    report_type,
    start_date=None,
    end_date=None,
    warehouse_id=None
):

    validate_filters(
        report_type,
        start_date,
        end_date
    )

    config = REPORT_CONFIG[report_type]

    query = config["query"]

    parameters = {}

    date_column = config["date_column"]

    warehouse_column = config["warehouse_column"]

    payment_filters = []

    if start_date:

        query += f" AND {date_column} >= :start_date"

        parameters["start_date"] = start_date

        payment_filters.append("inv_f.created_at >= :start_date")

    if end_date:

        query += f" AND {date_column} < :end_exclusive"

        parameters["end_exclusive"] = (
            end_date + timedelta(days=1)
        )

        payment_filters.append("inv_f.created_at < :end_exclusive")

    if warehouse_id is not None:

        query += (
            f" AND {warehouse_column} = :warehouse_id"
        )

        parameters["warehouse_id"] = warehouse_id

        payment_filters.append("so_f.warehouse_id = :warehouse_id")

    if report_type == "outstanding":

        filter_clause = (
            "AND " + " AND ".join(payment_filters)
            if payment_filters
            else ""
        )

        query = query.replace(
            "/*OUTSTANDING_PAYMENT_FILTERS*/",
            filter_clause
        )

    return query, parameters


# ======================================
# 6. BUILD REPORT COLUMN CONFIGURATION
# ======================================

def get_report_columns(report_type):

    config = REPORT_CONFIG[report_type]

    return [

        ReportColumn(
            key=key,
            label=label,
            data_type=data_type
        )

        for key, label, data_type in config["columns"]

    ]


# ======================================
# 7. GET REPORT SUMMARY
# ======================================

def get_report_summary(
    db,
    report_type,
    query,
    parameters
):

    config = REPORT_CONFIG[report_type]

    fields = [
        "COUNT(*) AS total_records"
    ]

    amount_column = config["amount_column"]

    if amount_column:

        fields.append(
            f"COALESCE(SUM({amount_column}), 0)"
            " AS total_amount"
        )

    if report_type == "inventory":

        fields.extend([

            "COALESCE(SUM(physical_quantity), 0)"
            " AS physical_stock",

            "COALESCE(SUM(reserved_quantity), 0)"
            " AS reserved_stock",

            "COALESCE(SUM(available_quantity), 0)"
            " AS available_stock"

        ])

    summary_query = f"""
        SELECT {", ".join(fields)}
        FROM ({query}) AS report_data
    """

    result = db.execute(

        text(summary_query),

        parameters

    ).mappings().one()

    return ReportSummary(**dict(result))


# ======================================
# 8. NORMALIZE DATABASE VALUES
# ======================================

def normalize_value(value):

    if isinstance(value, datetime):

        if value.tzinfo is None:

            return value.replace(
                tzinfo=timezone.utc
            )

    return value


# ======================================
# 9. GET REPORT ROWS
# ======================================

def get_report_rows(
    db,
    report_type,
    query,
    parameters,
    limit,
    offset=0
):

    config = REPORT_CONFIG[report_type]

    final_query = f"""
        SELECT *

        FROM ({query}) AS report_data

        ORDER BY {config["order_by"]}

        LIMIT :limit

        OFFSET :offset
    """

    rows = db.execute(

        text(final_query),

        {
            **parameters,
            "limit": limit,
            "offset": offset
        }

    ).mappings().all()

    columns = get_report_columns(report_type)

    return [

        {

            column.key: normalize_value(
                row[column.key]
            )

            for column in columns

        }

        for row in rows

    ]


# ======================================
# 10. GENERATE PAGINATED REPORT
# ======================================

def generate_report(
    db,
    report_type,
    start_date=None,
    end_date=None,
    warehouse_id=None,
    page=1,
    page_size=20
):

    query, parameters = build_report_query(

        report_type,

        start_date,

        end_date,

        warehouse_id

    )

    summary = get_report_summary(

        db,

        report_type,

        query,

        parameters

    )

    rows = get_report_rows(

        db,

        report_type,

        query,

        parameters,

        limit=page_size,

        offset=(page - 1) * page_size

    )

    return ReportResponse(

        report_type=report_type,

        title=REPORT_CONFIG[report_type]["title"],

        columns=get_report_columns(report_type),

        items=rows,

        summary=summary,

        page=page,

        page_size=page_size,

        total_pages=ceil(
            summary.total_records / page_size
        ),

        generated_at=datetime.now(timezone.utc)

    )


# ======================================
# 11. PREVENT CSV FORMULA INJECTION
# ======================================

def safe_csv_value(value):

    if value is None:

        return ""

    if isinstance(value, (int, Decimal)):

        return value

    if isinstance(value, (date, datetime)):

        return value.isoformat()

    value = str(value)

    if value.lstrip().startswith(
        ("=", "+", "-", "@")
    ) or value.startswith(
        ("\t", "\r", "\n")
    ):

        return "'" + value

    return value


# ======================================
# 12. EXPORT COMPLETE FILTERED REPORT
# ======================================

def export_report_csv(
    db,
    report_type,
    start_date=None,
    end_date=None,
    warehouse_id=None
):

    query, parameters = build_report_query(

        report_type,

        start_date,

        end_date,

        warehouse_id

    )

    summary = get_report_summary(

        db,

        report_type,

        query,

        parameters

    )

    if summary.total_records > MAX_EXPORT_ROWS:

        raise ReportExportLimitError(
            "Report exceeds 50000 records. "
            "Please apply additional filters."
        )

    rows = get_report_rows(

        db,

        report_type,

        query,

        parameters,

        limit=MAX_EXPORT_ROWS + 1

    )

    if len(rows) > MAX_EXPORT_ROWS:

        raise ReportExportLimitError(
            "Report exceeds export limit"
        )

    columns = get_report_columns(report_type)

    output = io.StringIO(newline="")

    writer = csv.writer(output)

    writer.writerow([

        column.label

        for column in columns

    ])

    for row in rows:

        writer.writerow([

            safe_csv_value(
                row[column.key]
            )

            for column in columns

        ])

    return output.getvalue()
