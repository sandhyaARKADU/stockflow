# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from main import app
from core.database import get_db
from authentication import dependencies, security

import stock_in.service as service
from stock_in.schemas import StockReceiptCreate


client = TestClient(app)


# ======================================
# 2. SCHEMA VALIDATION TESTS
# ======================================

def test_valid_stock_receipt_normalizes_optional_fields():

    data = StockReceiptCreate(
        purchase_order_id=1,
        delivery_reference="  DEL-001  ",
        notes="   ",
        items=[{"purchase_order_item_id": 10, "received_quantity": 5}],
    )

    assert data.delivery_reference == "DEL-001"
    assert data.notes is None


@pytest.mark.parametrize(
    "payload",
    [
        {"purchase_order_id": 0, "items": [{"purchase_order_item_id": 1, "received_quantity": 1}]},
        {"purchase_order_id": 1, "items": []},
        {"purchase_order_id": 1, "items": [{"purchase_order_item_id": 1, "received_quantity": 0}]},
        {"purchase_order_id": 1, "items": [{"purchase_order_item_id": 1, "received_quantity": -5}]},
        {"purchase_order_id": 1, "items": [{"purchase_order_item_id": 1, "received_quantity": True}]},
        {
            "purchase_order_id": 1,
            "items": [
                {"purchase_order_item_id": 1, "received_quantity": 2},
                {"purchase_order_item_id": 1, "received_quantity": 3},
            ],
        },
    ],
)
def test_invalid_stock_receipt_payloads(payload):

    with pytest.raises(ValidationError):
        StockReceiptCreate(**payload)


# ======================================
# 3. IDEMPOTENCY HASH NORMALIZATION
# ======================================

def test_stock_in_request_hash_normalizes_whitespace():

    first = StockReceiptCreate(
        purchase_order_id=1,
        delivery_reference=" CHALLAN-1 ",
        notes="  Note  ",
        items=[{"purchase_order_item_id": 2, "received_quantity": 5}],
    )
    second = StockReceiptCreate(
        purchase_order_id=1,
        delivery_reference="CHALLAN-1",
        notes="Note",
        items=[{"purchase_order_item_id": 2, "received_quantity": 5}],
    )

    assert service.generate_request_hash(first) == service.generate_request_hash(second)


# ======================================
# 4. ITEM VALIDATION & STATUS TRANSITIONS
# ======================================

def test_validate_receipt_items_sorts_by_product_and_checks_pending():

    order = SimpleNamespace(
        items=[
            SimpleNamespace(id=1, product_id=20, pending_quantity=5),
            SimpleNamespace(id=2, product_id=10, pending_quantity=8),
        ]
    )
    data = StockReceiptCreate(
        purchase_order_id=1,
        items=[
            {"purchase_order_item_id": 1, "received_quantity": 5},
            {"purchase_order_item_id": 2, "received_quantity": 4},
        ],
    )

    validated = service.validate_receipt_items(order, data)

    assert [pair[0].product_id for pair in validated] == [10, 20]


def test_validate_receipt_items_rejects_foreign_and_over_receipt():

    order = SimpleNamespace(
        items=[SimpleNamespace(id=1, product_id=10, pending_quantity=5)]
    )

    foreign_item = StockReceiptCreate(
        purchase_order_id=1,
        items=[{"purchase_order_item_id": 999, "received_quantity": 1}],
    )
    with pytest.raises(service.ReceiptValidationError):
        service.validate_receipt_items(order, foreign_item)

    excess_item = StockReceiptCreate(
        purchase_order_id=1,
        items=[{"purchase_order_item_id": 1, "received_quantity": 6}],
    )
    with pytest.raises(service.ReceiptValidationError):
        service.validate_receipt_items(order, excess_item)


def test_update_purchase_status_partial_and_full():

    order_partial = SimpleNamespace(
        status="APPROVED",
        items=[
            SimpleNamespace(ordered_quantity=10, received_quantity=4),
            SimpleNamespace(ordered_quantity=5, received_quantity=5),
        ],
    )
    service.update_purchase_status(order_partial)
    assert order_partial.status == "PARTIALLY_RECEIVED"

    order_full = SimpleNamespace(
        status="PARTIALLY_RECEIVED",
        items=[
            SimpleNamespace(ordered_quantity=10, received_quantity=10),
            SimpleNamespace(ordered_quantity=5, received_quantity=5),
        ],
    )
    service.update_purchase_status(order_full)
    assert order_full.status == "RECEIVED"


# ======================================
# 5. RECEIPT SERVICE WORKFLOW & ROLLBACK
# ======================================

def test_create_stock_receipt_success_and_batch_locking(monkeypatch):

    db = Mock()
    db.execute.return_value.scalar_one_or_none.return_value = None

    order = SimpleNamespace(
        id=1,
        order_number="PO-001",
        warehouse_id=3,
        status="APPROVED",
        items=[
            SimpleNamespace(
                id=11,
                product_id=100,
                ordered_quantity=10,
                received_quantity=0,
                pending_quantity=10,
            )
        ],
    )

    monkeypatch.setattr(service, "get_existing_receipt", Mock(return_value=None))
    monkeypatch.setattr(service, "get_purchase_order", Mock(return_value=order))

    batch_lock_mock = Mock()
    monkeypatch.setattr(service, "validate_active_master_data_batch", batch_lock_mock)

    inv_obj = SimpleNamespace(product_id=100, warehouse_id=3, physical_quantity=4, reserved_quantity=0)
    receive_mock = Mock(return_value=inv_obj)
    monkeypatch.setattr(service, "receive_stock", receive_mock)
    monkeypatch.setattr(service, "create_stock_movement", Mock())

    def fake_refresh(receipt):
        receipt.id = 50
        receipt.received_at = datetime.now(timezone.utc)
        receipt.purchase_order = order
        receipt.warehouse = SimpleNamespace(warehouse_name="Main WH")
        for idx, item in enumerate(receipt.items, start=1):
            item.id = idx
            item.product = SimpleNamespace(product_name="Test Product")

    db.refresh.side_effect = fake_refresh

    payload = StockReceiptCreate(
        purchase_order_id=1,
        items=[{"purchase_order_item_id": 11, "received_quantity": 4}],
    )

    response = service.create_stock_receipt(
        db=db,
        data=payload,
        user_id=2,
        idempotency_key="A" * 16,
    )

    assert response.order_number == "PO-001"
    assert order.items[0].received_quantity == 4
    assert order.status == "PARTIALLY_RECEIVED"
    batch_lock_mock.assert_called_once_with(db=db, product_ids=[100], warehouse_id=3)
    assert receive_mock.call_args.kwargs["validate_master_data"] is False
    db.commit.assert_called_once()


def test_create_stock_receipt_rejects_invalid_po_status(monkeypatch):

    db = Mock()
    db.execute.return_value.scalar_one_or_none.return_value = None
    order = SimpleNamespace(id=1, status="DRAFT", items=[])

    monkeypatch.setattr(service, "get_existing_receipt", Mock(return_value=None))
    monkeypatch.setattr(service, "get_purchase_order", Mock(return_value=order))

    payload = StockReceiptCreate(
        purchase_order_id=1,
        items=[{"purchase_order_item_id": 1, "received_quantity": 1}],
    )

    with pytest.raises(service.PurchaseStatusError):
        service.create_stock_receipt(db, payload, user_id=2, idempotency_key="B" * 16)

    db.rollback.assert_called_once()


def test_create_stock_receipt_idempotency_conflict_and_integrity_recovery(monkeypatch):

    db = Mock()
    payload = StockReceiptCreate(
        purchase_order_id=1,
        items=[{"purchase_order_item_id": 1, "received_quantity": 2}],
    )
    existing = SimpleNamespace(
        id=9,
        receipt_number="REC-1",
        purchase_order_id=1,
        purchase_order=SimpleNamespace(order_number="PO-1"),
        warehouse_id=1,
        warehouse=SimpleNamespace(warehouse_name="WH"),
        received_by=2,
        received_at=datetime.now(timezone.utc),
        delivery_reference=None,
        notes=None,
        request_hash=service.generate_request_hash(payload),
        items=[],
    )

    # Matching idempotent replay commits read tx cleanly
    monkeypatch.setattr(service, "get_existing_receipt", Mock(return_value=existing))
    res = service.create_stock_receipt(db, payload, user_id=2, idempotency_key="C" * 16)
    assert res.receipt_number == "REC-1"
    db.commit.assert_called_once()

    # Mismatched payload hash raises DuplicateReceiptError
    different_payload = StockReceiptCreate(
        purchase_order_id=1,
        items=[{"purchase_order_item_id": 1, "received_quantity": 3}],
    )
    with pytest.raises(service.DuplicateReceiptError):
        service.create_stock_receipt(db, different_payload, user_id=2, idempotency_key="C" * 16)

    # IntegrityError recovery path rolls back and returns existing receipt
    db.reset_mock()
    monkeypatch.setattr(
        service,
        "get_existing_receipt",
        Mock(side_effect=[None, existing]),
    )
    monkeypatch.setattr(
        service,
        "get_purchase_order",
        Mock(side_effect=IntegrityError("INSERT", {}, Exception("dup"))),
    )
    res_rec = service.create_stock_receipt(db, payload, user_id=2, idempotency_key="D" * 16)
    assert res_rec.receipt_number == "REC-1"
    db.rollback.assert_called_once()
    db.commit.assert_called_once()


# ======================================
# 6. AUTHORIZATION & ENDPOINT TESTS
# ======================================

@pytest.mark.parametrize(
    "endpoint",
    [
        "/stock-in",
        "/stock-in/1",
        "/stock-in/purchase-orders/1/pending-items",
    ],
)
def test_stock_in_unauthorized_access(endpoint):

    assert client.get(endpoint).status_code == 401


def test_stock_in_forbids_sales_staff(monkeypatch):

    token = security.create_access_token(user_id=5)
    sales_user = SimpleNamespace(
        id=5,
        name="Sales User",
        email="sales@example.com",
        role=SimpleNamespace(id=3, name="SALES_STAFF"),
        is_active=True,
        created_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=sales_user))
    app.dependency_overrides[get_db] = lambda: Mock()

    try:
        res = client.get("/stock-in", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_stock_in_maps_inventory_not_found_to_404(monkeypatch):

    token = security.create_access_token(user_id=2)
    wh_user = SimpleNamespace(
        id=2,
        name="Warehouse Staff",
        email="wh@example.com",
        role=SimpleNamespace(id=4, name="WAREHOUSE_STAFF"),
        is_active=True,
        token_version=1,
        created_at=datetime.now(timezone.utc),
    )

    from inventory.service import InventoryNotFoundError

    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=wh_user))
    monkeypatch.setattr(
        "stock_in.router.create_stock_receipt",
        Mock(side_effect=InventoryNotFoundError("Inventory record not found")),
    )
    app.dependency_overrides[get_db] = lambda: Mock()

    try:
        res = client.post(
            "/stock-in",
            headers={
                "Authorization": f"Bearer {token}",
                "Idempotency-Key": "E" * 16,
            },
            json={
                "purchase_order_id": 1,
                "items": [{"purchase_order_item_id": 1, "received_quantity": 1}],
            },
        )
        assert res.status_code == 404
    finally:
        app.dependency_overrides.clear()
