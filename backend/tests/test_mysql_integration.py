# ======================================
# ISOLATED MYSQL INTEGRATION & MIGRATION TESTS
# ======================================
# Runs ONLY when STOCKFLOW_TEST_DB_URL (pointing strictly to stockflow_v2_test_db)
# is provided, or when core.config.settings.db_name == "stockflow_v2_test_db".
# Never runs against stockflow_v2_db or any business database.

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from urllib.parse import urlparse

import pytest
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from alembic import command
from alembic.config import Config

from core.config import BASE_DIR, settings
from models.category import Category
from models.customer import Customer
from models.inventory import Inventory
from models.product import Product
from models.role import Role
from models.sales_order import SalesOrder
from models.supplier import Supplier
from models.user import User
from models.warehouse import Warehouse

from authentication.security import create_access_token, hash_password
from authentication.schemas import ChangePasswordRequest
from authentication.service import change_password
from authentication.dependencies import get_current_user
from billing.schemas import InvoiceCreate
from billing.service import calculate_invoice_balance, create_invoice, get_invoice_by_id
from inventory.service import SalesInventoryError
from payments.schemas import PaymentCreate
from payments.service import PaymentValidationError, create_payment
from products.service import ProductDeactivationError, deactivate_product
from purchase_orders.schemas import PurchaseOrderCreate
from purchase_orders.service import (
    PurchaseStatusError,
    approve_purchase_order,
    cancel_purchase_order,
    create_purchase_order,
)
from sales_orders.schemas import SalesOrderCreate
from sales_orders.service import confirm_sales_order, create_sales_order
from stock_in.schemas import StockReceiptCreate
from stock_in.service import ReceiptValidationError, create_stock_receipt
from stock_out.schemas import StockDispatchCreate
from stock_out.service import create_stock_dispatch
from warehouses.service import WarehouseDeactivationError, deactivate_warehouse


pytestmark = pytest.mark.integration


def resolve_isolated_test_db_url() -> str | None:

    env_url = os.getenv("STOCKFLOW_TEST_DB_URL", "").strip()

    if env_url:

        parsed = urlparse(env_url)
        db_name = parsed.path.lstrip("/")

        if db_name != "stockflow_v2_test_db":
            raise RuntimeError(
                f"Refusing to run integration tests on non-test database: {db_name!r}"
            )

        return env_url

    if settings.db_name == "stockflow_v2_test_db":

        return (
            f"mysql+pymysql://{settings.db_user}:"
            f"{settings.db_password.get_secret_value()}@"
            f"{settings.db_host}:{settings.db_port}/stockflow_v2_test_db"
            "?charset=utf8mb4"
        )

    return None


@pytest.fixture(scope="module")
def mysql_test_session_factory():

    db_url = resolve_isolated_test_db_url()

    if db_url is None:
        pytest.skip(
            "Isolated MySQL test DB credentials not configured "
            "(set STOCKFLOW_TEST_DB_URL for stockflow_v2_test_db)."
        )

    engine = create_engine(db_url, pool_pre_ping=True, pool_size=8, max_overflow=8)

    try:
        with engine.connect() as conn:
            current_db = conn.execute(text("SELECT DATABASE()")).scalar_one()
            if current_db != "stockflow_v2_test_db":
                raise RuntimeError(f"Unsafe target database: {current_db}")
    except Exception as exc:
        engine.dispose()
        pytest.skip(f"Unable to connect to stockflow_v2_test_db: {exc}")

    SessionFactory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    yield engine, SessionFactory

    engine.dispose()


def _seed_master_data(SessionFactory):

    suffix = os.urandom(4).hex()
    with SessionFactory() as db:
        role = db.query(Role).filter(Role.name == "ADMIN").first()
        if role is None:
            role = Role(name="ADMIN", description="Test Admin")
            db.add(role)
            db.flush()

        user = User(
            name=f"QA Admin {suffix}",
            email=f"qa_admin_{suffix}@example.com",
            hashed_password=hash_password("QaSyntheticPass123!"),
            role_id=role.id,
            is_active=True,
        )
        cat = Category(name=f"QA Cat {suffix}", is_active=True)
        sup = Supplier(
            company_name=f"QA Sup {suffix}",
            contact_person="QA Contact",
            phone="+919999999999",
            is_active=True,
        )
        cust = Customer(
            customer_name=f"QA Cust {suffix}",
            customer_type="INDIVIDUAL",
            phone="+918888888888",
            is_active=True,
        )
        wh = Warehouse(
            warehouse_code=f"WH-{suffix.upper()}",
            warehouse_name=f"QA WH {suffix}",
            address="123 QA Street",
            city="Hyderabad",
            state="Telangana",
            is_active=True,
        )
        db.add_all([user, cat, sup, cust, wh])
        db.flush()

        prod = Product(
            sku=f"SKU-{suffix.upper()}",
            product_name=f"QA Product {suffix}",
            category_id=cat.id,
            supplier_id=sup.id,
            purchase_price=Decimal("30000.00"),
            selling_price=Decimal("40000.00"),
            unit="PIECE",
            reorder_level=10,
            is_active=True,
        )
        db.add(prod)
        db.commit()
        return suffix, user.id, sup.id, cust.id, wh.id, prod.id


def test_alembic_migrations_on_isolated_test_db(mysql_test_session_factory):

    engine, _ = mysql_test_session_factory
    migrator_url = os.getenv("STOCKFLOW_TEST_MIGRATION_URL", "").strip()

    if not migrator_url:
        pytest.skip(
            "STOCKFLOW_TEST_MIGRATION_URL not provided for isolated migration verification."
        )

    parsed = urlparse(migrator_url)
    if parsed.path.lstrip("/") != "stockflow_v2_test_db":
        raise RuntimeError("Migration test URL must target stockflow_v2_test_db")

    alembic_cfg = Config(str(BASE_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", migrator_url.replace("%", "%%"))

    command.upgrade(alembic_cfg, "head")
    command.downgrade(alembic_cfg, "99c16b281814")
    command.upgrade(alembic_cfg, "head")

    inspector = inspect(engine)
    po_indexes = {idx["name"] for idx in inspector.get_indexes("purchase_orders")}
    so_indexes = {idx["name"] for idx in inspector.get_indexes("sales_orders")}
    user_cols = {col["name"]: col for col in inspector.get_columns("users")}

    assert "ix_purchase_orders_order_date" in po_indexes
    assert "ix_sales_orders_order_date" in so_indexes
    assert "token_version" in user_cols
    assert user_cols["token_version"]["nullable"] is False


def test_end_to_end_mysql_transactions_and_constraints(mysql_test_session_factory):

    _, SessionFactory = mysql_test_session_factory
    suffix, user_id, sup_id, cust_id, wh_id, prod_id = _seed_master_data(SessionFactory)

    with SessionFactory() as db:

        # Verify FK constraint enforcement
        with pytest.raises(IntegrityError):
            db.add(
                Product(
                    sku=f"BAD-{suffix.upper()}",
                    product_name="Invalid Category",
                    category_id=999999999,
                    purchase_price=Decimal("10.00"),
                    selling_price=Decimal("20.00"),
                    unit="PIECE",
                )
            )
            db.flush()
        db.rollback()

        # Verify Unique constraint enforcement
        with pytest.raises(IntegrityError):
            db.add(Category(name=f"QA Cat {suffix}", is_active=True))
            db.flush()
        db.rollback()

        # Purchase -> Approve -> Receive 100
        po = create_purchase_order(
            db,
            PurchaseOrderCreate(
                supplier_id=sup_id,
                warehouse_id=wh_id,
                order_date=date.today(),
                items=[{"product_id": prod_id, "ordered_quantity": 100, "unit_price": "30000.00"}],
            ),
            user_id,
        )
        approve_purchase_order(db, po.id, user_id)
        create_stock_receipt(
            db,
            StockReceiptCreate(
                purchase_order_id=po.id,
                items=[{"purchase_order_item_id": po.items[0].id, "received_quantity": 100}],
            ),
            user_id,
            idempotency_key=f"rec_{suffix}_00000001",
        )

        # Sales -> Confirm (20) -> Dispatch (20) -> Invoice (800,000) -> Payments (300k + 500k)
        so = create_sales_order(
            db,
            SalesOrderCreate(
                customer_id=cust_id,
                warehouse_id=wh_id,
                order_date=date.today(),
                items=[{"product_id": prod_id, "ordered_quantity": 20}],
            ),
            user_id,
        )
        confirm_sales_order(db, so.id, user_id)

        inv_row = db.query(Inventory).filter(
            Inventory.product_id == prod_id, Inventory.warehouse_id == wh_id
        ).one()
        assert inv_row.physical_quantity == 100
        assert inv_row.reserved_quantity == 20

        create_stock_dispatch(
            db,
            StockDispatchCreate(
                sales_order_id=so.id,
                items=[{"sales_order_item_id": so.items[0].id, "dispatched_quantity": 20}],
            ),
            user_id,
            idempotency_key=f"dsp_{suffix}_00000001",
        )
        db.refresh(inv_row)
        assert inv_row.physical_quantity == 80
        assert inv_row.reserved_quantity == 0

        invoice = create_invoice(db, InvoiceCreate(sales_order_id=so.id), user_id)
        assert invoice.total_amount == Decimal("800000.00")

        p1 = create_payment(
            db,
            PaymentCreate(
                invoice_id=invoice.id,
                amount="300000.00",
                payment_method="UPI",
                payment_date=date.today(),
            ),
            user_id,
            idempotency_key=f"pay_{suffix}_00000001",
        )
        assert p1.amount == Decimal("300000.00")
        bal1 = calculate_invoice_balance(db, get_invoice_by_id(db, invoice.id))
        assert bal1.outstanding_balance == Decimal("500000.00")
        assert bal1.payment_status == "PARTIALLY_PAID"

        with pytest.raises(PaymentValidationError):
            create_payment(
                db,
                PaymentCreate(
                    invoice_id=invoice.id,
                    amount="600000.00",
                    payment_method="CASH",
                    payment_date=date.today(),
                ),
                user_id,
                idempotency_key=f"pay_{suffix}_00000002",
            )

        p2 = create_payment(
            db,
            PaymentCreate(
                invoice_id=invoice.id,
                amount="500000.00",
                payment_method="BANK_TRANSFER",
                payment_date=date.today(),
            ),
            user_id,
            idempotency_key=f"pay_{suffix}_00000003",
        )
        assert p2.amount == Decimal("500000.00")
        bal2 = calculate_invoice_balance(db, get_invoice_by_id(db, invoice.id))
        assert bal2.outstanding_balance == Decimal("0.00")
        assert bal2.payment_status == "PAID"


def test_concurrent_receipts_reservations_dispatches_and_payments(mysql_test_session_factory):

    _, SessionFactory = mysql_test_session_factory
    suffix, user_id, sup_id, cust_id, wh_id, prod_id = _seed_master_data(SessionFactory)

    with SessionFactory() as db:
        po = create_purchase_order(
            db,
            PurchaseOrderCreate(
                supplier_id=sup_id,
                warehouse_id=wh_id,
                order_date=date.today(),
                items=[{"product_id": prod_id, "ordered_quantity": 20, "unit_price": "100.00"}],
            ),
            user_id,
        )
        approve_purchase_order(db, po.id, user_id)
        po_id = po.id
        po_item_id = po.items[0].id

    # 1. Concurrent idempotent duplicate receipt with same key -> exactly 1 receipt created
    dup_key = f"conc_rec_{suffix}_001"

    def do_dup_receipt(_):
        with SessionFactory() as tdb:
            res = create_stock_receipt(
                tdb,
                StockReceiptCreate(
                    purchase_order_id=po_id,
                    items=[{"purchase_order_item_id": po_item_id, "received_quantity": 10}],
                ),
                user_id,
                idempotency_key=dup_key,
            )
            return res.receipt_number

    with ThreadPoolExecutor(max_workers=4) as pool:
        rec_numbers = list(pool.map(do_dup_receipt, range(4)))

    assert len(set(rec_numbers)) == 1

    # Receive remaining 10 units
    with SessionFactory() as db:
        create_stock_receipt(
            db,
            StockReceiptCreate(
                purchase_order_id=po_id,
                items=[{"purchase_order_item_id": po_item_id, "received_quantity": 10}],
            ),
            user_id,
            idempotency_key=f"conc_rec_{suffix}_002",
        )
        inv_row = db.query(Inventory).filter(
            Inventory.product_id == prod_id, Inventory.warehouse_id == wh_id
        ).one()
        assert inv_row.physical_quantity == 20

        # Create 2 draft sales orders each requesting 15 units (total 30 > 20 available)
        so1 = create_sales_order(
            db,
            SalesOrderCreate(
                customer_id=cust_id,
                warehouse_id=wh_id,
                order_date=date.today(),
                items=[{"product_id": prod_id, "ordered_quantity": 15}],
            ),
            user_id,
        )
        so2 = create_sales_order(
            db,
            SalesOrderCreate(
                customer_id=cust_id,
                warehouse_id=wh_id,
                order_date=date.today(),
                items=[{"product_id": prod_id, "ordered_quantity": 15}],
            ),
            user_id,
        )
        so_ids = [so1.id, so2.id]

    # 2. Concurrent stock reservations -> 1 succeeds, 1 fails with SalesInventoryError
    def do_confirm(order_id):
        with SessionFactory() as tdb:
            try:
                confirm_sales_order(tdb, order_id, user_id)
                return ("ok", order_id)
            except SalesInventoryError:
                return ("insufficient", order_id)

    with ThreadPoolExecutor(max_workers=2) as pool:
        confirm_results = list(pool.map(do_confirm, so_ids))

    ok_orders = [oid for status_tag, oid in confirm_results if status_tag == "ok"]
    fail_orders = [oid for status_tag, oid in confirm_results if status_tag == "insufficient"]
    assert len(ok_orders) == 1
    assert len(fail_orders) == 1

    winning_so_id = ok_orders[0]
    with SessionFactory() as db:
        inv_row = db.query(Inventory).filter(
            Inventory.product_id == prod_id, Inventory.warehouse_id == wh_id
        ).one()
        assert inv_row.physical_quantity == 20
        assert inv_row.reserved_quantity == 15
        so_win = db.query(SalesOrder).filter_by(id=winning_so_id).one()
        so_item_id = so_win.items[0].id

    # 3. Concurrent dispatches on winning order (two workers trying 10 each against 15)
    def do_dispatch(idx):
        with SessionFactory() as tdb:
            try:
                create_stock_dispatch(
                    tdb,
                    StockDispatchCreate(
                        sales_order_id=winning_so_id,
                        items=[{"sales_order_item_id": so_item_id, "dispatched_quantity": 10}],
                    ),
                    user_id,
                    idempotency_key=f"conc_dsp_{suffix}_{idx:04d}",
                )
                return "ok"
            except Exception:
                return "rejected"

    with ThreadPoolExecutor(max_workers=2) as pool:
        dsp_results = list(pool.map(do_dispatch, [1, 2]))

    assert dsp_results.count("ok") == 1
    assert dsp_results.count("rejected") == 1

    # Dispatch remaining 5 units and create invoice (15 * 40,000 = 600,000)
    with SessionFactory() as db:
        create_stock_dispatch(
            db,
            StockDispatchCreate(
                sales_order_id=winning_so_id,
                items=[{"sales_order_item_id": so_item_id, "dispatched_quantity": 5}],
            ),
            user_id,
            idempotency_key=f"conc_dsp_{suffix}_0003",
        )
        inv_row = db.query(Inventory).filter(
            Inventory.product_id == prod_id, Inventory.warehouse_id == wh_id
        ).one()
        assert inv_row.physical_quantity == 5
        assert inv_row.reserved_quantity == 0

        invoice = create_invoice(db, InvoiceCreate(sales_order_id=winning_so_id), user_id)
        inv_id = invoice.id
        assert invoice.total_amount == Decimal("600000.00")

    # 4. Concurrent payments: 4 workers each try to pay 400,000 on 600,000 invoice -> exactly 1 succeeds
    def do_payment(idx):
        with SessionFactory() as tdb:
            try:
                create_payment(
                    tdb,
                    PaymentCreate(
                        invoice_id=inv_id,
                        amount="400000.00",
                        payment_method="UPI",
                        payment_date=date.today(),
                    ),
                    user_id,
                    idempotency_key=f"conc_pay_{suffix}_{idx:04d}",
                )
                return "ok"
            except PaymentValidationError:
                return "overpay_rejected"

    with ThreadPoolExecutor(max_workers=4) as pool:
        pay_results = list(pool.map(do_payment, range(1, 5)))

    assert pay_results.count("ok") == 1
    assert pay_results.count("overpay_rejected") == 3

    with SessionFactory() as db:
        inv_loaded = get_invoice_by_id(db, inv_id)
        from billing.service import calculate_invoice_balance
        bal = calculate_invoice_balance(db, inv_loaded)
        assert bal.paid_amount == Decimal("400000.00")
        assert bal.outstanding_balance == Decimal("200000.00")
        assert bal.payment_status == "PARTIALLY_PAID"


def test_po_stock_in_concurrency_deactivation_locks_and_jwt_invalidation(
    mysql_test_session_factory,
):

    _, SessionFactory = mysql_test_session_factory
    suffix, user_id, sup_id, cust_id, wh_id, prod_id = _seed_master_data(SessionFactory)

    # 1. Create PO for 100 units & approve
    with SessionFactory() as db:
        po = create_purchase_order(
            db,
            PurchaseOrderCreate(
                supplier_id=sup_id,
                warehouse_id=wh_id,
                order_date=date.today(),
                items=[{"product_id": prod_id, "ordered_quantity": 100, "unit_price": "30000.00"}],
            ),
            user_id,
        )
        po = approve_purchase_order(db, po.id, user_id)
        po_id = po.id
        po_item_id = po.items[0].id

    # Concurrent Stock In: two sessions each attempt 60 units (total 120 > 100)
    def do_concurrent_receive(idx):
        with SessionFactory() as tdb:
            # Open MVCC snapshot prior to PO item lock (mirrors get_current_user)
            tdb.execute(select(User).where(User.id == user_id)).scalar_one()
            try:
                create_stock_receipt(
                    tdb,
                    StockReceiptCreate(
                        purchase_order_id=po_id,
                        items=[{"purchase_order_item_id": po_item_id, "received_quantity": 60}],
                    ),
                    user_id,
                    idempotency_key=f"po_conc_{suffix}_{idx:04d}",
                )
                return "ok"
            except ReceiptValidationError:
                return "over_receipt_rejected"

    with ThreadPoolExecutor(max_workers=2) as pool:
        rec_results = list(pool.map(do_concurrent_receive, [1, 2]))

    assert rec_results.count("ok") == 1
    assert rec_results.count("over_receipt_rejected") == 1

    with SessionFactory() as db:
        inv_row = db.query(Inventory).filter(
            Inventory.product_id == prod_id, Inventory.warehouse_id == wh_id
        ).one()
        assert inv_row.physical_quantity == 60

        # Complete remaining 40 units and ensure cancellation after receipt fails
        create_stock_receipt(
            db,
            StockReceiptCreate(
                purchase_order_id=po_id,
                items=[{"purchase_order_item_id": po_item_id, "received_quantity": 40}],
            ),
            user_id,
            idempotency_key=f"po_conc_{suffix}_0003",
        )
        with pytest.raises(PurchaseStatusError):
            cancel_purchase_order(db, po_id)

    # 2. Deactivation snapshot race check (REV-004): T0 snapshot before concurrent PO insert
    _, u2, s2, _, w2, p2 = _seed_master_data(SessionFactory)
    with SessionFactory() as t0_db:
        # Start REPEATABLE READ snapshot before concurrent PO creation commits
        t0_db.execute(select(User).where(User.id == u2)).scalar_one()
        with SessionFactory() as writer_db:
            create_purchase_order(
                writer_db,
                PurchaseOrderCreate(
                    supplier_id=s2,
                    warehouse_id=w2,
                    order_date=date.today(),
                    items=[{"product_id": p2, "ordered_quantity": 5, "unit_price": "100.00"}],
                ),
                u2,
            )
        with pytest.raises(WarehouseDeactivationError):
            deactivate_warehouse(t0_db, w2)
        with pytest.raises(ProductDeactivationError):
            deactivate_product(t0_db, p2)

    # 3. Password change token_version invalidation in real MySQL (REV-002)
    from fastapi import HTTPException
    from fastapi.security import HTTPAuthorizationCredentials

    with SessionFactory() as db:
        user = db.query(User).filter(User.id == user_id).one()
        old_token = create_access_token(user_id=user.id, token_version=user.token_version)
        creds_old = HTTPAuthorizationCredentials(scheme="Bearer", credentials=old_token)
        assert get_current_user(credentials=creds_old, db=db).id == user.id

        change_password(
            db,
            user_id,
            ChangePasswordRequest(
                current_password="QaSyntheticPass123!",
                new_password="QaRotatedPass456!",
            ),
        )

    with SessionFactory() as db:
        user = db.query(User).filter(User.id == user_id).one()
        assert user.token_version == 2
        with pytest.raises(HTTPException) as exc:
            get_current_user(credentials=creds_old, db=db)
        assert exc.value.status_code == 401

        new_token = create_access_token(user_id=user.id, token_version=user.token_version)
        creds_new = HTTPAuthorizationCredentials(scheme="Bearer", credentials=new_token)
        assert get_current_user(credentials=creds_new, db=db).id == user.id

    # Concurrent token_version updates must never lose increments under FOR UPDATE
    from users.schemas import UserRoleUpdate
    from users.service import update_user_role

    with SessionFactory() as db:
        role_mgr = db.query(Role).filter(Role.name == "MANAGER").first()
        if role_mgr is None:
            db.add(Role(name="MANAGER", description="Test Manager"))
            db.flush()
        ver_user = User(
            name=f"Ver User {suffix}",
            email=f"ver_{suffix}@example.com",
            hashed_password=hash_password("QaSyntheticPass123!"),
            role_id=db.query(Role).filter(Role.name == "MANAGER").first().id,
            is_active=True,
        )
        db.add(ver_user)
        db.commit()
        ver_user_id = ver_user.id

    def do_pw_rotate():
        with SessionFactory() as tdb:
            change_password(
                tdb,
                ver_user_id,
                ChangePasswordRequest(
                    current_password="QaSyntheticPass123!",
                    new_password="QaSyntheticPass456!",
                ),
            )
            return "pw_ok"

    def do_role_switch():
        with SessionFactory() as tdb:
            update_user_role(
                tdb,
                ver_user_id,
                UserRoleUpdate(role="ADMIN"),
                current_user_id=user_id,
            )
            return "role_ok"

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_pw = pool.submit(do_pw_rotate)
        f_role = pool.submit(do_role_switch)
        assert f_pw.result() == "pw_ok"
        assert f_role.result() == "role_ok"

    with SessionFactory() as db:
        final_user = db.query(User).filter(User.id == ver_user_id).one()
        assert final_user.token_version == 3
