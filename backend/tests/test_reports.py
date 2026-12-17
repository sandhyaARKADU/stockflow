# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import date
from decimal import Decimal

import pytest

from fastapi import HTTPException
from fastapi.testclient import TestClient

from main import app

from reports.service import (
    REPORT_CONFIG,
    build_report_query,
    safe_csv_value,
    ReportValidationError
)

from reports.router import (
    validate_report_permission
)


client = TestClient(app)


def test_stock_movement_report_aliases_delta_columns():

    config = REPORT_CONFIG["stock-movements"]

    assert "sm.physical_delta AS physical_change" in config["query"]
    assert "sm.reserved_delta AS reserved_change" in config["query"]
    assert ("physical_change", "Physical Change", "number") in config["columns"]
    assert ("reserved_change", "Reserved Change", "number") in config["columns"]


def test_stock_movement_report_filters_keep_inclusive_end_date():

    query, parameters = build_report_query(
        "stock-movements",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 10),
        warehouse_id=3
    )

    assert "sm.created_at >= :start_date" in query
    assert "sm.created_at < :end_exclusive" in query
    assert "sm.warehouse_id = :warehouse_id" in query
    assert parameters["start_date"] == date(2026, 12, 1)
    assert parameters["end_exclusive"] == date(2026, 12, 11)
    assert parameters["warehouse_id"] == 3


def test_outstanding_report_uses_created_at_date_alias():

    config = REPORT_CONFIG["outstanding"]

    assert config["date_column"] == "inv.created_at"
    assert "DATE(inv.created_at) AS invoice_date" in config["query"]
    assert ("invoice_date", "Invoice Date", "date") in config["columns"]

    query, parameters = build_report_query(
        "outstanding",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 10)
    )

    assert "inv.created_at >= :start_date" in query
    assert "inv.created_at < :end_exclusive" in query
    assert parameters["start_date"] == date(2026, 12, 1)
    assert parameters["end_exclusive"] == date(2026, 12, 11)


# ======================================
# 2. TEST DATE FILTERS
# ======================================

def test_date_filters():

    query, parameters = build_report_query(

        "sales",

        start_date=date(2026, 12, 1),

        end_date=date(2026, 12, 10)

    )

    assert ":start_date" in query

    assert ":end_exclusive" in query

    assert parameters["start_date"] == date(
        2026, 12, 1
    )

    assert parameters["end_exclusive"] == date(
        2026, 12, 11
    )


# ======================================
# 3. TEST INVALID DATE RANGE
# ======================================

def test_invalid_date_range():

    with pytest.raises(ReportValidationError):

        build_report_query(

            "sales",

            start_date=date(2026, 12, 10),

            end_date=date(2026, 12, 1)

        )


# ======================================
# 4. TEST WAREHOUSE FILTER
# ======================================

def test_warehouse_filter():

    query, parameters = build_report_query(

        "inventory",

        warehouse_id=1

    )

    assert ":warehouse_id" in query

    assert parameters["warehouse_id"] == 1


# ======================================
# 5. TEST INVENTORY DATE RESTRICTION
# ======================================

def test_inventory_date_filter():

    with pytest.raises(ReportValidationError):

        build_report_query(

            "inventory",

            start_date=date(2026, 12, 1)

        )


# ======================================
# 6. TEST CSV FORMULA PROTECTION
# ======================================

@pytest.mark.parametrize(

    "value",

    [

        "=1+1",

        "+SUM(A1:A2)",

        "-1+2",

        "@SUM(A1:A2)",

        "\t=1+1"

    ]

)
def test_csv_formula_protection(value):

    result = safe_csv_value(value)

    assert result.startswith("'")


# ======================================
# 7. TEST CSV NUMERIC VALUES
# ======================================

def test_csv_numeric_value():

    assert safe_csv_value(-50) == -50

    assert safe_csv_value(
        Decimal("500.00")
    ) == Decimal("500.00")


# ======================================
# 8. TEST UNAUTHORIZED REPORT ACCESS
# ======================================

@pytest.mark.parametrize(

    "report_type",

    [

        "sales",

        "purchases",

        "inventory",

        "stock-movements",

        "payments",

        "outstanding"

    ]

)
def test_unauthorized_report(report_type):

    response = client.get(

        f"/reports/{report_type}"

    )

    assert response.status_code == 401


# ======================================
# 9. TEST ALLOWED REPORT PERMISSIONS
# ======================================

@pytest.mark.parametrize(

    "report_type, role",

    [

        ("sales", "ADMIN"),

        ("purchases", "MANAGER"),

        ("sales", "SALES_STAFF"),

        ("inventory", "WAREHOUSE_STAFF"),

        ("stock-movements", "WAREHOUSE_STAFF"),

        ("payments", "SALES_STAFF")

    ]

)
def test_allowed_report_permission(
    report_type,
    role
):

    validate_report_permission(

        report_type,

        role

    )


# ======================================
# 10. TEST FORBIDDEN REPORT PERMISSIONS
# ======================================

@pytest.mark.parametrize(

    "report_type, role",

    [

        ("purchases", "SALES_STAFF"),

        ("sales", "WAREHOUSE_STAFF"),

        ("payments", "WAREHOUSE_STAFF"),

        ("outstanding", "WAREHOUSE_STAFF")

    ]

)
def test_forbidden_report_permission(
    report_type,
    role
):

    with pytest.raises(HTTPException) as error:

        validate_report_permission(

            report_type,

            role

        )

    assert error.value.status_code == 403
