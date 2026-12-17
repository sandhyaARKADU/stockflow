# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from decimal import Decimal
from datetime import datetime, timezone

from unittest.mock import Mock

import pytest

from fastapi.testclient import TestClient

from main import app

from dashboard import service


client = TestClient(app)


@pytest.mark.parametrize(
    "rows, expected_count",
    [
        ([], 0),
        (
            [
                {
                    "id": 1,
                    "product_name": "QA Product",
                    "warehouse_name": "QA Warehouse",
                    "movement_type": "PURCHASE_RECEIPT",
                    "physical_change": 5,
                    "reserved_change": 0,
                    "created_at": datetime.now(timezone.utc)
                }
            ],
            1
        )
    ]
)
def test_recent_transactions_uses_delta_columns(
    rows,
    expected_count
):

    db = Mock()
    db.execute.return_value.mappings.return_value.all.return_value = rows

    result = service.get_recent_transactions(db)

    assert len(result) == expected_count

    query = db.execute.call_args.args[0].text
    assert "sm.physical_delta AS physical_change" in query
    assert "sm.reserved_delta AS reserved_change" in query

    if rows:
        assert result[0].physical_change == 5
        assert result[0].reserved_change == 0


# ======================================
# 2. TEST LAST SIX MONTHS
# ======================================

def test_last_six_months():

    months = service.get_last_six_months()

    assert len(months) == 6

    assert len(set(months)) == 6

    assert months == sorted(months)


# ======================================
# 3. TEST EMPTY MONTHLY TREND
# ======================================

def test_empty_monthly_trend():

    months = service.get_last_six_months()

    result = service.build_monthly_trend(

        [],

        months

    )

    assert len(result) == 6

    assert all(

        item.total_amount == Decimal("0.00")

        for item in result

    )

    assert all(

        item.total_orders == 0

        for item in result

    )


# ======================================
# 4. TEST MONTHLY TREND VALUES
# ======================================

def test_monthly_trend_values():

    months = service.get_last_six_months()

    rows = [

        {

            "month": months[-1],

            "total_amount": Decimal("50000.00"),

            "total_orders": 5

        }

    ]

    result = service.build_monthly_trend(

        rows,

        months

    )

    assert result[-1].total_amount == Decimal("50000.00")

    assert result[-1].total_orders == 5

    assert result[0].total_orders == 0


# ======================================
# 5. TEST UNAUTHORIZED ENDPOINTS
# ======================================

@pytest.mark.parametrize(

    "endpoint",

    [

        "/dashboard/summary",

        "/dashboard/low-stock",

        "/dashboard/recent-transactions",

        "/dashboard/sales-trend",

        "/dashboard/purchase-trend"

    ]

)
def test_unauthorized_dashboard(endpoint):

    response = client.get(endpoint)

    assert response.status_code == 401


# ======================================
# 6. TEST ROLE-BASED SUMMARY
# ======================================

@pytest.mark.parametrize(

    "role, sales_allowed, purchase_allowed",

    [

        ("ADMIN", True, True),

        ("MANAGER", True, True),

        ("SALES_STAFF", True, False),

        ("WAREHOUSE_STAFF", False, False)

    ]

)
def test_role_based_summary(

    monkeypatch,

    role,

    sales_allowed,

    purchase_allowed

):

    count_functions = [

        "get_total_products",

        "get_total_categories",

        "get_total_warehouses",

        "get_total_suppliers",

        "get_total_customers",

        "get_total_sales",

        "get_total_purchases",

        "get_low_stock_count",

        "get_pending_sales_orders",

        "get_pending_purchase_orders"

    ]

    for function_name in count_functions:

        monkeypatch.setattr(

            service,

            function_name,

            Mock(return_value=10)

        )

    monkeypatch.setattr(

        service,

        "get_inventory_summary",

        Mock(

            return_value={

                "physical_stock": 100,

                "reserved_stock": 30,

                "available_stock": 70

            }

        )

    )

    monkeypatch.setattr(

        service,

        "get_payment_summary",

        Mock(

            return_value={

                "total_invoiced": Decimal("50000"),

                "total_payments": Decimal("20000"),

                "outstanding_balance": Decimal("30000")

            }

        )

    )

    result = service.get_dashboard_summary(

        Mock(),

        role

    )

    assert result.available_stock == 70

    assert (

        result.total_sales is not None

    ) == sales_allowed

    assert (

        result.total_purchases is not None

    ) == purchase_allowed

    assert (

        result.total_payments is not None

    ) == sales_allowed

    assert (

        result.outstanding_balance is not None

    ) == sales_allowed

    if not sales_allowed:

        service.get_payment_summary.assert_not_called()

    if not purchase_allowed:

        service.get_total_purchases.assert_not_called()
