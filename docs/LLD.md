# Low-Level Design (LLD)

## StockFlow V2 – Inventory & Order Management System

**Document Version:** 1.0  
**Document Status:** Initial Draft  
**Architecture:** Modular Monolith  
**Reference Documents:** SRS.md, HLD.md  
**Database:** stockflow_v2_db

---

## 1. Introduction

### 1.1 Purpose

This document defines the internal technical design of StockFlow V2, including module responsibilities, file structures, database models, schemas, functions, API endpoints, validations, business logic, transaction management, and frontend-to-backend integration.

### 1.2 Design Objectives

- Maintain separate module-specific files.
- Implement simple and readable code.
- Maintain explicit function responsibilities.
- Prevent unnecessary code duplication.
- Ensure secure authentication and authorization.
- Maintain accurate inventory transactions.
- Ensure reliable MySQL persistence.
- Support module-wise development and testing.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, Vanilla JavaScript |
| Backend | Python FastAPI |
| Database | MySQL |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Authentication | JWT |
| Password Hashing | Argon2 |
| Migrations | Alembic |
| Testing | Pytest, Swagger, curl |

## 3. Standard Module Structure

### 3.1 Frontend Module

```text
module_name/
├── module_name.html
├── css/
│   └── module_name.css
└── js/
    └── module_name.js
```

### 3.2 Backend Module

```text
module_name/
├── __init__.py
├── schemas.py
├── service.py
└── router.py
```

### 3.3 Database Models

```text
models/
├── __init__.py
├── user.py
├── category.py
├── supplier.py
├── customer.py
├── warehouse.py
├── product.py
├── inventory.py
└── other_module_models.py
```

Each database entity will have a clearly defined SQLAlchemy model.

The actual model files will be created incrementally.

## 4. Core Configuration Design

### 4.1 core/config.py

Responsibilities:

- Load environment variables.
- Maintain database configuration.
- Maintain JWT configuration.
- Maintain application settings.
- Validate required configuration.

Proposed configuration variables:

- APP_NAME
- APP_VERSION
- APP_ENV
- DEBUG
- DB_HOST
- DB_PORT
- DB_USER
- DB_PASSWORD
- DB_NAME
- JWT_SECRET_KEY
- JWT_ALGORITHM
- ACCESS_TOKEN_EXPIRE_MINUTES
- FRONTEND_ORIGIN
- BUSINESS_TIMEZONE *(optional, defaults to `Asia/Kolkata`)*
- MIGRATION_DB_USER
- MIGRATION_DB_PASSWORD

Database credentials and JWT secrets must not be hardcoded.

### 4.2 core/database.py

Responsibilities:

- Construct the database connection URL.
- Create the SQLAlchemy engine.
- Create the session factory.
- Define the declarative base.
- Provide database sessions to API endpoints.

Proposed components:

| Component | Responsibility |
|---|---|
| engine | Manage database connections |
| SessionLocal | Create database sessions |
| Base | Base class for ORM models |
| get_db() | Provide and close request-scoped sessions |

Business services must manage transaction boundaries explicitly.

Database sessions must be closed after use.

### 4.3 main.py

Responsibilities:

- Initialize FastAPI.
- Configure CORS middleware.
- Register module routers.
- Define health endpoints.
- Configure application lifecycle.

Implemented endpoints:

- GET /
- GET /health
- GET /health/ready

The database health endpoint verifies connectivity (`SELECT 1`) without exposing credentials or internal configuration.

## 5. Authentication Module – M01

*(Includes `login.html`, `register.html`, `change_password.html`, `session.html` using centralized `frontend/config.js`, plus `token_version` JWT invalidation on password change, role change, or user deactivation.)*

### 5.1 Frontend Files

```text
frontend/authentication/
├── register.html
├── login.html
├── change_password.html
├── session.html
├── css/
│   ├── auth.css
│   └── session.css
└── js/
    ├── register.js
    ├── login.js
    ├── change_password.js
    └── session.js
```

### 5.2 Backend Files

```text
backend/authentication/
├── __init__.py
├── schemas.py
├── security.py
├── dependencies.py
├── service.py
└── router.py
```

### 5.3 User Model

File: models/user.py

Proposed attributes:

| Attribute | Data Type | Constraint |
|---|---|---|
| id | Integer | Primary key |
| name | String | Required |
| email | String | Unique, required |
| hashed_password | String | Required |
| role_id | Integer | Foreign key |
| is_active | Boolean | Required |
| token_version | Integer | Default 1, NOT NULL |
| created_at | DateTime | Required |
| updated_at | DateTime | Required |

File: models/role.py

Attributes:

- id
- name
- description

### 5.4 Request and Response Schemas

RegisterRequest:

- name
- email
- password

LoginRequest:

- email
- password

UserResponse:

- id
- name
- email
- role
- is_active
- created_at

TokenResponse:

- access_token
- token_type

Password hashes must never be included in API responses.

### 5.5 Security Functions

File: authentication/security.py

| Function | Responsibility |
|---|---|
| hash_password(password) | Generate an Argon2 password hash |
| verify_password(password, hashed_password) | Verify login credentials |
| create_access_token(user_id) | Generate a signed JWT |
| decode_access_token(token) | Validate and decode JWT claims |

JWT validation must check the signature, expiration, expected algorithm, and required claims.

### 5.6 Service Functions

File: authentication/service.py

| Function | Responsibility |
|---|---|
| register_user(db, user_data) | Validate and create user |
| get_user_by_email(db, email) | Retrieve user by email |
| authenticate_user(db, email, password) | Verify login credentials |
| get_user_by_id(db, user_id) | Retrieve current user |

### 5.7 Authentication Dependencies

File: authentication/dependencies.py

Functions:

- get_current_user()
- require_roles()

get_current_user() must:

1. Extract the access token.
2. Validate the JWT.
3. Extract the user identifier.
4. Retrieve the user from MySQL.
5. Verify that the user is active.
6. Return the authenticated user.

require_roles() must enforce backend role permissions.

### 5.8 API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /auth/register | Register user |
| POST | /auth/login | Authenticate user |
| GET | /auth/me | Retrieve current user |

Initial logout will remove the access token from frontend session storage.

Server-side token revocation will require an additional session or revocation mechanism.

### 5.9 Registration Logic

1. Receive registration request.
2. Validate name, email, and password.
3. Normalize email.
4. Check whether the email already exists.
5. Hash the password.
6. Assign a non-privileged role and appropriate account status.
7. Create the user record.
8. Commit the transaction.
9. Return the user response.

Privileged roles must not be selectable during public registration.

The initial administrator must be provisioned through a controlled setup process.

### 5.10 Login Logic

1. Receive email and password.
2. Retrieve user by email.
3. Verify password.
4. Verify account status.
5. Generate access token.
6. Return token response.
7. Frontend stores the token.
8. Redirect to an authorized application page.

### 5.11 Validation Rules

- Email must be valid.
- Email must be unique.
- Password must satisfy minimum security requirements.
- Invalid credentials must be rejected.
- Inactive users must not access protected APIs.
- Unauthorized role access must return HTTP 403.

## 6. User Management Module – M02

### 6.1 Models

- User
- Role

### 6.2 Schemas

- UserUpdate
- UserResponse
- RoleUpdate
- AccountStatusUpdate

### 6.3 Service Functions

- get_all_users(db, filters)
- get_user_by_id(db, user_id)
- update_user(db, user_id, user_data)
- assign_user_role(db, user_id, role_id)
- deactivate_user(db, user_id)
- activate_user(db, user_id)

### 6.4 API Endpoints

| Method | Endpoint |
|---|---|
| GET | /users |
| GET | /users/{id} |
| PATCH | /users/{id} |
| PATCH | /users/{id}/role |
| PATCH | /users/{id}/status |

### 6.5 Frontend Functions

File: users.js

- loadUsers()
- loadUserDetails()
- updateUser()
- assignRole()
- changeUserStatus()

### 6.6 Validation

- Only authorized administrators can assign roles.
- Invalid roles must be rejected.
- Users cannot grant themselves additional privileges.
- The last active administrator must not be accidentally deactivated.

## 7. Category Management Module – M03

### 7.1 Model

File: models/category.py

Attributes:

- id
- name
- description
- is_active
- created_at
- updated_at

### 7.2 Schemas

- CategoryCreate
- CategoryUpdate
- CategoryResponse

### 7.3 Service Functions

- create_category(db, category_data)
- get_all_categories(db, filters)
- get_category_by_id(db, category_id)
- update_category(db, category_id, category_data)
- deactivate_category(db, category_id)

### 7.4 API Endpoints

| Method | Endpoint |
|---|---|
| POST | /categories |
| GET | /categories |
| GET | /categories/{id} |
| PUT | /categories/{id} |
| PATCH | /categories/{id}/deactivate |

### 7.5 Frontend Functions

File: categories.js

- loadCategories()
- createCategory()
- editCategory()
- updateCategory()
- deactivateCategory()
- resetCategoryForm()

### 7.6 Validation

- Category name is required.
- Duplicate category names are not allowed.
- Referenced categories must not be destructively deleted.
- Inactive categories must not be assigned to new products.

## 8. Supplier Management Module – M04

### 8.1 Model

File: models/supplier.py

Attributes:

- id
- name
- contact_person
- email
- phone
- address
- tax_identifier
- is_active
- created_at
- updated_at

### 8.2 Schemas

- SupplierCreate
- SupplierUpdate
- SupplierResponse

### 8.3 Service Functions

- create_supplier(db, supplier_data)
- get_all_suppliers(db, filters)
- get_supplier_by_id(db, supplier_id)
- update_supplier(db, supplier_id, supplier_data)
- deactivate_supplier(db, supplier_id)

### 8.4 API Endpoints

- POST /suppliers
- GET /suppliers
- GET /suppliers/{id}
- PUT /suppliers/{id}
- PATCH /suppliers/{id}/deactivate

### 8.5 Frontend Functions

- loadSuppliers()
- createSupplier()
- editSupplier()
- updateSupplier()
- deactivateSupplier()
- resetSupplierForm()

### 8.6 Validation

- Supplier name is required.
- Contact information must be validated when provided.
- Inactive suppliers must not be selected for new purchase orders.
- Existing purchase history must be preserved.

## 9. Customer Management Module – M05

### 9.1 Model

File: models/customer.py

Attributes:

- id
- name
- email
- phone
- billing_address
- shipping_address
- is_active
- created_at
- updated_at

### 9.2 Schemas

- CustomerCreate
- CustomerUpdate
- CustomerResponse

### 9.3 Service Functions

- create_customer(db, customer_data)
- get_all_customers(db, filters)
- get_customer_by_id(db, customer_id)
- update_customer(db, customer_id, customer_data)
- deactivate_customer(db, customer_id)
- get_customer_order_history(db, customer_id)

### 9.4 API Endpoints

- POST /customers
- GET /customers
- GET /customers/{id}
- PUT /customers/{id}
- PATCH /customers/{id}/deactivate
- GET /customers/{id}/orders

### 9.5 Frontend Functions

- loadCustomers()
- createCustomer()
- editCustomer()
- updateCustomer()
- deactivateCustomer()
- loadCustomerOrderHistory()

### 9.6 Validation

- Customer name is required.
- Contact information must be valid when provided.
- Inactive customers must not be used for new sales orders.
- Historical orders must remain accessible.

## 10. Warehouse Management Module – M06

### 10.1 Model

File: models/warehouse.py

Attributes:

- id
- name
- code
- address
- is_active
- created_at
- updated_at

### 10.2 Schemas

- WarehouseCreate
- WarehouseUpdate
- WarehouseResponse

### 10.3 Service Functions

- create_warehouse(db, warehouse_data)
- get_all_warehouses(db, filters)
- get_warehouse_by_id(db, warehouse_id)
- update_warehouse(db, warehouse_id, warehouse_data)
- deactivate_warehouse(db, warehouse_id)

### 10.4 API Endpoints

- POST /warehouses
- GET /warehouses
- GET /warehouses/{id}
- PUT /warehouses/{id}
- PATCH /warehouses/{id}/deactivate
- GET /warehouses/{id}/inventory

### 10.5 Validation

- Warehouse code must be unique.
- Warehouse name is required.
- Warehouses with remaining stock or unresolved transactions must not be deactivated without resolution.

## 11. Product Management Module – M07

### 11.1 Model

File: models/product.py

Attributes:

| Attribute | Type |
|---|---|
| id | Integer |
| sku | String |
| name | String |
| description | Text |
| category_id | Foreign key |
| supplier_id | Optional foreign key |
| purchase_price | Decimal |
| selling_price | Decimal |
| reorder_level | Integer |
| is_active | Boolean |
| created_at | DateTime |
| updated_at | DateTime |

The initial design supports an optional preferred supplier for each product.

### 11.2 Schemas

- ProductCreate
- ProductUpdate
- ProductResponse

### 11.3 Service Functions

- create_product(db, product_data)
- get_all_products(db, filters)
- get_product_by_id(db, product_id)
- get_product_by_sku(db, sku)
- update_product(db, product_id, product_data)
- deactivate_product(db, product_id)

### 11.4 API Endpoints

- POST /products
- GET /products
- GET /products/{id}
- PUT /products/{id}
- PATCH /products/{id}/deactivate

### 11.5 Frontend Files

```text
frontend/products/
├── products.html
├── css/products.css
└── js/products.js
```

### 11.6 Frontend Functions

- loadCategories()
- loadSuppliers()
- loadProducts()
- createProduct()
- editProduct()
- updateProduct()
- deactivateProduct()
- resetProductForm()
- searchProducts()

### 11.7 Product Creation Algorithm

1. Validate the request schema.
2. Verify user permissions.
3. Check whether SKU already exists.
4. Validate category.
5. Validate supplier when provided.
6. Validate purchase price and selling price.
7. Validate reorder level.
8. Create the product model.
9. Add the record to the database session.
10. Commit the transaction.
11. Refresh the product record.
12. Return the product response.

### 11.8 Validation

- SKU must be unique.
- Product name is required.
- Category must exist and be active.
- Supplier must exist and be active when provided.
- Prices must not be negative.
- Reorder level must not be negative.
- Product creation must not automatically increase stock.

## 12. Inventory Management Module – M08

### 12.1 Model

File: models/inventory.py

Attributes:

- id
- product_id
- warehouse_id
- physical_quantity
- reserved_quantity
- updated_at

The combination of product_id and warehouse_id must be unique.

Available quantity is derived from physical quantity minus reserved quantity.

### 12.2 Schemas

- InventoryResponse
- InventoryAdjustmentRequest
- InventorySummaryResponse

### 12.3 Service Functions

- get_inventory(db, filters)
- get_product_inventory(db, product_id)
- get_warehouse_inventory(db, warehouse_id)
- get_inventory_for_update(db, product_id, warehouse_id)
- increase_stock(db, product_id, warehouse_id, quantity)
- reserve_stock(db, product_id, warehouse_id, quantity)
- release_stock(db, product_id, warehouse_id, quantity)
- dispatch_reserved_stock(db, product_id, warehouse_id, quantity)
- decrease_available_stock(db, product_id, warehouse_id, quantity)
- adjust_inventory(db, adjustment_data, user_id)

### 12.4 API Endpoints

- GET /inventory
- GET /inventory/products/{product_id}
- GET /inventory/warehouses/{warehouse_id}
- GET /inventory/low-stock
- POST /inventory/adjustments

Internal stock mutation functions must not be exposed as unrestricted public APIs.

### 12.5 Inventory Formulas

Available Quantity = Physical Quantity - Reserved Quantity

Stock Receiving:

New Physical Quantity = Existing Physical Quantity + Received Quantity

Order Confirmation:

New Reserved Quantity = Existing Reserved Quantity + Order Quantity

Order Dispatch:

New Physical Quantity = Existing Physical Quantity - Dispatch Quantity

New Reserved Quantity = Existing Reserved Quantity - Dispatch Quantity

Order Cancellation:

New Reserved Quantity = Existing Reserved Quantity - Cancelled Reserved Quantity

### 12.6 Validation

- Quantities must be whole units.
- Stock mutation quantities must be positive.
- Physical quantity must not be negative.
- Reserved quantity must not be negative.
- Reserved quantity must not exceed physical quantity.
- Inventory operations must use appropriate database locking.
- Inventory mutation helpers must not independently commit when called within a larger business transaction.

## 13. Purchase Order Module – M09

### 13.1 Models

File: models/purchase_order.py

Attributes:

- id
- order_number
- supplier_id
- warehouse_id
- order_date
- status
- total_amount
- created_by
- created_at
- updated_at

File: models/purchase_order_item.py

Attributes:

- id
- purchase_order_id
- product_id
- ordered_quantity
- received_quantity
- unit_cost
- line_total

### 13.2 Schemas

- PurchaseOrderItemCreate
- PurchaseOrderCreate
- PurchaseOrderUpdate
- PurchaseOrderResponse
- PurchaseOrderItemResponse

### 13.3 Service Functions

- create_purchase_order(db, order_data, user_id)
- get_all_purchase_orders(db, filters)
- get_purchase_order_by_id(db, order_id)
- update_draft_purchase_order(db, order_id, order_data)
- approve_purchase_order(db, order_id, user_id)
- cancel_purchase_order(db, order_id, user_id)
- calculate_purchase_order_total(items)

### 13.4 API Endpoints

- POST /purchase-orders
- GET /purchase-orders
- GET /purchase-orders/{id}
- PUT /purchase-orders/{id}
- PATCH /purchase-orders/{id}/approve
- PATCH /purchase-orders/{id}/cancel

### 13.5 Order Statuses

- DRAFT
- APPROVED
- PARTIALLY_RECEIVED
- RECEIVED
- CANCELLED

### 13.6 Business Logic

- Validate supplier and warehouse.
- Validate all products.
- Validate positive order quantities.
- Validate unit costs.
- Calculate line totals and order total using Decimal.
- Create order header and items atomically.
- Do not increase inventory during order creation.
- Permit editing only for eligible draft orders.
- Reject cancellation of orders with received quantities unless a separate approved resolution workflow exists.

## 14. Stock In Module – M10

### 14.1 Models

- StockReceipt
- StockReceiptItem
- StockMovement

StockReceipt attributes:

- id
- receipt_number
- purchase_order_id
- received_by
- received_at
- idempotency_key

StockReceiptItem attributes:

- id
- receipt_id
- purchase_order_item_id
- received_quantity

### 14.2 Schemas

- StockReceiptCreate
- StockReceiptItemCreate
- StockReceiptResponse

### 14.3 Service Functions

- receive_purchase_order(db, receipt_data, user_id)
- get_stock_receipts(db, filters)
- get_stock_receipt_by_id(db, receipt_id)

### 14.4 API Endpoints

- POST /stock-in
- GET /stock-in
- GET /stock-in/{id}

### 14.5 Receiving Algorithm

1. Validate purchase order status.
2. Lock affected purchase order and inventory records.
3. Validate requested receipt items.
4. Calculate remaining receivable quantities.
5. Reject excessive receiving quantities.
6. Create receipt header and items.
7. Increase physical inventory.
8. Update received quantities.
9. Create stock movement records.
10. Update purchase order status.
11. Commit all changes together.
12. Return receipt response.

Any failure must roll back the complete receiving operation.

Duplicate requests must not increase inventory twice.

## 15. Sales Order Module – M11

### 15.1 Models

File: models/sales_order.py

Attributes:

- id
- order_number
- customer_id
- warehouse_id
- order_date
- status
- total_amount
- created_by
- created_at
- updated_at

File: models/sales_order_item.py

Attributes:

- id
- sales_order_id
- product_id
- ordered_quantity
- dispatched_quantity
- unit_price
- line_total

### 15.2 Schemas

- SalesOrderItemCreate
- SalesOrderCreate
- SalesOrderUpdate
- SalesOrderResponse
- SalesOrderItemResponse

### 15.3 Service Functions

- create_sales_order(db, order_data, user_id)
- get_all_sales_orders(db, filters)
- get_sales_order_by_id(db, order_id)
- update_draft_sales_order(db, order_id, order_data)
- confirm_sales_order(db, order_id, user_id)
- cancel_sales_order(db, order_id, user_id)
- calculate_sales_order_total(items)
- validate_order_stock(db, order_items, warehouse_id)

### 15.4 API Endpoints

- POST /sales-orders
- GET /sales-orders
- GET /sales-orders/{id}
- PUT /sales-orders/{id}
- PATCH /sales-orders/{id}/confirm
- PATCH /sales-orders/{id}/cancel

### 15.5 Order Statuses

- DRAFT
- CONFIRMED
- PARTIALLY_DISPATCHED
- DISPATCHED
- CANCELLED

### 15.6 Frontend Structure

```text
frontend/sales_orders/
├── sales_orders.html
├── new_order.html
├── css/
│   └── sales_orders.css
└── js/
    ├── sales_orders.js
    └── new_order.js
```

### 15.7 New Order JavaScript Functions

File: new_order.js

- loadCustomers()
- loadWarehouses()
- loadProducts()
- loadAvailableStock()
- addOrderItem()
- removeOrderItem()
- updateItemQuantity()
- calculateLineTotal()
- calculateOrderTotal()
- validateOrderForm()
- createSalesOrder()

File: sales_orders.js

- loadSalesOrders()
- viewOrderDetails()
- confirmSalesOrder()
- cancelSalesOrder()
- filterSalesOrders()

### 15.8 Order Creation Algorithm

1. Validate customer.
2. Validate warehouse.
3. Validate product identifiers.
4. Validate positive quantities.
5. Retrieve authoritative product prices.
6. Calculate line totals.
7. Calculate order total.
8. Create draft order.
9. Create order items.
10. Commit order and items together.
11. Return created order response.

Draft creation must not reserve or deduct inventory.

### 15.9 Order Confirmation Algorithm

1. Retrieve and lock the draft order.
2. Validate order status.
3. Lock required inventory records in a consistent order.
4. Validate available stock for every product.
5. Reserve the required quantities.
6. Change order status to CONFIRMED.
7. Record reservation-related audit or movement events.
8. Commit all changes together.

If any item has insufficient stock, the complete confirmation must fail without partial reservations.

### 15.10 Cancellation Algorithm

- Draft orders may be cancelled without stock changes.
- Confirmed orders with no dispatches may be cancelled by releasing reserved quantities.
- Partially or fully dispatched orders must use an appropriate remaining-order resolution or return workflow.

## 16. Stock Out Module – M12

### 16.1 Models

- StockDispatch
- StockDispatchItem
- StockMovement

### 16.2 Schemas

- StockDispatchCreate
- StockDispatchItemCreate
- StockDispatchResponse

### 16.3 Service Functions

- dispatch_sales_order(db, dispatch_data, user_id)
- get_stock_dispatches(db, filters)
- get_stock_dispatch_by_id(db, dispatch_id)

### 16.4 API Endpoints

- POST /stock-out
- GET /stock-out
- GET /stock-out/{id}

### 16.5 Dispatch Algorithm

1. Validate confirmed or partially dispatched order.
2. Lock order and inventory records.
3. Validate remaining dispatchable quantities.
4. Validate corresponding stock reservations.
5. Create dispatch records.
6. Reduce physical stock.
7. Reduce reserved stock.
8. Update dispatched item quantities.
9. Record stock movements.
10. Update order status.
11. Commit the transaction.

Duplicate dispatch requests must not deduct stock twice.

## 17. Stock Transfer Module – M13

### 17.1 Models

- StockTransfer
- StockTransferItem

### 17.2 Schemas

- StockTransferCreate
- StockTransferItemCreate
- StockTransferResponse

### 17.3 Service Functions

- create_stock_transfer(db, transfer_data, user_id)
- get_stock_transfers(db, filters)
- get_stock_transfer_by_id(db, transfer_id)

### 17.4 API Endpoints

- POST /stock-transfers
- GET /stock-transfers
- GET /stock-transfers/{id}

### 17.5 Transfer Algorithm

1. Validate source warehouse.
2. Validate destination warehouse.
3. Reject identical warehouses.
4. Validate products and quantities.
5. Lock affected inventory records.
6. Validate source available stock.
7. Reduce source physical stock.
8. Increase destination physical stock.
9. Create transfer records.
10. Record source and destination stock movements.
11. Commit the complete transaction.

Initial transfers will be immediate rather than using an in-transit workflow.

## 18. Returns Management Module – M14

### 18.1 Models

- Return
- ReturnItem

### 18.2 Schemas

- ReturnCreate
- ReturnItemCreate
- ReturnResponse

### 18.3 Service Functions

- create_sales_return(db, return_data, user_id)
- create_purchase_return(db, return_data, user_id)
- get_returns(db, filters)
- get_return_by_id(db, return_id)

### 18.4 API Endpoints

- POST /returns/sales
- POST /returns/purchases
- GET /returns
- GET /returns/{id}

### 18.5 Validation

- Returns must reference original transactions.
- Return quantities must not exceed eligible quantities.
- Previously returned quantities must be considered.
- Purchase returns require sufficient available stock.
- Only sellable sales returns increase available stock.
- Damaged returns must be separately tracked and excluded from sellable inventory.
- Duplicate returns must be prevented.

## 19. Billing and Payments Module – M15

### 19.1 Models

- Invoice
- InvoiceItem
- Payment

Invoice attributes:

- id
- invoice_number
- sales_order_id
- invoice_date
- total_amount
- status
- created_at

Payment attributes:

- id
- invoice_id
- amount
- payment_method
- reference_number
- payment_date
- created_by

### 19.2 Schemas

- InvoiceCreate
- InvoiceResponse
- PaymentCreate
- PaymentResponse

### 19.3 Service Functions

- generate_invoice(db, order_id, user_id)
- get_invoices(db, filters)
- get_invoice_by_id(db, invoice_id)
- record_payment(db, payment_data, user_id)
- get_invoice_payments(db, invoice_id)
- calculate_outstanding_balance(db, invoice_id)

### 19.4 API Endpoints

- POST /invoices
- GET /invoices
- GET /invoices/{id}
- POST /payments
- GET /payments
- GET /invoices/{id}/payments

### 19.5 Business Rules

- Initial invoices are generated for fully dispatched sales orders.
- Duplicate invoices must be prevented.
- Invoice values must be calculated from authoritative order records.
- Payment amount must be positive.
- Partial payments are supported.
- Payments must not exceed the outstanding balance in the initial scope.
- Financial values must use Decimal.
- Payments are manually recorded without a live payment gateway.

Outstanding Balance = Invoice Total - Successful Recorded Payments

## 20. Search and Filters Module – M16

### 20.1 Design

Search functionality will primarily be implemented through query parameters on existing module GET endpoints.

Examples:

- GET /products?search=laptop
- GET /customers?search=customer
- GET /sales-orders?status=CONFIRMED
- GET /inventory?warehouse_id=1

### 20.2 Common Query Parameters

- search
- status
- start_date
- end_date
- page
- page_size
- sort_by
- sort_order

### 20.3 Validation

- Page size must have a maximum limit.
- Sort fields must be explicitly allowed.
- Date ranges must be valid.
- Search queries must use safe parameterized database operations.

A separate global search endpoint may be added when required.

## 21. Transaction History Module – M17

### 21.1 Model

File: models/stock_movement.py

Attributes:

- id
- product_id
- warehouse_id
- movement_type
- physical_quantity_change
- reserved_quantity_change
- reference_type
- reference_id
- created_by
- created_at

### 21.2 Movement Types

- STOCK_IN
- STOCK_OUT
- RESERVATION
- RESERVATION_RELEASE
- TRANSFER_IN
- TRANSFER_OUT
- SALES_RETURN
- PURCHASE_RETURN
- ADJUSTMENT

### 21.3 Service Functions

- record_stock_movement(db, movement_data)
- get_stock_movements(db, filters)
- get_product_movement_history(db, product_id)

### 21.4 API Endpoints

- GET /history
- GET /history/products/{product_id}

Historical stock movements must not be editable through normal CRUD endpoints.

## 22. Dashboard Module – M18

### 22.1 Schemas

- DashboardSummary
- RecentOrderResponse
- LowStockResponse
- SalesTrendResponse

### 22.2 Service Functions

- get_dashboard_summary(db)
- get_recent_orders(db, limit)
- get_low_stock_products(db)
- get_sales_trend(db, date_range)

### 22.3 API Endpoints

- GET /dashboard/summary
- GET /dashboard/recent-orders
- GET /dashboard/low-stock
- GET /dashboard/sales-trend

### 22.4 Frontend Functions

- loadDashboardSummary()
- loadRecentOrders()
- loadLowStockProducts()
- loadSalesTrend()

Dashboard information must come from actual database queries.

Dashboard initialization must not create business records.

## 23. Reports Module – M19

### 23.1 Schemas

- SalesReportResponse
- PurchaseReportResponse
- InventoryReportResponse
- Payment