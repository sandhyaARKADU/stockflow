# ======================================
# REGRESSION TESTS FOR STABILIZATION FIXES
# ======================================

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import app
from core import config as core_config
from core.database import get_db
from authentication import dependencies, security

import inventory.service as inventory_service
import payments.schemas as payment_schemas
import purchase_orders.service as purchase_service
import reports.service as report_service
import sales_orders.service as sales_service
import users.schemas as user_schemas
import users.service as user_service
import warehouses.schemas as warehouse_schemas
import warehouses.service as warehouse_service
import products.service as product_service
import billing.service as billing_service
import dashboard.service as dashboard_service


client = TestClient(app)


# ======================================
# 1. PAYMENT BUSINESS TIMEZONE DATE REGRESSION (REV-011)
# ======================================

def test_payment_date_uses_configured_business_timezone(monkeypatch):

    # 20:30 UTC on Dec 15 == 02:00 IST on Dec 16
    early_morning_ist_in_utc = datetime(2026, 12, 15, 20, 30, tzinfo=timezone.utc)

    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return early_morning_ist_in_utc.astimezone(tz) if tz else early_morning_ist_in_utc

    monkeypatch.setattr(core_config, "datetime", FixedDatetime)
    monkeypatch.setattr(core_config.settings, "business_timezone", "Asia/Kolkata")

    valid_ist_same_day = payment_schemas.PaymentCreate(
        invoice_id=1,
        amount="100.00",
        payment_method="CASH",
        payment_date=date(2026, 12, 16),
    )
    assert valid_ist_same_day.payment_date == date(2026, 12, 16)

    with pytest.raises(ValidationError):
        payment_schemas.PaymentCreate(
            invoice_id=1,
            amount="100.00",
            payment_method="CASH",
            payment_date=date(2026, 12, 17),
        )

    # Under UTC, 2026-12-16 is still rejected at 20:30 UTC on Dec 15
    monkeypatch.setattr(core_config.settings, "business_timezone", "UTC")
    with pytest.raises(ValidationError):
        payment_schemas.PaymentCreate(
            invoice_id=1,
            amount="100.00",
            payment_method="CASH",
            payment_date=date(2026, 12, 16),
        )


# ======================================
# 2. USERS PAGE UPPER BOUND & SELF-ROLE CHECK
# ======================================

def test_users_list_rejects_unbounded_page(monkeypatch):

    token = security.create_access_token(user_id=1)
    admin = SimpleNamespace(
        id=1,
        name="Admin",
        email="admin@example.com",
        role=SimpleNamespace(id=1, name="ADMIN"),
        is_active=True,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=admin))
    app.dependency_overrides[get_db] = lambda: Mock()

    try:
        res = client.get(
            "/users?page=1000001",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_update_user_role_rejects_self_role_even_when_same_role(monkeypatch):

    db = Mock()
    admin_role = SimpleNamespace(id=1, name="ADMIN")
    admin_user = SimpleNamespace(
        id=1,
        name="Admin",
        email="admin@example.com",
        role_id=1,
        role=admin_role,
        is_active=True,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(user_service, "get_locked_user", Mock(return_value=admin_user))
    monkeypatch.setattr(user_service, "get_role_by_name", Mock(return_value=admin_role))

    with pytest.raises(user_service.SelfRoleChangeError):
        user_service.update_user_role(
            db=db,
            user_id=1,
            role_data=user_schemas.UserRoleUpdate(role="ADMIN"),
            current_user_id=1,
        )

    db.rollback.assert_called_once()


# ======================================
# 3. SCHEMA NORMALIZATION REGRESSIONS
# ======================================

def test_user_schema_trims_email_and_collapses_name_whitespace():

    user = user_schemas.UserCreate(
        name="  John   Doe  ",
        email="  JOHN@Example.COM ",
        password="StrongPassword123",
        role="MANAGER",
    )

    assert user.name == "John Doe"
    assert user.email == "john@example.com"


def test_warehouse_schema_normalizes_formatted_phone_before_length_check():

    wh = warehouse_schemas.WarehouseCreate(
        warehouse_code="WH-99",
        warehouse_name="North Hub",
        phone=" +91 (987) 654-3210  ",
        address="100 Industrial Estate",
        city="Hyderabad",
        state="Telangana",
        postal_code="500001",
    )

    assert wh.phone == "+919876543210"


# ======================================
# 4. INVENTORY SALES HELPERS & BATCH LOCKING
# ======================================

@pytest.mark.parametrize("bad_qty", [0, -1, True, False, 1.5, inventory_service.MAX_STOCK_QUANTITY + 1])
def test_sales_inventory_helpers_validate_quantity(bad_qty):

    db = Mock()

    with pytest.raises(inventory_service.SalesInventoryError):
        inventory_service.reserve_sales_stock(db, 1, 1, bad_qty, validate_master_data=False)

    with pytest.raises(inventory_service.SalesInventoryError):
        inventory_service.release_sales_stock(db, 1, 1, bad_qty)

    with pytest.raises(inventory_service.SalesInventoryError):
        inventory_service.dispatch_sales_stock(db, 1, 1, bad_qty)


def test_sales_inventory_helpers_flush_changes():

    db = Mock()
    inv = SimpleNamespace(physical_quantity=50, reserved_quantity=10)
    db.execute.return_value.scalar_one_or_none.return_value = inv

    inventory_service.reserve_sales_stock(db, 1, 1, 5, validate_master_data=False)
    assert inv.reserved_quantity == 15
    assert db.flush.call_count == 1

    inventory_service.release_sales_stock(db, 1, 1, 3)
    assert inv.reserved_quantity == 12
    assert db.flush.call_count == 2

    inventory_service.dispatch_sales_stock(db, 1, 1, 12)
    assert inv.physical_quantity == 38
    assert inv.reserved_quantity == 0
    assert db.flush.call_count == 3


def test_validate_active_master_data_batch_locks_sorted_products_then_warehouse(monkeypatch):

    call_log = []

    def fake_get_product(db, product_id, lock=False):
        call_log.append(("product", product_id, lock))
        return SimpleNamespace(id=product_id, is_active=True)

    def fake_get_warehouse(db, warehouse_id, lock=False):
        call_log.append(("warehouse", warehouse_id, lock))
        return SimpleNamespace(id=warehouse_id, is_active=True)

    monkeypatch.setattr(inventory_service, "get_product", fake_get_product)
    monkeypatch.setattr(inventory_service, "get_warehouse", fake_get_warehouse)

    inventory_service.validate_active_master_data_batch(Mock(), [30, 10, 20, 10], warehouse_id=7)

    assert call_log == [
        ("product", 10, True),
        ("product", 20, True),
        ("product", 30, True),
        ("warehouse", 7, True),
    ]


# ======================================
# 5. REPORTS METADATA & OUTSTANDING QUERY FILTERING
# ======================================

def test_stock_movement_report_uses_datetime_data_type():

    columns = report_service.get_report_columns("stock-movements")
    created_col = next(c for c in columns if c.key == "created_at")

    assert created_col.data_type == "datetime"


def test_outstanding_report_pushes_filters_into_payment_subquery():

    query, params = report_service.build_report_query(
        "outstanding",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 10),
        warehouse_id=4,
    )

    assert "inv_f.created_at >= :start_date" in query
    assert "inv_f.created_at < :end_exclusive" in query
    assert "so_f.warehouse_id = :warehouse_id" in query
    assert "/*OUTSTANDING_PAYMENT_FILTERS*/" not in query
    assert params["warehouse_id"] == 4


# ======================================
# 6. BILLING GROUPED AGGREGATION (NO N+1)
# ======================================

def test_get_all_invoices_uses_single_grouped_payment_query():

    db = Mock()
    inv1 = SimpleNamespace(
        id=1,
        invoice_number="INV-1",
        sales_order_id=10,
        sales_order=SimpleNamespace(order_number="SO-10"),
        customer_id=2,
        customer_name="Cust A",
        total_amount=Decimal("500.00"),
        created_by=1,
        created_at=datetime.now(timezone.utc),
        items=[],
    )
    inv2 = SimpleNamespace(
        id=2,
        invoice_number="INV-2",
        sales_order_id=11,
        sales_order=SimpleNamespace(order_number="SO-11"),
        customer_id=3,
        customer_name="Cust B",
        total_amount=Decimal("300.00"),
        created_by=1,
        created_at=datetime.now(timezone.utc),
        items=[],
    )

    count_res = Mock()
    count_res.scalar_one.return_value = 2
    list_res = Mock()
    list_res.scalars.return_value.all.return_value = [inv1, inv2]
    pay_res = Mock()
    pay_res.all.return_value = [(1, Decimal("200.00"))]

    db.execute.side_effect = [count_res, list_res, pay_res]

    result = billing_service.get_all_invoices(db, page=1, page_size=20)

    # Exactly 3 SQL statements total (count + invoices + grouped payments), never O(N)
    assert db.execute.call_count == 3
    assert result.items[0].paid_amount == Decimal("200.00")
    assert result.items[0].outstanding_balance == Decimal("300.00")
    assert result.items[0].payment_status == "PARTIALLY_PAID"
    assert result.items[1].paid_amount == Decimal("0.00")
    assert result.items[1].payment_status == "UNPAID"


# ======================================
# 7. DEACTIVATION INTEGRITY GUARDS
# ======================================

def test_warehouse_deactivation_blocked_when_stock_exists(monkeypatch):

    db = Mock()
    monkeypatch.setattr(
        warehouse_service,
        "get_locked_warehouse",
        Mock(return_value=SimpleNamespace(id=1, is_active=True)),
    )
    db.execute.return_value.scalar_one_or_none.return_value = 99

    with pytest.raises(warehouse_service.WarehouseDeactivationError):
        warehouse_service.deactivate_warehouse(db, 1)

    db.rollback.assert_called_once()


def test_product_deactivation_blocked_when_stock_exists(monkeypatch):

    db = Mock()
    monkeypatch.setattr(
        product_service,
        "get_locked_product",
        Mock(return_value=SimpleNamespace(id=1, is_active=True)),
    )
    db.execute.return_value.scalar_one_or_none.return_value = 88

    with pytest.raises(product_service.ProductDeactivationError):
        product_service.deactivate_product(db, 1)

    db.rollback.assert_called_once()


# ======================================
# 8. DASHBOARD SUMMARY ACTIVE FILTERING
# ======================================

def test_dashboard_inventory_summary_filters_active_master_data():

    db = Mock()
    db.execute.return_value.mappings.return_value.one.return_value = {
        "physical_stock": 100,
        "reserved_stock": 20,
        "available_stock": 80,
    }

    summary = dashboard_service.get_inventory_summary(db)
    sql = db.execute.call_args.args[0].text

    assert "p.is_active = 1" in sql
    assert "w.is_active = 1" in sql
    assert summary["available_stock"] == 80


# ======================================
# 9. WAREHOUSE PHONE NON-STRING INPUTS (REV-003)
# ======================================

@pytest.mark.parametrize(
    "bad_phone",
    [1234567890, True, False, ["+919999999999"], {"number": "+919999999999"}],
)
def test_warehouse_phone_rejects_non_string_with_422(monkeypatch, bad_phone):

    token = security.create_access_token(user_id=1)
    admin = SimpleNamespace(
        id=1,
        name="Admin",
        email="admin@example.com",
        role=SimpleNamespace(id=1, name="ADMIN"),
        is_active=True,
        token_version=1,
        created_at=datetime.now(timezone.utc),
    )
    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=admin))
    app.dependency_overrides[get_db] = lambda: Mock()

    payload = {
        "warehouse_code": "WH-TEST-01",
        "warehouse_name": "Test Warehouse",
        "address": "123 QA Street",
        "city": "Hyderabad",
        "state": "Telangana",
        "phone": bad_phone,
    }

    try:
        res_create = client.post(
            "/warehouses",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )
        assert res_create.status_code == 422

        res_update = client.put(
            "/warehouses/1",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )
        assert res_update.status_code == 422
    finally:
        app.dependency_overrides.clear()


# ======================================
# 10. PO & SO LOCKING AND EAGER LOADING (REV-001, REV-006)
# ======================================

def test_get_purchase_order_locks_items_and_attaches_eager_options(monkeypatch):

    order = SimpleNamespace(id=10, items=[])
    locked_items = [SimpleNamespace(id=101, product_id=5)]

    db = Mock()
    order_res = Mock()
    order_res.scalar_one_or_none.return_value = order
    items_res = Mock()
    items_res.scalars.return_value.all.return_value = locked_items
    db.execute.side_effect = [order_res, items_res]

    captured = {}

    def fake_set_committed(obj, attr, val):
        captured["obj"] = obj
        captured["attr"] = attr
        captured["val"] = val
        setattr(obj, attr, val)

    monkeypatch.setattr(purchase_service, "set_committed_value", fake_set_committed)

    loaded = purchase_service.get_purchase_order(db, 10, lock=True)
    assert loaded is order
    assert db.execute.call_count == 2
    assert captured["val"] == locked_items

    # Unlocked read configures eager options cleanly
    db_unlocked = Mock()
    db_unlocked.execute.return_value.scalar_one_or_none.return_value = order
    purchase_service.get_purchase_order(db_unlocked, 10, lock=False)
    stmt = db_unlocked.execute.call_args.args[0]
    assert len(stmt._with_options) == 3

    # Sales order unlocked read also attaches eager options cleanly
    db_so = Mock()
    db_so.execute.return_value.scalar_one_or_none.return_value = SimpleNamespace(id=20)
    sales_service.get_sales_order(db_so, 20, lock=False)
    so_stmt = db_so.execute.call_args.args[0]
    assert len(so_stmt._with_options) == 3
