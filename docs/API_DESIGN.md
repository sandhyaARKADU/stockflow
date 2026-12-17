# API Design Document

## StockFlow V2 – Inventory & Order Management System

**Version:** 1.1  
**Status:** Synchronized with Implemented V2 Core (13 Active Modules; Deferred Sections Noted)  
**Architecture:** REST API  
**Backend:** FastAPI  
**Database:** MySQL  
**Authentication:** JWT Bearer Token  
**Reference Documents:** SRS.md, HLD.md, LLD.md, SYSTEM_DESIGN.md, DATABASE_DESIGN.md

---

## 1. API Design Objectives

- Provide consistent REST API endpoints.
- Maintain clear module boundaries.
- Connect frontend modules to backend services.
- Validate incoming request data.
- Enforce authentication and authorization.
- Maintain database integrity.
- Prevent duplicate business transactions.
- Return meaningful HTTP status codes.
- Support searching, filtering, and pagination.
- Provide automatic Swagger documentation.
- Support incremental module implementation.

## 2. API Configuration

| Configuration | Value |
|---|---|
| Development backend | http://127.0.0.1:8001 (QA: http://127.0.0.1:8002) |
| Development frontend | http://127.0.0.1:5500 via `frontend/config.js` (QA: http://127.0.0.1:5501) |
| Swagger UI | /docs |
| ReDoc | /redoc |
| OpenAPI specification | /openapi.json |
| Request content type | application/json |
| Response content type | application/json |
| Authentication | Bearer JWT |
| Currency | INR |
| Date format | YYYY-MM-DD |
| Timestamp format | ISO 8601 UTC |

## 3. API Naming Conventions

- Use lowercase resource names.
- Use plural nouns for resource collections.
- Use hyphens for multiword URL paths.
- Use snake_case for JSON field names.
- Use path parameters for individual resource identifiers.
- Use query parameters for filtering and pagination.
- Use GET for data retrieval.
- Use POST for resource creation.
- Use PUT for complete editable resource updates.
- Use PATCH for partial updates and controlled status transitions.
- Use DELETE only for eligible deletion operations.

Examples:

- GET /products
- POST /products
- GET /products/1
- PUT /products/1
- PATCH /products/1/deactivate
- GET /products?search=laptop

## 4. Common Request Headers

Public JSON requests:

```http
Content-Type: application/json
```

Protected JSON requests:

```http
Content-Type: application/json
Authorization: Bearer ACCESS_TOKEN
```

Critical transaction requests may also require:

```http
Idempotency-Key: UNIQUE_REQUEST_IDENTIFIER
```

GET requests without a body do not require a Content-Type header.

## 5. Common Response Standards

Successful resource responses return the appropriate response schema.

Example:

```json
{
  "id": 1,
  "name": "Electronics",
  "is_active": true
}
```

Collection responses use pagination where applicable.

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 20
}
```

Business error responses:

```json
{
  "detail": "Product not found"
}
```

FastAPI request validation errors may return structured validation details.

DELETE operations returning HTTP 204 must not include a response body.

## 6. Authentication Module

Router prefix: /auth

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| POST | /auth/register | Register user | Public |
| POST | /auth/login | Authenticate user | Public |
| GET | /auth/me | Retrieve current user | Authenticated |
| PATCH | /auth/change-password | Change password | Authenticated |

### Registration Request

```json
{
  "name": "Sample User",
  "email": "user@example.com",
  "password": "ExamplePassword123!"
}
```

### Registration Response – 201

```json
{
  "id": 1,
  "name": "Sample User",
  "email": "user@example.com",
  "role": "SALES_STAFF",
  "is_active": false
}
```

Rules:

- Email must be unique.
- Password must satisfy validation requirements.
- Password must be hashed using Argon2.
- Public registration must not accept privileged roles.
- Registered users require administrator approval.
- The first administrator is provisioned separately.

### Login Request

```json
{
  "email": "user@example.com",
  "password": "ExamplePassword123!"
}
```

### Login Response – 200

```json
{
  "access_token": "SIGNED_JWT_TOKEN",
  "token_type": "bearer",
  "expires_in": 1800
}
```

Invalid credentials return 401.

Inactive accounts must not receive access tokens.

### Current User Response

```json
{
  "id": 1,
  "name": "Sample User",
  "email": "user@example.com",
  "role": "SALES_STAFF",
  "is_active": true
}
```

The backend must validate the token and current account permissions for every protected request.

## 7. User Management Module

Router prefix: /users

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /users | List users |
| GET | /users/{id} | Retrieve user |
| POST | /users | Create staff account |
| PUT | /users/{id} | Update user details |
| PATCH | /users/{id}/role | Change user role |
| PATCH | /users/{id}/activate | Activate account |
| PATCH | /users/{id}/deactivate | Deactivate account |
| GET | /roles | List supported roles |

Access: Administrator only.

Role update request:

```json
{
  "role": "MANAGER"
}
```

The application must prevent removal or deactivation of the last active administrator.

Historical user references must be preserved.

## 8. Category Management Module

Router prefix: /categories

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /categories | Create category |
| GET | /categories | List categories |
| GET | /categories/{id} | Retrieve category |
| PUT | /categories/{id} | Update category |
| PATCH | /categories/{id}/deactivate | Deactivate category |
| PATCH | /categories/{id}/activate | Activate category |

Create request:

```json
{
  "name": "Electronics",
  "description": "Electronic products"
}
```

Response – 201:

```json
{
  "id": 1,
  "name": "Electronics",
  "description": "Electronic products",
  "is_active": true
}
```

Duplicate category names return 409.

Referenced categories must not be physically deleted.

## 9. Supplier Management Module

Router prefix: /suppliers

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /suppliers | Create supplier |
| GET | /suppliers | List suppliers |
| GET | /suppliers/{id} | Retrieve supplier |
| PUT | /suppliers/{id} | Update supplier |
| PATCH | /suppliers/{id}/deactivate | Deactivate supplier |
| PATCH | /suppliers/{id}/activate | Activate supplier |

Create request:

```json
{
  "company_name": "Sample Electronics Supplier",
  "contact_person": "Sample Contact",
  "email": "supplier@example.com",
  "phone": "+919000000000",
  "gstin": null,
  "address": "Sample business address",
  "city": "Hyderabad",
  "state": "Telangana",
  "postal_code": "500001"
}
```

Inactive suppliers cannot be selected for new purchase orders.

Historical supplier information must remain accessible.

## 10. Customer Management Module

Router prefix: /customers

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /customers | Create customer |
| GET | /customers | List customers |
| GET | /customers/{id} | Retrieve customer |
| PUT | /customers/{id} | Update customer |
| PATCH | /customers/{id}/deactivate | Deactivate customer |
| PATCH | /customers/{id}/activate | Activate customer |

Create request:

```json
{
  "customer_name": "Sample Customer",
  "customer_type": "INDIVIDUAL",
  "contact_person": null,
  "email": "customer@example.com",
  "phone": "+919000000001",
  "gstin": null,
  "billing_address": "Sample billing address",
  "city": "Hyderabad",
  "state": "Telangana",
  "postal_code": "500001"
}
```

Inactive customers cannot be selected for new sales orders.

## 11. Warehouse Management Module

Router prefix: /warehouses

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /warehouses | Create warehouse |
| GET | /warehouses | List warehouses |
| GET | /warehouses/{id} | Retrieve warehouse |
| PUT | /warehouses/{id} | Update warehouse |
| PATCH | /warehouses/{id}/deactivate | Deactivate warehouse |
| PATCH | /warehouses/{id}/activate | Activate warehouse |

Create request:

```json
{
  "warehouse_code": "WH-001",
  "warehouse_name": "Main Warehouse",
  "manager_name": "Sample Manager",
  "email": "warehouse@example.com",
  "phone": "+919000000002",
  "address": "Sample warehouse address",
  "city": "Hyderabad",
  "state": "Telangana",
  "postal_code": "500001"
}
```

Warehouse codes must be unique.

Deactivation must be rejected when unresolved stock or active business transactions remain.

## 12. Product Management Module

Router prefix: /products

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /products | Create product |
| GET | /products | List products |
| GET | /products/{id} | Retrieve product |
| PUT | /products/{id} | Update product |
| PATCH | /products/{id}/deactivate | Deactivate product |
| PATCH | /products/{id}/activate | Activate product |

Create request:

```json
{
  "sku": "LAP-001",
  "product_name": "Laptop",
  "barcode": null,
  "description": "Sample laptop",
  "category_id": 1,
  "supplier_id": 1,
  "purchase_price": "40000.00",
  "selling_price": "50000.00",
  "unit": "PCS",
  "reorder_level": 10
}
```

Response – 201:

```json
{
  "id": 1,
  "sku": "LAP-001",
  "product_name": "Laptop",
  "barcode": null,
  "description": "Sample laptop",
  "category_id": 1,
  "category_name": "Electronics",
  "supplier_id": 1,
  "supplier_name": "Default Supplier",
  "purchase_price": "40000.00",
  "selling_price": "50000.00",
  "unit": "PIECE",
  "reorder_level": 10,
  "is_active": true,
  "created_at": "2026-12-09T10:00:00Z",
  "updated_at": "2026-12-09T10:00:00Z"
}
```

Rules:

- SKU must be unique.
- Category must exist and be active.
- Preferred supplier is optional.
- Monetary values must be non-negative.
- Product creation must not increase inventory.
- Product deactivation must not disrupt unresolved stock or active transactions.

## 13. Inventory Management Module

Router prefix: /inventory

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /inventory | List inventory |
| GET | /inventory/products/{product_id} | Product-wise stock |
| GET | /inventory/warehouses/{warehouse_id} | Warehouse-wise stock |
| GET | /inventory/availability | Check product availability |
| GET | /inventory/low-stock | Retrieve low-stock products |
| GET | /inventory/summary | Retrieve aggregated stock counts |

Availability request:

```http
GET /inventory/availability?product_id=1&warehouse_id=1
```

Response:

```json
{
  "product_id": 1,
  "warehouse_id": 1,
  "physical_quantity": 100,
  "reserved_quantity": 20,
  "available_quantity": 80
}
```

Rules:

- Available quantity is derived from physical minus reserved quantity.
- Missing inventory combinations may be represented as zero stock after validating product and warehouse identifiers.
- Inventory must not be directly modified through unrestricted CRUD endpoints.
- Stock mutations must occur through authorized business workflows.

## 14. Purchase Order Module

Router prefix: /purchase-orders

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /purchase-orders | Create draft purchase order |
| GET | /purchase-orders | List purchase orders |
| GET | /purchase-orders/{id} | Retrieve order details |
| PUT | /purchase-orders/{id} | Update draft order |
| PATCH | /purchase-orders/{id}/approve | Approve order |
| PATCH | /purchase-orders/{id}/cancel | Cancel eligible order |

Create request:

```json
{
  "supplier_id": 1,
  "warehouse_id": 1,
  "order_date": "2026-12-09",
  "expected_delivery_date": "2026-12-16",
  "notes": "Sample purchase order",
  "items": [
    {
      "product_id": 1,
      "ordered_quantity": 100,
      "unit_price": "40000.00"
    }
  ]
}
```

Response – 201:

```json
{
  "id": 1,
  "order_number": "PO-000001",
  "supplier_id": 1,
  "warehouse_id": 1,
  "status": "DRAFT",
  "total_amount": "4000000.00",
  "items": [
    {
      "id": 1,
      "product_id": 1,
      "ordered_quantity": 100,
      "received_quantity": 0,
      "unit_price": "40000.00",
      "line_total": "4000000.00"
    }
  ]
}
```

The backend must calculate totals.

Purchase order creation and approval must not increase physical inventory.

## 15. Stock In Module

Router prefix: /stock-in

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /stock-in | Receive purchased stock |
| GET | /stock-in | List stock receipts |
| GET | /stock-in/{id} | Retrieve receipt |
| GET | /stock-in/purchase-orders/{id}/pending-items | Retrieve remaining receivable items |

Create request:

```json
{
  "purchase_order_id": 1,
  "delivery_reference": "CHALLAN-001",
  "notes": "Received purchased products",
  "items": [
    {
      "purchase_order_item_id": 1,
      "received_quantity": 100
    }
  ]
}
```

Response – 201:

```json
{
  "id": 1,
  "receipt_number": "REC-000001",
  "purchase_order_id": 1,
  "order_number": "PO-000001",
  "warehouse_id": 1,
  "warehouse_name": "Main Warehouse",
  "received_by": 1,
  "received_at": "2026-12-09T10:00:00Z",
  "delivery_reference": "CHALLAN-001",
  "notes": "Received purchased products",
  "items": [
    {
      "id": 1,
      "purchase_order_item_id": 1,
      "product_id": 1,
      "product_name": "Laptop",
      "received_quantity": 100
    }
  ]
}
```

Rules:

- Require an approved or partially received order.
- Reject quantities exceeding remaining receivable quantities.
- Increase physical inventory.
- Create stock movement records.
- Update purchase order status.
- Commit all changes atomically.
- Require duplicate request protection.

## 16. Sales Order Module

Router prefix: /sales-orders

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /sales-orders | Create draft sales order |
| GET | /sales-orders | List sales orders |
| GET | /sales-orders/{id} | Retrieve order details |
| PUT | /sales-orders/{id} | Update draft order |
| PATCH | /sales-orders/{id}/confirm | Confirm and reserve stock |
| PATCH | /sales-orders/{id}/cancel | Cancel eligible order |

Create request:

```json
{
  "customer_id": 1,
  "warehouse_id": 1,
  "order_date": "2026-12-09",
  "notes": "Sample customer order",
  "items": [
    {
      "product_id": 1,
      "ordered_quantity": 5
    }
  ]
}
```

Response – 201:

```json
{
  "id": 1,
  "order_number": "SO-000001",
  "customer_id": 1,
  "warehouse_id": 1,
  "status": "DRAFT",
  "total_amount": "250000.00",
  "items": [
    {
      "id": 1,
      "product_id": 1,
      "ordered_quantity": 5,
      "dispatched_quantity": 0,
      "unit_price": "50000.00",
      "line_total": "250000.00"
    }
  ]
}
```

Rules:

- Retrieve authoritative selling prices from the database.
- Calculate monetary totals on the backend.
- Reject duplicate product lines.
- Draft creation must not reserve inventory.
- Confirmation must validate and reserve all required stock.
- Insufficient inventory must reject the entire confirmation.
- Confirmed orders without dispatches may be cancelled by releasing reservations.
- Completed orders must not be deleted.

Confirmation endpoint:

```http
PATCH /sales-orders/1/confirm
```

Successful confirmation returns the updated order with CONFIRMED status.

## 17. Stock Out Module

Router prefix: /stock-out

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /stock-out | Dispatch confirmed order stock |
| GET | /stock-out | List dispatches |
| GET | /stock-out/{id} | Retrieve dispatch |
| GET | /stock-out/sales-orders/{id}/pending-items | Retrieve remaining dispatchable items |

Create request:

```json
{
  "sales_order_id": 1,
  "notes": "Customer order dispatched",
  "items": [
    {
      "sales_order_item_id": 1,
      "dispatched_quantity": 5
    }
  ]
}
```

Rules:

- Order must be confirmed or partially dispatched.
- Validate remaining ordered quantities.
- Validate corresponding reservations.
- Reduce physical and reserved stock.
- Update sales order items.
- Create stock movement records.
- Update sales order status.
- Commit changes atomically.
- Prevent duplicate dispatches.

> **Deferred Modules Notice:** Sections `18` (`/stock-transfers`), `19` (`/returns`), `21` (standalone `/search`), `22` (standalone `/history`), `25` (`/notifications`), and `26` (`/audit-logs`) describe deferred roadmap APIs that are **not implemented** in the current V2 backend. Module-level filtering and `/reports/stock-movements` cover active search and movement auditing.

## 18. Stock Transfer Module *(Deferred / Not Implemented)*

Router prefix: /stock-transfers

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /stock-transfers | Execute warehouse transfer |
| GET | /stock-transfers | List transfers |
| GET | /stock-transfers/{id} | Retrieve transfer |

Create request:

```json
{
  "source_warehouse_id": 1,
  "destination_warehouse_id": 2,
  "notes": "Warehouse stock transfer",
  "items": [
    {
      "product_id": 1,
      "quantity": 10
    }
  ]
}
```

Rules:

- Source and destination must differ.
- Both warehouses must be eligible.
- Source available stock must be sufficient.
- Reserved stock must not be transferred.
- Source and destination updates must commit together.
- Record both transfer-out and transfer-in movements.

## 19. Returns Management Module

Router prefix: /returns

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /returns/sales | Record sales return |
| POST | /returns/purchase | Record purchase return |
| GET | /returns | List returns |
| GET | /returns/{id} | Retrieve return details |

Sales return request:

```json
{
  "dispatch_id": 1,
  "reason": "Customer returned product",
  "items": [
    {
      "dispatch_item_id": 1,
      "quantity": 1,
      "condition": "SELLABLE"
    }
  ]
}
```

Purchase return request:

```json
{
  "receipt_id": 1,
  "reason": "Return to supplier",
  "items": [
    {
      "receipt_item_id": 1,
      "quantity": 2,
      "condition": "SELLABLE"
    }
  ]
}
```

Rules:

- Validate original transaction references.
- Validate remaining returnable quantities.
- Prevent duplicate returns.
- Increase sellable stock for eligible sales returns.
- Track damaged sales returns separately.
- Validate available stock before purchase returns.
- Record inventory movements.

Refunds, credit notes, and financial return adjustments require additional API and database design before production use.

## 20. Billing and Payments Module

### Invoice Endpoints

Router prefix: /invoices

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /invoices | Generate invoice |
| GET | /invoices | List invoices |
| GET | /invoices/eligible-orders | List dispatched orders pending invoice |
| GET | /invoices/{id} | Retrieve invoice |
| GET | /invoices/{id}/balance | Retrieve payment balance |

Invoice request:

```json
{
  "sales_order_id": 1
}
```

Invoice response:

```json
{
  "id": 1,
  "invoice_number": "INV-000001",
  "sales_order_id": 1,
  "total_amount": "250000.00",
  "paid_amount": "0.00",
  "outstanding_balance": "250000.00",
  "payment_status": "UNPAID"
}
```

Rules:

- Generate invoices only for fully dispatched orders.
- Prevent duplicate invoices for the same order.
- Preserve historical invoice details.

### Payment Endpoints

Router prefix: /payments

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /payments | Record payment |
| GET | /payments | List payments |
| GET | /payments/{id} | Retrieve payment |
| GET | /payments?invoice_id=1 | Invoice-wise payments |

Payment request:

```json
{
  "invoice_id": 1,
  "amount": "100000.00",
  "payment_method": "BANK_TRANSFER",
  "transaction_reference": "SAMPLE-REF-001",
  "payment_date": "2026-12-09"
}
```

Invoice balance response:

```json
{
  "invoice_id": 1,
  "total_amount": "250000.00",
  "paid_amount": "100000.00",
  "outstanding_balance": "150000.00",
  "payment_status": "PARTIALLY_PAID"
}
```

Payment recording must use database locking to prevent concurrent overpayment.

Payments are manually recorded in the initial version.

## 21. Search and Filters Module

Router prefix: /search

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /search | Search authorized resources |

Example:

```http
GET /search?q=laptop&resource=products&page=1&page_size=20
```

Supported resource types may include products, suppliers, customers, purchase orders, sales orders, and invoices.

Search results must respect user permissions.

Individual resource collection endpoints must also support appropriate filters.

Examples:

```http
GET /products?search=laptop&category_id=1&is_active=true

GET /sales-orders?status=CONFIRMED

GET /purchase-orders?supplier_id=1

GET /inventory?warehouse_id=1
```

Search operations must never create business records.

## 22. Transaction History Module

Router prefix: /history

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /history/stock-movements | Retrieve stock movement history |
| GET | /history/stock-movements/{id} | Retrieve movement details |

Supported filters:

- product_id
- warehouse_id
- movement_type
- start_date
- end_date
- page
- page_size

Example:

```http
GET /history/stock-movements?product_id=1&warehouse_id=1
```

Response item:

```json
{
  "id": 1,
  "product_id": 1,
  "warehouse_id": 1,
  "movement_type": "STOCK_IN",
  "physical_quantity_change": 100,
  "reserved_quantity_change": 0,
  "physical_quantity_after": 100,
  "reserved_quantity_after": 0,
  "reference_type": "STOCK_RECEIPT",
  "reference_id": 1
}
```

Stock movement history is read-only through normal application APIs.

## 23. Dashboard Module

Router prefix: /dashboard

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /dashboard/summary | Business summary |
| GET | /dashboard/recent-transactions | Recent activity |
| GET | /dashboard/low-stock | Low-stock summary |
| GET | /dashboard/sales-trend | Sales trend |
| GET | /dashboard/purchase-trend | Purchase trend |

Summary response example:

```json
{
  "total_products": 10,
  "total_categories": 4,
  "total_suppliers": 3,
  "total_customers": 5,
  "total_warehouses": 2,
  "total_sales": "250000.00",
  "total_purchases": "180000.00",
  "total_invoiced": "250000.00",
  "total_payments": "100000.00",
  "outstanding_balance": "150000.00",
  "physical_stock": 100,
  "reserved_stock": 20,
  "available_stock": 80,
  "low_stock_count": 2,
  "pending_sales_orders": 1,
  "pending_purchase_orders": 1,
  "generated_at": "2026-12-15T00:00:00Z"
}
```

Dashboard statistics must be calculated from actual database records.

Dashboard data must be restricted according to role permissions.

## 24. Reports Module

Router prefix: /reports

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /reports/sales | Sales report |
| GET | /reports/purchases | Purchase report |
| GET | /reports/inventory | Inventory report |
| GET | /reports/stock-movements | Stock movement report |
| GET | /reports/payments | Payment report |
| GET | /reports/outstanding | Outstanding invoice report |

Example (implemented query filters):

```http
GET /reports/sales?start_date=2026-12-01&end_date=2026-12-31&warehouse_id=1&page=1&page_size=20&export_csv=false
```

Reports must use database aggregation.

Draft and cancelled orders must not be counted as completed sales.

Invoiced sales and collected payments must be reported separately.

## 25. Notifications Module

Router prefix: /notifications

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /notifications | Retrieve current user's notifications |
| GET | /notifications/unread-count | Retrieve unread count |
| PATCH | /notifications/{id}/read | Mark notification as read |
| PATCH | /notifications/read-all | Mark all current user's notifications as read |

Notifications are generated by authorized backend workflows.

Users must not access another user's private notifications.

## 26. Audit Logs Module

Router prefix: /audit-logs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /audit-logs | Retrieve audit logs |
| GET | /audit-logs/{id} | Retrieve audit record |

Supported filters:

- user_id
- module_name
- action
- start_date
- end_date

Audit logs must be created internally by the backend.

Normal application users must not create, update, or delete audit records through public endpoints.

Access: Administrator only in the initial version.

## 27. System Health Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Application information |
| GET | /health | Application liveness |
| GET | /health/ready | Database readiness |

Example liveness response:

```json
{
  "status": "healthy",
  "service": "StockFlow Backend"
}
```

Readiness must return 503 when required database connectivity is unavailable.

Health responses must not expose credentials or sensitive configuration.

## 28. Pagination Standards

Implemented collection endpoints support:

- `page`: Default `1` (bounded `1..1000000`).
- `page_size`: Default `20` (max `100`).
- `search` / resource-specific filters (where supported by the module; dynamic `sort_by`/`sort_order` parameters are not implemented — deterministic ordering is enforced server-side).

## 29. Role-Based Access Control (Implemented)

| Module | Admin | Manager | Sales Staff | Warehouse Staff |
|---|---|---|---|---|
| Authentication (`/auth`) | Own | Own | Own | Own |
| User Management (`/users`, `/roles`) | Manage | Denied | Denied | Denied |
| Categories (`/categories`) | Manage | Manage | Read (active) | Read (active) |
| Suppliers (`/suppliers`) | Manage | Manage | Denied | Denied |
| Customers (`/customers`) | Manage | Manage | Create/Read/Update | Denied |
| Warehouses (`/warehouses`) | Manage | Manage | Read | Read |
| Products (`/products`) | Manage | Manage | Read (no `purchase_price`) | Read (no `purchase_price`) |
| Inventory (`/inventory`) | Read | Read | Read | Read |
| Purchase Orders (`/purchase-orders`) | Manage | Manage | Denied | Read |
| Stock In (`/stock-in`) | Execute/Read | Execute/Read | Denied | Execute/Read |
| Sales Orders (`/sales-orders`) | Manage | Manage | Create/Edit/Confirm/Cancel/Read | Denied |
| Stock Out (`/stock-out`) | Execute/Read | Execute/Read | Denied | Execute/Read |
| Billing (`/invoices`) | Generate/Read | Generate/Read | Read | Denied |
| Payments (`/payments`) | Record/Read | Record/Read | Read | Denied |
| Dashboard (`/dashboard`) | Full | Full | Sales + General | Warehouse + General |
| Reports (`/reports`) | Full | Full | Sales/Payments/Outstanding/Inventory/Movements | Inventory/Movements |
| Stock Transfers, Returns, Notifications, Audit Logs, Standalone `/search`/`/history` | Deferred | Deferred | Deferred | Deferred |

Manage means only the permitted operations defined for the module.

Backend authorization must be enforced independently of frontend visibility.

Sensitive cost, financial, and customer information must be excluded from restricted responses.

Detailed return authorization and approval rules must be finalized before implementing returns.

## 30. Error Handling Standards

| Status Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 204 | Successful operation without body |
| 400 | Invalid business request |
| 401 | Authentication required or invalid |
| 403 | Permission denied |
| 404 | Resource not found |
| 409 | Duplicate or business state conflict |
| 422 | Request validation failure |
| 429 | Request rate limit exceeded |
| 500 | Unexpected internal error |
| 503 | Required service unavailable |

Examples:

```json
{
  "detail": "Email already registered"
}
```

```json
{
  "detail": "Insufficient available stock"
}
```

```json
{
  "detail": "Only draft orders can be updated"
}
```

Unexpected database errors must not expose SQL statements or credentials.

## 31. Idempotency and Transaction Standards

Critical create operations must support duplicate request protection.

Examples:

- Stock receiving.
- Stock dispatch.
- Stock transfers.
- Returns.
- Invoice creation.
- Payment recording.

The client generates an idempotency key for each intended operation.

A retry of the same operation must reuse the same key.

The backend validates the request fingerprint.

Identical completed requests return the previous result.

A reused key with different request data returns a conflict response.

Order confirmation and cancellation must also enforce valid status transitions and transaction locking.

## 32. Frontend API Integration Standards

Every module must have its own JavaScript file.

Example:

```text
frontend/
├── config.js
├── authentication/
│   ├── register.html
│   ├── login.html
│   ├── css/auth.css
│   └── js/
│       ├── register.js
│       └── login.js
├── categories/
│   ├── categories.html
│   ├── css/categories.css
│   └── js/categories.js
├── products/
│   ├── products.html
│   ├── css/products.css
│   └── js/products.js
└── sales_orders/
    ├── sales_orders.html
    ├── new_order.html
    ├── css/sales_orders.css
    └── js/
        ├── sales_orders.js
        └── new_order.js
```

Rules:

- Do not merge all business logic into one JavaScript file.
- Use descriptive module-specific functions.
- Use GET requests to load existing records.
- Use POST only after an intentional creation action.
- Use PUT or PATCH for updates.
- Handle loading, success, empty, and error states.
- Disable duplicate form submissions.
- Handle expired authentication.
- Render untrusted data safely.
- Do not use browser storage as a business database.
- Small shared configuration and authentication utilities are permitted (`frontend/config.js` centralizes `API_BASE_URL` across all modules).

## 33. Backend Module Standards

Each business module should contain:

```text
module_name/
├── __init__.py
├── schemas.py
├── service.py
└── router.py
```

ORM models are maintained separately under backend/models.

Responsibilities:

- router.py: HTTP endpoints and dependencies.
- schemas.py: Request and response validation.
- service.py: Business rules and database operations.
- models: Database table mappings.
- core/database.py: Engine and session management.
- core/config.py: Environment configuration.
- main.py: Application initialization and router registration.

Authentication additionally contains security.py and dependencies.py.

## 34. API Testing Strategy

Every module must be tested using:

- Swagger UI.
- curl commands.
- MySQL database verification.
- Frontend integration.
- Automated tests using an isolated database.

Positive test cases:

- Valid record creation.
- Successful data retrieval.
- Valid updates.
- Eligible deletion or deactivation.
- Valid authentication.
- Authorized business operations.

Negative test cases:

- Missing required fields.
- Invalid data types.
- Duplicate identifiers.
- Invalid foreign keys.
- Missing or expired tokens.
- Insufficient permissions.
- Insufficient inventory.
- Invalid order status transitions.
- Duplicate transaction requests.

Database persistence must be verified after application restart.

## 35. API Implementation Order

1. Authentication.
2. User Management.
3. Category Management.
4. Supplier Management.
5. Customer Management.
6. Warehouse Management.
7. Product Management.
8. Inventory Management.
9. Purchase Orders.
10. Stock In.
11. Sales Orders.
12. Stock Out.
13. Stock Transfers.
14. Returns.
15. Billing and Payments.
16. Search and Filters.
17. Transaction History.
18. Dashboard.
19. Reports.
20. Notifications.
21. Audit Logs.

Supporting security, audit, and idempotency functionality must be introduced before dependent operations require it.

Each module must be completed and verified before proceeding.

## 36. Conclusion

StockFlow V2 will use consistent, secure, module-specific REST APIs.

Frontend modules will communicate with FastAPI through clearly defined HTTP requests.

Backend services will validate business rules and persist records in MySQL using SQLAlchemy.

All API endpoints, schemas, permissions, and database operations will be implemented incrementally and verified through end-to-end testing.