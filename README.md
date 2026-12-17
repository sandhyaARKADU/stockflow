# StockFlow V2

StockFlow V2 is a full-stack inventory and order management application. The implemented core supports authenticated master-data management, purchasing and receiving, sales and dispatch, invoicing, payments, dashboards, and reports.

## Problem Statement

Growing wholesalers, retailers, and distributors using manual spreadsheets or disconnected tools experience stock discrepancies, accidental overselling of already-committed inventory, unvalidated supplier/customer records, duplicate transaction submissions under retries, and delayed visibility into receivables and low-stock thresholds. StockFlow V2 centralizes master data, purchase-to-pay, order-to-cash, and real-time warehouse stock accounting (`physical`, `reserved`, and `available` quantities) in a single transactional backend with role-based access control.

## Project Objectives

- Enforce strict inventory invariants (`physical >= 0`, `reserved >= 0`, `reserved <= physical`, `available = physical - reserved`) with InnoDB row-level locking and idempotent stock/payment writes.
- Separate business duties through server-enforced RBAC across `ADMIN`, `MANAGER`, `SALES_STAFF`, and `WAREHOUSE_STAFF`.
- Provide exact `DECIMAL(18, 2)` financial invoicing, balance tracking, and partial/full payment enforcement preventing overpayment.
- Deliver operational dashboards and filterable, CSV-exportable management reports protected against SQL injection, XSS, and CSV formula injection.

## Implemented modules

The current implementation contains these 13 functional modules:

1. Authentication
2. User management and roles
3. Categories
4. Suppliers
5. Customers
6. Warehouses
7. Products
8. Inventory
9. Purchase orders and Stock In
10. Sales orders and Stock Out
11. Billing and payments
12. Dashboard
13. Reports

Stock transfers, returns, notifications, and audit logs are deferred features. They are not part of the current API or database schema. Search and filtering are provided by implemented module endpoints where available; there is no separate Search API module.

## Technology stack

| Layer | Implemented technology |
|---|---|
| Frontend | HTML, CSS, and vanilla JavaScript |
| Backend | Python and FastAPI |
| Validation | Pydantic |
| Persistence | SQLAlchemy and MySQL through PyMySQL |
| Migrations | Alembic |
| Authentication | Bearer JWTs and Argon2 password hashing |
| Configuration | `python-dotenv` |
| Local API server | Uvicorn |
| Automated tests | Pytest and HTTPX |

Python dependency versions are pinned in [`backend/requirements.txt`](backend/requirements.txt). Git hosting and container deployment are not part of the current runtime setup.

## Project structure

```text
stockflow/
├── backend/
│   ├── authentication/
│   ├── billing/
│   ├── categories/
│   ├── core/
│   ├── customers/
│   ├── dashboard/
│   ├── inventory/
│   ├── migrations/versions/
│   ├── models/
│   ├── payments/
│   ├── products/
│   ├── purchase_orders/
│   ├── reports/
│   ├── sales_orders/
│   ├── scripts/
│   ├── stock_in/
│   ├── stock_out/
│   ├── suppliers/
│   ├── tests/
│   ├── users/
│   ├── warehouses/
│   ├── alembic.ini
│   ├── main.py
│   ├── .env.example
│   └── requirements.txt
├── docs/
│   ├── API_DESIGN.md
│   ├── DATABASE_DESIGN.md
│   ├── HLD.md
│   ├── LLD.md
│   ├── SRS.md
│   └── SYSTEM_DESIGN.md
├── frontend/
│   ├── authentication/
│   ├── billing/
│   ├── categories/
│   ├── customers/
│   ├── dashboard/
│   ├── inventory/
│   ├── products/
│   ├── purchase_orders/
│   ├── reports/
│   ├── sales_orders/
│   ├── stock_in/
│   ├── stock_out/
│   ├── suppliers/
│   ├── users/
│   ├── warehouses/
│   └── config.js
└── README.md
```

Backend modules generally separate routers, schemas, and services. SQLAlchemy models are centralized under `backend/models/`; Alembic revisions are under `backend/migrations/versions/`. The frontend keeps each module's HTML, CSS, and JavaScript together and centralizes API base URL resolution in [`frontend/config.js`](frontend/config.js) (mapping port `5500` to `http://127.0.0.1:8001` and port `5501` to `http://127.0.0.1:8002`, with optional `window.STOCKFLOW_CONFIG` override).

## Local setup

Create a virtual environment and install the pinned backend dependencies when setting up a fresh development environment:

```bash
cd ~/Desktop/realworld_projects/stockflow/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create the local environment file from the example, then fill its placeholders using a protected local configuration process:

```bash
cp .env.example .env
```

## Database

The current schema has 21 tables: 20 application tables and Alembic's `alembic_version` table.

Application tables:

- `roles`, `users`
- `categories`, `customers`, `suppliers`, `warehouses`, `products`, `inventory`
- `purchase_orders`, `purchase_order_items`, `stock_receipts`, `stock_receipt_items`
- `sales_orders`, `sales_order_items`, `stock_dispatches`, `stock_dispatch_items`, `stock_movements`
- `invoices`, `invoice_items`, `payments`

The latest Alembic migration revision in the repository is `c4e8f1a29b10` (`add_user_token_version`, adding `users.token_version` on top of `99c16b281814` `add_order_date_indexes` and `6c537e37f5a5`). Note: if `stockflow_v2_db` is currently at `99c16b281814`, review and apply `alembic upgrade head` only with explicit approval. Automated and browser QA must use the separate `stockflow_v2_test_db` schema and restricted test accounts. Never point a test run or migration at a business database without explicit approval.

## Environment configuration

Use [`backend/.env.example`](backend/.env.example) as the canonical variable list. Create `backend/.env` locally and provide appropriate values for:

- Application: `APP_NAME`, `APP_VERSION`, `APP_ENV`, `DEBUG`
- Application database: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
- JWT: `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`
- CORS: `FRONTEND_ORIGIN`
- Optional Business Date Timezone: `BUSINESS_TIMEZONE` (defaults to `Asia/Kolkata` for calendar `payment_date` validation; all `created_at`/`updated_at` timestamps remain UTC)
- Migrations: `MIGRATION_DB_USER`, `MIGRATION_DB_PASSWORD`

The migration account must be different from the application account. Use schema-scoped grants for both accounts. Keep `.env` private, never commit passwords or signing keys, and do not copy placeholder values into a running configuration. `DB_NAME` selects the database for both application and Alembic connections.

## Migrations

Run commands from `backend/` with its virtual environment active. Before any upgrade, verify the effective `DB_NAME` and migration account target.

```bash
cd ~/Desktop/realworld_projects/stockflow/backend
source .venv/bin/activate
alembic current
alembic history
alembic upgrade head
```

Apply migrations only to the intended database. For QA, set the isolated configuration to `stockflow_v2_test_db` and verify that target before running `alembic upgrade head`.

## Administrator bootstrap

The administrator bootstrap initializes the four application roles and creates the initial administrator interactively:

```bash
cd ~/Desktop/realworld_projects/stockflow/backend
source .venv/bin/activate
python -m scripts.bootstrap_admin
```

The original script has a database safety guard: it proceeds only when `DB_NAME` is exactly `stockflow_v2_db` ([`backend/scripts/bootstrap_admin.py`](backend/scripts/bootstrap_admin.py)). It intentionally refuses to bootstrap `stockflow_v2_test_db` or any other database. Do not weaken or bypass this guard; use an explicitly isolated bootstrap procedure when a test administrator is needed.

## Role permissions

The backend enforces authorization on each API route. Frontend visibility is a convenience and does not replace these checks.

| Role | Implemented access |
|---|---|
| `ADMIN` | User and role management; all implemented master-data, inventory, purchase, sales, stock, invoice, payment, dashboard, and report capabilities. |
| `MANAGER` | Business master-data and operations, including purchase/sales, Stock In/Out, invoice generation, payment recording, dashboards, and reports. User and role administration remains administrator-only. |
| `SALES_STAFF` | Read categories, products, inventory, and warehouses; manage permitted customer and sales-order work; read invoices and payments; access sales, payment, outstanding, inventory, and stock-movement reports. Purchase prices are restricted to administrators and managers. Invoice generation and payment recording are administrator/manager operations. |
| `WAREHOUSE_STAFF` | Read categories, products, inventory, and warehouses; read purchase orders; perform Stock In/Out; access inventory and stock-movement reporting. Invoice and payment operations are not permitted. |

Dashboard routes are role-specific: general operational views allow all roles, sales views allow administrators, managers, and sales staff, and purchase views are limited to administrators and managers. Report access is also report-specific: sales, payments, and outstanding reports allow sales staff; purchases are limited to administrators and managers; inventory and stock-movement reports allow all four roles. Public registration creates an inactive `SALES_STAFF` account that requires administrator activation.

## Run locally

Start the backend in one terminal:

```bash
cd ~/Desktop/realworld_projects/stockflow/backend
source .venv/bin/activate
uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

Start the static frontend in a second terminal:

```bash
cd ~/Desktop/realworld_projects/stockflow/frontend
python3 -m http.server 5500 --bind 127.0.0.1
```

Open `http://127.0.0.1:5500/authentication/login.html`. The backend API and interactive documentation are available at `http://127.0.0.1:8001`, `/docs`, `/redoc`, and `/openapi.json`. The Python static server and Uvicorn reload mode are for local development, not production deployment.

## Implemented API routes

The API is registered in `backend/main.py`. Its implemented route groups are:

| Route group | Implemented operations |
|---|---|
| `/auth` | `POST /register`, `POST /login`, `GET /me`, `PATCH /change-password` |
| `/users`, `/roles` | `GET /roles`; `GET`/`POST /users`; `GET`/`PUT /users/{user_id}`; user activate, deactivate, and role changes via `PATCH` |
| `/categories`, `/suppliers`, `/customers`, `/warehouses` | Collection `GET`/`POST`; item `GET`/`PUT`; activate/deactivate via `PATCH` |
| `/products` | Collection `GET`/`POST`; item `GET`/`PUT`; activate/deactivate via `PATCH` |
| `/inventory` | `GET /inventory`, `/availability`, `/low-stock`, `/summary`, `/products/{product_id}`, and `/warehouses/{warehouse_id}` |
| `/purchase-orders` | Collection `GET`/`POST`; item `GET`/`PUT`; approve and cancel via `PATCH` |
| `/stock-in` | Collection `GET`/`POST`; pending receipt items by purchase order; receipt detail `GET` |
| `/sales-orders` | Collection `GET`/`POST`; item `GET`/`PUT`; confirm and cancel via `PATCH` |
| `/stock-out` | Collection `GET`/`POST`; eligible orders; pending dispatch items by sales order; dispatch detail `GET` |
| `/invoices` | `GET`/`POST`; `GET /eligible-orders`, `GET /{invoice_id}`, and `GET /{invoice_id}/balance` |
| `/payments` | Collection `GET`/`POST`; `GET /{payment_id}` |
| `/dashboard` | `GET /summary`, `/low-stock`, `/recent-transactions`, `/sales-trend`, and `/purchase-trend` |
| `/reports` | `GET /{report_type}` with date/filter parameters and CSV output where requested |
| `/`, `/health`, `/health/ready` | API root, liveness, and database readiness |

Subpaths in the table are relative to their route group.

For example, invoice details use `GET /invoices/{invoice_id}` and payment balances are returned in the invoice response. The response includes invoice and order IDs/numbers, customer ID/name, `created_at`, invoice items, total, paid amount, outstanding balance, and payment status. `created_at` supplies the displayed invoice date; there is no separate `invoice_date` field.

The complete operation list and request/response schemas are exposed by the running app's `/openapi.json`. Search and filtering are integrated into applicable module list/report requests; there is no separate Search module. Stock transfers, returns, notifications, and audit logs are deferred features and are not part of the current implementation.

## Test instructions

Run the backend unit/schema/regression tests from `backend/`:

```bash
cd ~/Desktop/realworld_projects/stockflow/backend
source .venv/bin/activate
python -m pytest -q tests -m "not integration"
```

To also run the isolated MySQL integration and Alembic migration tests (`tests/test_mysql_integration.py`), set `STOCKFLOW_TEST_DB_URL` (and optionally `STOCKFLOW_TEST_MIGRATION_URL`) pointing strictly to `stockflow_v2_test_db` and run:

```bash
python -m pytest -q tests
```

Database-backed tests require the isolated test schema. Verify `DB_NAME=stockflow_v2_test_db` and the restricted test account before running tests that connect to MySQL. Do not run database-writing tests against `stockflow_v2_db` or any existing business database.

Useful local checks:

```bash
curl -i http://127.0.0.1:8001/health
curl -i http://127.0.0.1:8001/health/ready
```

## Isolated QA environment

The provisioned local QA setup uses:

- MySQL schema: `stockflow_v2_test_db`
- Backend: `http://127.0.0.1:8002`
- Frontend: `http://127.0.0.1:5501`

Keep QA configuration and credentials in a protected local location outside the project. Start the backend only after the isolated environment loader has selected `stockflow_v2_test_db`:

```bash
cd ~/Desktop/realworld_projects/stockflow/backend
source .venv/bin/activate
uvicorn main:app --host 127.0.0.1 --port 8002
```

Serve the isolated frontend copy on port 5501; its API base must point to port 8002 while the normal frontend continues to use port 8001. Confirm `/health/ready`, the effective database name, and schema-scoped account permissions before database writes. Preserve the test database for repeatable QA; never point the test frontend or backend at `stockflow_v2_db`.

## Known limitations and deferred features

- Stock Transfers, Returns, Notifications, and Audit Logs are deferred; their routes and tables are not implemented.
- Payments are recorded in the application; no online payment gateway integration is implemented.
- Publicly registered accounts remain inactive until administrator approval, and password changes / role changes / deactivation immediately revoke prior JWTs via per-user `token_version`.
- Browser acceptance testing requires active synthetic accounts for the roles under test and must use the isolated QA environment.
- Frontend access tokens are held in `sessionStorage`; production authentication storage and deployment security require a separate review.
- Exclude local `.env`, `.venv/`, caches, logs, `tmp/`, `*credentials*.env`, and raw dump files (`*_dump*.sql`, `*_backup*.sql`, `stockflow_v2_*.sql`, `*.sql.gz`, `*.dump`) via [`.gitignore`](.gitignore) before running `git init`.
