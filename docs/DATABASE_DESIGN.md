# Database Design Document

## StockFlow V2 – Inventory & Order Management System

**Version:** 1.0  
**Status:** Initial Design Draft  
**Database Name:** stockflow_v2_db  
**Database Engine:** MySQL InnoDB  
**ORM:** SQLAlchemy  
**Migration Tool:** Alembic  
**Reference Documents:** SRS.md, HLD.md, LLD.md, SYSTEM_DESIGN.md

---

## 1. Database Design Objectives

- Maintain reliable business data persistence.
- Maintain referential integrity.
- Prevent duplicate records.
- Prevent negative inventory.
- Support warehouse-specific stock management.
- Support purchase and sales order workflows.
- Support atomic database transactions.
- Support concurrent business operations.
- Maintain historical transaction records.
- Support efficient reporting and searching.

## 2. Database Configuration

| Configuration | Proposed Value |
|---|---|
| Database | MySQL |
| Database name | stockflow_v2_db |
| Storage engine | InnoDB |
| Character set | utf8mb4 |
| Database port | 3306 |
| Currency | INR |
| Quantity type | INT |
| Monetary type | DECIMAL(18,2) |
| Timestamp convention | UTC |
| Primary key strategy | Auto-increment integer |
| Migration strategy | Alembic |

Database credentials must be stored in environment variables.

The existing stockflow_db database must remain unaffected.

## 3. Database Naming Conventions

- Table names use plural snake_case.
- Column names use snake_case.
- Primary keys use id.
- Foreign keys use entity_id.
- Unique constraints use uq_table_columns.
- Foreign key constraints use fk_table_reference.
- Check constraints use ck_table_condition.
- Indexes use ix_table_columns.
- Boolean status fields use is_active or is_read.
- Creation timestamps use created_at.
- Modification timestamps use updated_at.

## 4. Common Column Conventions

| Column | Type | Rule |
|---|---|---|
| id | BIGINT | Primary key, auto increment |
| created_at | DATETIME | Required, UTC |
| updated_at | DATETIME | Required, UTC |
| is_active | BOOLEAN | Default true where applicable |
| created_by | BIGINT | Foreign key to users.id |

Unless explicitly marked optional, business identifiers and required attributes are NOT NULL.

Historical records must not be removed through uncontrolled cascading deletes.

## 5. Roles Table

Table: roles

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK, auto increment |
| name | VARCHAR(50) | Unique, required |
| description | VARCHAR(255) | Optional |
| created_at | DATETIME | Required |

Initial role values:

- ADMIN
- MANAGER
- SALES_STAFF
- WAREHOUSE_STAFF

Relationship:

One role can be assigned to multiple users.

## 6. Users Table

Table: users

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| name | VARCHAR(100) | Required |
| email | VARCHAR(255) | Unique, required |
| hashed_password | VARCHAR(255) | Required |
| role_id | BIGINT | FK roles.id |
| is_active | BOOLEAN | Default false for public registration |
| token_version | INT | Default 1, NOT NULL (JWT invalidation) |
| created_at | DATETIME | Required (UTC) |
| updated_at | DATETIME | Required (UTC) |

Rules:

- Store normalized email addresses.
- Never store plaintext passwords.
- Public registration must not grant privileged access.
- Newly registered accounts require administrator approval before activation.
- Provision the first administrator through a controlled setup process.
- Preserve users referenced by historical transactions.

## 7. Categories Table

Table: categories

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| name | VARCHAR(100) | Unique, required |
| description | TEXT | Optional |
| is_active | BOOLEAN | Default true |
| created_at | DATETIME | Required |
| updated_at | DATETIME | Required |

Relationship:

categories.id → products.category_id

One category can contain multiple products.

## 8. Suppliers Table

Table: suppliers

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| name | VARCHAR(150) | Required |
| contact_person | VARCHAR(100) | Optional |
| email | VARCHAR(255) | Optional |
| phone | VARCHAR(30) | Optional |
| address | TEXT | Optional |
| tax_identifier | VARCHAR(50) | Optional |
| is_active | BOOLEAN | Default true |
| created_at | DATETIME | Required |
| updated_at | DATETIME | Required |

Relationships:

- suppliers.id → products.supplier_id
- suppliers.id → purchase_orders.supplier_id

## 9. Customers Table

Table: customers

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| name | VARCHAR(150) | Required |
| email | VARCHAR(255) | Optional |
| phone | VARCHAR(30) | Optional |
| billing_address | TEXT | Optional |
| shipping_address | TEXT | Optional |
| is_active | BOOLEAN | Default true |
| created_at | DATETIME | Required |
| updated_at | DATETIME | Required |

Relationship:

customers.id → sales_orders.customer_id

## 10. Warehouses Table

Table: warehouses

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| name | VARCHAR(150) | Required |
| code | VARCHAR(50) | Unique |
| address | TEXT | Optional |
| is_active | BOOLEAN | Default true |
| created_at | DATETIME | Required |
| updated_at | DATETIME | Required |

Relationships:

- Inventory.
- Purchase orders.
- Sales orders.
- Stock movements.
- Stock transfers.

## 11. Products Table

Table: products

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| sku | VARCHAR(100) | Unique, required |
| name | VARCHAR(150) | Required |
| description | TEXT | Optional |
| category_id | BIGINT | FK categories.id |
| supplier_id | BIGINT | Nullable FK suppliers.id |
| purchase_price | DECIMAL(18,2) | Non-negative |
| selling_price | DECIMAL(18,2) | Non-negative |
| reorder_level | INT | Default 0, non-negative |
| is_active | BOOLEAN | Default true |
| created_at | DATETIME | Required |
| updated_at | DATETIME | Required |

Rules:

- SKU must be unique.
- Category must exist.
- Preferred supplier is optional.
- Prices must not be negative.
- Product creation must not increase inventory.

The preferred supplier does not restrict purchasing from other valid suppliers.

## 12. Inventory Table

Table: inventory

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| product_id | BIGINT | FK products.id |
| warehouse_id | BIGINT | FK warehouses.id |
| physical_quantity | INT | Default 0 |
| reserved_quantity | INT | Default 0 |
| created_at | DATETIME | Required |
| updated_at | DATETIME | Required |

Unique constraint:

UNIQUE(product_id, warehouse_id)

Check constraints:

- physical_quantity >= 0
- reserved_quantity >= 0
- reserved_quantity <= physical_quantity

Available quantity is calculated as:

physical_quantity - reserved_quantity

Available quantity must not be independently stored and updated.

## 13. Purchase Orders Table

Table: purchase_orders

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| order_number | VARCHAR(50) | Unique |
| supplier_id | BIGINT | FK suppliers.id |
| warehouse_id | BIGINT | FK warehouses.id |
| order_date | DATE | Required, Indexed |
| status | VARCHAR(30) | Default DRAFT |
| total_amount | DECIMAL(18,2) | Non-negative |
| notes | TEXT | Optional |
| created_by | BIGINT | FK users.id |
| created_at | DATETIME | Required |
| updated_at | DATETIME | Required |

Allowed statuses:

- DRAFT
- APPROVED
- PARTIALLY_RECEIVED
- RECEIVED
- CANCELLED

## 14. Purchase Order Items Table

Table: purchase_order_items

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| purchase_order_id | BIGINT | FK purchase_orders.id |
| product_id | BIGINT | FK products.id |
| ordered_quantity | INT | Greater than zero |
| received_quantity | INT | Default 0 |
| unit_cost | DECIMAL(18,2) | Non-negative |
| line_total | DECIMAL(18,2) | Non-negative |

Unique constraint:

UNIQUE(purchase_order_id, product_id)

Rules:

- received_quantity >= 0
- received_quantity <= ordered_quantity
- line_total = ordered_quantity × unit_cost

## 15. Stock Receipts Table

Table: stock_receipts

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| receipt_number | VARCHAR(50) | Unique |
| purchase_order_id | BIGINT | FK purchase_orders.id |
| received_by | BIGINT | FK users.id |
| received_at | DATETIME | Required |
| notes | TEXT | Optional |

Multiple receipts may reference one purchase order.

## 16. Stock Receipt Items Table

Table: stock_receipt_items

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| receipt_id | BIGINT | FK stock_receipts.id |
| purchase_order_item_id | BIGINT | FK purchase_order_items.id |
| received_quantity | INT | Greater than zero |

Unique constraint:

UNIQUE(receipt_id, purchase_order_item_id)

The backend must verify that the referenced purchase order item belongs to the receipt's purchase order.

## 17. Sales Orders Table

Table: sales_orders

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| order_number | VARCHAR(50) | Unique |
| customer_id | BIGINT | FK customers.id |
| warehouse_id | BIGINT | FK warehouses.id |
| order_date | DATE | Required, Indexed |
| status | VARCHAR(30) | Default DRAFT |
| total_amount | DECIMAL(18,2) | Non-negative |
| notes | TEXT | Optional |
| created_by | BIGINT | FK users.id |
| created_at | DATETIME | Required |
| updated_at | DATETIME | Required |

Allowed statuses:

- DRAFT
- CONFIRMED
- PARTIALLY_DISPATCHED
- DISPATCHED
- CANCELLED

## 18. Sales Order Items Table

Table: sales_order_items

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| sales_order_id | BIGINT | FK sales_orders.id |
| product_id | BIGINT | FK products.id |
| ordered_quantity | INT | Greater than zero |
| dispatched_quantity | INT | Default 0 |
| unit_price | DECIMAL(18,2) | Non-negative |
| line_total | DECIMAL(18,2) | Non-negative |

Unique constraint:

UNIQUE(sales_order_id, product_id)

Rules:

- dispatched_quantity >= 0
- dispatched_quantity <= ordered_quantity
- line_total = ordered_quantity × unit_price

Unit price represents the price captured at order creation.

Future product price changes must not alter historical order prices.

## 19. Stock Dispatches Table

Table: stock_dispatches

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| dispatch_number | VARCHAR(50) | Unique |
| sales_order_id | BIGINT | FK sales_orders.id |
| dispatched_by | BIGINT | FK users.id |
| dispatched_at | DATETIME | Required |
| notes | TEXT | Optional |

Multiple dispatches may reference one sales order.

## 20. Stock Dispatch Items Table

Table: stock_dispatch_items

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| dispatch_id | BIGINT | FK stock_dispatches.id |
| sales_order_item_id | BIGINT | FK sales_order_items.id |
| dispatched_quantity | INT | Greater than zero |

Unique constraint:

UNIQUE(dispatch_id, sales_order_item_id)

The backend must verify that the referenced sales order item belongs to the dispatch's sales order.

## 21. Stock Movements Table

Table: stock_movements

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| product_id | BIGINT | FK products.id |
| warehouse_id | BIGINT | FK warehouses.id |
| movement_type | VARCHAR(40) | Required |
| physical_quantity_change | INT | Signed quantity |
| reserved_quantity_change | INT | Signed quantity |
| physical_quantity_after | INT | Non-negative |
| reserved_quantity_after | INT | Non-negative |
| reference_type | VARCHAR(50) | Required |
| reference_id | BIGINT | Required |
| created_by | BIGINT | FK users.id |
| created_at | DATETIME | Required |

Movement types:

- STOCK_IN
- STOCK_OUT
- RESERVATION
- RESERVATION_RELEASE
- TRANSFER_IN
- TRANSFER_OUT
- SALES_RETURN
- PURCHASE_RETURN
- ADJUSTMENT

Reference type and reference ID form a logical polymorphic reference.

The service layer must validate the referenced business record because one conventional foreign key cannot reference multiple different tables.

Stock movements must be append-only through normal application operations.

> **Implementation Note (Stock Transfers & Returns Deferred):** Tables `22`–`25` (`stock_transfers`, `stock_transfer_items`, `returns`, `return_items`) and separate `notifications`/`audit_logs`/`idempotency_keys` tables are **not implemented** in the current MySQL schema (`21` tables total = `20` application tables + `alembic_version`, head revision `c4e8f1a29b10`). Idempotency keys (`idempotency_key`, `request_hash`) are stored directly on `stock_receipts`, `stock_dispatches`, and `payments`. Stock movement deltas are stored in `stock_movements` as `physical_delta`, `reserved_delta` with movement types `PURCHASE_RECEIPT`, `SALES_DISPATCH`, `SALES_RESERVATION`, and `SALES_RESERVATION_RELEASE`.

## 22. Stock Transfers Table *(Deferred / Not Implemented)*

Table: stock_transfers

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| transfer_number | VARCHAR(50) | Unique |
| source_warehouse_id | BIGINT | FK warehouses.id |
| destination_warehouse_id | BIGINT | FK warehouses.id |
| transferred_by | BIGINT | FK users.id |
| transferred_at | DATETIME | Required |
| notes | TEXT | Optional |

Check constraint:

source_warehouse_id != destination_warehouse_id

## 23. Stock Transfer Items Table

Table: stock_transfer_items

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| transfer_id | BIGINT | FK stock_transfers.id |
| product_id | BIGINT | FK products.id |
| quantity | INT | Greater than zero |

Unique constraint:

UNIQUE(transfer_id, product_id)

Source and destination inventory updates must execute atomically.

## 24. Returns Table

Table: returns

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| return_number | VARCHAR(50) | Unique |
| return_type | VARCHAR(20) | SALES or PURCHASE |
| dispatch_id | BIGINT | Nullable FK stock_dispatches.id |
| receipt_id | BIGINT | Nullable FK stock_receipts.id |
| reason | TEXT | Required |
| returned_by | BIGINT | FK users.id |
| returned_at | DATETIME | Required |

Rules:

- Sales returns must reference a dispatch.
- Purchase returns must reference a receipt.
- Exactly one source transaction must be provided.
- Source transaction type must match return_type.

## 25. Return Items Table

Table: return_items

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| return_id | BIGINT | FK returns.id |
| dispatch_item_id | BIGINT | Nullable FK stock_dispatch_items.id |
| receipt_item_id | BIGINT | Nullable FK stock_receipt_items.id |
| quantity | INT | Greater than zero |
| condition | VARCHAR(30) | SELLABLE or DAMAGED |

Rules:

- Exactly one source item must be provided.
- Source item must belong to the return's source transaction.
- Total returned quantity must not exceed the original eligible quantity.
- Sellable sales returns increase sellable inventory.
- Damaged sales returns are tracked separately in return records and excluded from sellable inventory.
- Purchase returns must validate available stock.

Financial credit notes, refunds, and damaged-stock disposal workflows require additional design before the returns module is considered complete.

## 26. Invoices Table

Table: invoices *(Current schema derives paid totals dynamically from `payments`; `created_at` supplies invoice date; `customer_id` and `customer_name` preserve historical customer snapshots)*

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| invoice_number | VARCHAR(50) | Unique |
| sales_order_id | BIGINT | Unique FK sales_orders.id |
| customer_id | BIGINT | FK customers.id |
| customer_name | VARCHAR(150) | Historical snapshot |
| total_amount | DECIMAL(18,2) | Non-negative |
| created_by | BIGINT | FK users.id |
| created_at | DATETIME | Required (UTC) |

## 27. Invoice Items Table

Table: invoice_items

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| invoice_id | BIGINT | FK invoices.id |
| product_id | BIGINT | FK products.id |
| product_name | VARCHAR(150) | Historical snapshot |
| sku | VARCHAR(100) | Historical snapshot |
| quantity | INT | Greater than zero |
| unit_price | DECIMAL(18,2) | Non-negative |
| line_total | DECIMAL(18,2) | Non-negative |

Unique constraint:

UNIQUE(invoice_id, product_id)

Invoice details preserve historical product names, SKU values, quantities, and prices.

## 28. Payments Table

Table: payments

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| invoice_id | BIGINT | FK invoices.id |
| payment_number | VARCHAR(50) | Unique |
| amount | DECIMAL(18,2) | Greater than zero |
| payment_method | VARCHAR(30) | Required |
| transaction_reference | VARCHAR(100) | Optional |
| notes | VARCHAR(500) | Optional |
| payment_date | DATE | Required (Business Date) |
| received_by | BIGINT | FK users.id |
| idempotency_key | VARCHAR(64) | Required |
| request_hash | VARCHAR(64) | Required |
| created_at | DATETIME | Required (UTC) |

Unique idempotency constraint: `UNIQUE(received_by, idempotency_key)`.

Proposed payment methods:

- CASH
- CARD
- UPI
- BANK_TRANSFER

Outstanding balance:

Invoice total - Sum of recorded payments

The payment service must lock the invoice before validating and recording payments.

Initial payments are manually recorded.

## 29. Notifications Table

Table: notifications

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| user_id | BIGINT | FK users.id |
| notification_type | VARCHAR(50) | Required |
| title | VARCHAR(150) | Required |
| message | TEXT | Required |
| is_read | BOOLEAN | Default false |
| created_at | DATETIME | Required |
| read_at | DATETIME | Optional |

Notifications must be accessible only to authorized recipients.

## 30. Audit Logs Table

Table: audit_logs

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| user_id | BIGINT | FK users.id, nullable for system actions |
| module_name | VARCHAR(100) | Required |
| action | VARCHAR(50) | Required |
| entity_id | BIGINT | Optional |
| description | TEXT | Optional |
| created_at | DATETIME | Required |

Audit records must not contain passwords, tokens, or database credentials.

## 31. Idempotency Keys Table

Table: idempotency_keys

| Column | Data Type | Constraint |
|---|---|---|
| id | BIGINT | PK |
| user_id | BIGINT | FK users.id |
| operation | VARCHAR(100) | Required |
| idempotency_key | VARCHAR(100) | Required |
| request_hash | CHAR(64) | Required |
| response_status | INT | Required on completion |
| response_body | JSON | Optional |
| created_at | DATETIME | Required |
| expires_at | DATETIME | Optional |

Unique constraint:

UNIQUE(user_id, operation, idempotency_key)

Rules:

- Identical completed requests may return the previous result.
- Reusing a key with different request data must be rejected.
- Business changes and successful idempotency records must be coordinated transactionally.
- Response data must not contain secrets.
- Key retention must match the operation's retry requirements.
- Permanent business uniqueness constraints remain necessary.

## 32. Entity Relationships

| Parent Table | Child Table | Relationship |
|---|---|---|
| roles | users | One-to-many |
| categories | products | One-to-many |
| suppliers | products | One-to-many, optional |
| suppliers | purchase_orders | One-to-many |
| customers | sales_orders | One-to-many |
| warehouses | inventory | One-to-many |
| products | inventory | One-to-many |
| purchase_orders | purchase_order_items | One-to-many |
| products | purchase_order_items | One-to-many |
| purchase_orders | stock_receipts | One-to-many |
| stock_receipts | stock_receipt_items | One-to-many |
| purchase_order_items | stock_receipt_items | One-to-many |
| sales_orders | sales_order_items | One-to-many |
| products | sales_order_items | One-to-many |
| sales_orders | stock_dispatches | One-to-many |
| stock_dispatches | stock_dispatch_items | One-to-many |
| sales_order_items | stock_dispatch_items | One-to-many |
| stock_transfers | stock_transfer_items | One-to-many |
| returns | return_items | One-to-many |
| sales_orders | invoices | One-to-zero-or-one |
| invoices | invoice_items | One-to-many |
| invoices | payments | One-to-many |
| users | notifications | One-to-many |
| users | audit_logs | One-to-many |

Products and warehouses have a many-to-many relationship through the inventory table.

Additional foreign key relationships are defined in the individual table specifications.

## 33. Database Normalization

### First Normal Form (1NF)

Each column contains atomic values.

Multiple products must not be stored as comma-separated values inside an order record.

### Second Normal Form (2NF)

Non-key attributes must depend on the complete candidate key.

Order header information and order item information must be stored separately.

### Third Normal Form (3NF)

Non-key attributes should not depend transitively on other non-key attributes.

Category details belong in the categories table.

Supplier details belong in the suppliers table.

Product details reference those tables through foreign keys.

Historical price snapshots and transaction totals are intentional stored values.

Stored totals must be calculated and maintained consistently by the backend.

## 34. Indexing Strategy

| Table | Proposed Index |
|---|---|
| users | UNIQUE(email) |
| roles | UNIQUE(name) |
| categories | UNIQUE(name) |
| warehouses | UNIQUE(code) |
| products | UNIQUE(sku) |
| products | INDEX(category_id, is_active) |
| inventory | UNIQUE(product_id, warehouse_id) |
| inventory | INDEX(warehouse_id, product_id) |
| purchase_orders | UNIQUE(order_number) |
| purchase_orders | INDEX(status, order_date) |
| sales_orders | UNIQUE(order_number) |
| sales_orders | INDEX(status, order_date) |
| sales_orders | INDEX(customer_id, order_date) |
| stock_movements | INDEX(product_id, warehouse_id, created_at) |
| invoices | UNIQUE(invoice_number) |
| invoices | UNIQUE(sales_order_id) |
| payments | INDEX(invoice_id, payment_date) |
| notifications | INDEX(user_id, is_read, created_at) |
| audit_logs | INDEX(user_id, created_at) |
| idempotency_keys | UNIQUE(user_id, operation, idempotency_key) |

Final indexes must be validated against actual query patterns.

Avoid redundant indexes.

## 35. Foreign Key Deletion Strategy

- Preserve historical business records.
- Use RESTRICT or NO ACTION for important historical references.
- Deactivate master data instead of deleting referenced records.
- Allow controlled deletion of eligible draft records only.
- Use cascading deletion only for explicitly approved dependent records.
- Never cascade product deletion into completed order history.

## 36. Inventory Transaction Rules

Purchase receiving:

Increase physical quantity.

Sales order confirmation:

Increase reserved quantity.

Sales dispatch:

Decrease physical and reserved quantities.

Order cancellation:

Release eligible reserved quantities.

Stock transfer:

Decrease source physical quantity and increase destination physical quantity.

Every inventory mutation must maintain valid quantities and create corresponding stock movement records.

Related changes must commit together.

## 37. Database Creation Order

Proposed dependency-based migration sequence:

1. roles
2. users
3. categories
4. suppliers
5. customers
6. warehouses
7. products
8. inventory
9. stock_movements
10. purchase_orders
11. purchase_order_items
12. stock_receipts
13. stock_receipt_items
14. sales_orders
15. sales_order_items
16. stock_dispatches
17. stock_dispatch_items
18. stock_transfers
19. stock_transfer_items
20. returns
21. return_items
22. invoices
23. invoice_items
24. payments
25. notifications
26. audit_logs
27. idempotency_keys

Supporting tables such as audit_logs and idempotency_keys may be introduced earlier when required by business operations.

Actual migrations will follow module dependencies.

## 38. Database Security

- Use a dedicated application database user.
- Do not use root credentials for normal application operations.
- Store credentials in environment variables.
- Use parameterized SQLAlchemy queries.
- Restrict database privileges.
- Keep development and test databases separate.
- Maintain secure backups.
- Never expose database credentials to the frontend.

## 39. Migration Strategy

Alembic will manage database schema changes.

Migration workflow:

1. Define SQLAlchemy models.
2. Generate migration revisions.
3. Review migration operations.
4. Apply migrations to the intended database.
5. Verify tables and constraints.
6. Test application compatibility.

Do not use destructive schema changes without review.

Do not modify the existing StockFlow database.

## 40. Database Verification Strategy

Every module must verify:

- Table creation.
- Column data types.
- Primary keys.
- Foreign keys.
- Unique constraints.
- Check constraints.
- Indexes.
- Insert operations.
- Select operations.
- Update operations.
- Eligible deletion or deactivation.
- Transaction rollback.
- Persistence after application restart.

Automated tests must use an isolated test database.

## 41. Design Assumptions and Limitations

- Single business with multiple warehouses.
- Whole-unit quantities.
- INR currency.
- Optional preferred supplier per product.
- One product line per product within an order.
- Immediate warehouse transfers.
- One invoice per fully dispatched sales order.
- Manual payment recording.
- Public registration requires administrator activation.
- Damaged returns are excluded from sellable inventory.
- Advanced accounting, refunds, credit notes, and damaged-stock disposal require additional design.

## 42. Conclusion

The proposed StockFlow V2 database contains 27 tables supporting authentication, master data, inventory, purchase orders, sales orders, stock movements, billing, payments, notifications, and audit functionality.

Database tables will be implemented incrementally using SQLAlchemy models and Alembic migrations.

Each module will be tested and verified before proceeding to dependent modules.