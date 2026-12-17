# System Design Document

## StockFlow V2 – Inventory & Order Management System

**Document Version:** 1.0  
**Document Status:** Initial Draft  
**Architecture:** Three-Tier Modular Monolith  
**Database:** stockflow_v2_db  
**Reference Documents:** SRS.md, HLD.md, LLD.md

---

## 1. System Overview

StockFlow V2 is a centralized inventory and order management system designed to manage business products, suppliers, customers, warehouses, purchases, sales, inventory movements, invoices, payments, and reports.

The system will maintain accurate inventory quantities and ensure consistency across interconnected business operations.

## 2. System Design Goals

- Maintain accurate inventory information.
- Prevent negative inventory and overselling.
- Ensure reliable database persistence.
- Support multiple warehouses.
- Maintain secure authentication and authorization.
- Prevent duplicate business transactions.
- Maintain clear module boundaries.
- Support concurrent user requests.
- Provide reliable reporting.
- Support future application expansion.

## 3. System Scope

The current V2 implementation supports:

- One business organization.
- Multiple warehouses and 13 implemented core modules (`20` app tables + `alembic_version`).
- Multiple authorized users with role-based access control (`ADMIN`, `MANAGER`, `SALES_STAFF`, `WAREHOUSE_STAFF`) and per-user `token_version` JWT revocation.
- Whole-unit product quantities.
- INR currency and configurable `BUSINESS_TIMEZONE` calendar dates (`UTC` timestamps).
- Manual payment recording and CSV-exportable reports.
- Centralized MySQL database (`stockflow_v2_db`).

Advanced distributed infrastructure, live payment gateways, Stock Transfers, Returns, standalone Search/History endpoints, In-App Notifications, Audit Logs, multi-business tenancy, and Docker deployment are deferred outside the current implementation scope.

## 4. System Architecture

The application will use a three-tier architecture.

```text
Users
  |
Web Browser
  |
HTML + CSS + JavaScript
  |
HTTP / REST API
  |
FastAPI Application
  |
Middleware
  |
Authentication and Authorization
  |
Module Routers
  |
Business Services
  |
SQLAlchemy ORM
  |
MySQL Database
```

### 4.1 Presentation Layer

The presentation layer provides browser-based application pages.

Responsibilities:

- Display application forms and tables.
- Collect user input.
- Perform basic client-side validation.
- Send API requests.
- Display API responses.
- Maintain temporary UI state.
- Handle loading and error states.

### 4.2 Application Layer

The application layer contains the FastAPI backend.

Responsibilities:

- Process incoming requests.
- Validate request schemas.
- Authenticate users.
- Enforce permissions.
- Execute business rules.
- Coordinate database transactions.
- Return structured responses.

### 4.3 Data Layer

The data layer contains MySQL.

Responsibilities:

- Persist business records.
- Maintain relationships.
- Enforce database constraints.
- Support concurrent transactions.
- Maintain data integrity.
- Provide query results.

## 5. System Components

| Component | Responsibility |
|---|---|
| Frontend Pages | User interaction |
| JavaScript Modules | API communication |
| FastAPI Application | Request processing |
| Middleware | Cross-cutting request handling |
| Authentication | User identity validation |
| Authorization | Role and permission enforcement |
| Routers | API endpoint definitions |
| Schemas | Request and response validation |
| Services | Business logic |
| ORM Models | Database table mapping |
| Database Engine | Connection management |
| Database Sessions | Transaction coordination |
| MySQL | Persistent data storage |
| Alembic | Database schema migrations |
| Audit Logs | Important business activity tracking |

## 6. Application Module Design

| ID | Module | Primary Responsibility |
|---|---|---|
| M01 | Authentication | User authentication |
| M02 | Users | Roles and user management |
| M03 | Categories | Product classification |
| M04 | Suppliers | Supplier management |
| M05 | Customers | Customer management |
| M06 | Warehouses | Warehouse management |
| M07 | Products | Product information |
| M08 | Inventory | Stock quantity management |
| M09 | Purchase Orders | Supplier orders |
| M10 | Stock In | Product receiving |
| M11 | Sales Orders | Customer orders |
| M12 | Stock Out | Product dispatch |
| M13 | Stock Transfers | Warehouse transfers |
| M14 | Returns | Purchase and sales returns |
| M15 | Billing and Payments | Invoices and payments |
| M16 | Search and Filters | Data retrieval |
| M17 | History | Inventory movement history |
| M18 | Dashboard | Business statistics |
| M19 | Reports | Business reports |
| M20 | Notifications | Application alerts |
| M21 | Audit Logs | Business activity tracking |

## 7. Context-Level Data Flow Diagram

```text
Administrator
Manager
Sales Staff
Warehouse Staff
      |
      | Authentication and Business Requests
      v
+--------------------------------+
|       StockFlow V2 System      |
+--------------------------------+
      |
      | Store and Retrieve Records
      v
+--------------------------------+
|         MySQL Database         |
+--------------------------------+
```

Authorized users interact with StockFlow through the frontend.

All business data access occurs through backend APIs.

## 8. Level-1 Data Flow Design

```text
User
 |
 +-- Authentication Process
 |        |
 |        +-- Users and Roles
 |
 +-- Master Data Process
 |        |
 |        +-- Categories
 |        +-- Products
 |        +-- Suppliers
 |        +-- Customers
 |        +-- Warehouses
 |
 +-- Purchase Process
 |        |
 |        +-- Purchase Orders
 |        +-- Stock Receipts
 |
 +-- Sales Process
 |        |
 |        +-- Sales Orders
 |        +-- Stock Dispatches
 |
 +-- Inventory Process
 |        |
 |        +-- Inventory
 |        +-- Stock Movements
 |        +-- Transfers
 |        +-- Returns
 |
 +-- Billing Process
 |        |
 |        +-- Invoices
 |        +-- Payments
 |
 +-- Reporting Process
          |
          +-- Dashboard
          +-- Reports
          +-- Transaction History
```

Each process must communicate with the appropriate service and database entities.

## 9. Request Processing Lifecycle

### 9.1 Application Startup

1. Load environment configuration.
2. Initialize database engine.
3. Configure database session factory.
4. Initialize FastAPI.
5. Register middleware.
6. Register module routers.
7. Start the application server.

Database schema changes will be managed through migrations rather than destructive startup operations.

### 9.2 API Request Processing

1. User performs an action.
2. JavaScript sends an HTTP request.
3. Middleware processes the request.
4. FastAPI identifies the matching endpoint.
5. FastAPI resolves dependencies and validates request data.
6. Authentication and authorization checks are performed where required.
7. The endpoint calls the appropriate service.
8. The service validates business rules.
9. SQLAlchemy performs database operations.
10. The transaction commits or rolls back when applicable.
11. The backend returns an API response.
12. JavaScript updates the frontend.

## 10. Authentication System Design

### 10.1 Registration Sequence

```text
User
  |
register.html
  |
register.js
  |
POST /auth/register
  |
Authentication Router
  |
Authentication Service
  |
Password Hashing
  |
User ORM Model
  |
MySQL Users Table
  |
Registration Response
```

Registration must validate the input and prevent duplicate email addresses.

Passwords must be hashed using Argon2.

Public registration must not grant privileged access.

The initial administrator must be created through a controlled setup process.

### 10.2 Login Sequence

```text
User
  |
login.html
  |
login.js
  |
POST /auth/login
  |
Authentication Router
  |
Authentication Service
  |
Retrieve User from MySQL
  |
Verify Password
  |
Generate JWT
  |
Return Access Token
  |
Frontend Authentication State
  |
Authorized Application Page
```

Invalid credentials and inactive accounts must be rejected.

### 10.3 Protected Request Sequence

1. JavaScript retrieves the access token.
2. JavaScript sends the Authorization header.
3. The authentication dependency validates the token.
4. The backend retrieves the current user.
5. The backend verifies account status.
6. The backend verifies required permissions.
7. The authorized business operation executes.

The backend must not rely on frontend role checks for security.

## 11. Master Data System Design

Master data includes:

- Categories.
- Suppliers.
- Customers.
- Warehouses.
- Products.

Master data modules provide the information required by dependent business workflows.

### 11.1 Product Creation

1. Retrieve active categories and suppliers.
2. User enters product information.
3. Frontend sends POST /products.
4. Backend validates the request.
5. Backend verifies SKU uniqueness.
6. Backend validates category and supplier references.
7. Backend creates the product record.
8. MySQL persists the record.
9. Backend returns the created product.
10. Frontend retrieves the updated product list.

Product creation must not automatically increase physical inventory.

## 12. Inventory System Design

Inventory is maintained independently for each product and warehouse combination.

### 12.1 Inventory Quantities

Physical Quantity:

The quantity physically present in a warehouse.

Reserved Quantity:

The quantity allocated to confirmed sales orders.

Available Quantity:

Physical Quantity - Reserved Quantity.

### 12.2 Inventory Invariants

- Physical quantity must be greater than or equal to zero.
- Reserved quantity must be greater than or equal to zero.
- Reserved quantity must not exceed physical quantity.
- Available quantity must never be negative.
- Each product and warehouse combination must be unique.

### 12.3 Inventory Operations

| Operation | Physical Quantity | Reserved Quantity |
|---|---|---|
| Product creation | No change | No change |
| Purchase order creation | No change | No change |
| Stock receiving | Increase | No change |
| Draft sales order | No change | No change |
| Sales order confirmation | No change | Increase |
| Sales order cancellation | No change | Release remaining reservation |
| Sales order dispatch | Decrease | Decrease |
| Transfer out | Decrease | No change |
| Transfer in | Increase | No change |
| Sellable sales return | Increase | No change |
| Purchase return | Decrease | No change |

Inventory mutation logic must be centralized in the inventory service.

Every successful stock mutation must have a corresponding traceable movement record.

## 13. Purchase Order System Design

### 13.1 Purchase Order Creation

1. User selects a supplier.
2. User selects a warehouse.
3. User adds products and quantities.
4. Frontend submits the purchase order.
5. Backend validates references.
6. Backend calculates monetary totals.
7. Backend creates the purchase order header.
8. Backend creates purchase order items.
9. Backend commits the transaction.

Purchase order creation does not increase inventory.

### 13.2 Purchase Order Approval

Authorized users may approve eligible draft purchase orders.

Approved purchase orders become eligible for receiving.

### 13.3 Purchase Order Status Transitions

```text
DRAFT
  |
APPROVED
  |
PARTIALLY_RECEIVED
  |
RECEIVED
```

An approved order may also transition directly to RECEIVED when all items are received together.

Eligible draft and approved orders without receipts may be cancelled.

## 14. Stock Receiving System Design

### 14.1 Receiving Workflow

1. Select an approved or partially received purchase order.
2. Enter received quantities.
3. Validate remaining receivable quantities.
4. Lock the affected purchase order and inventory records.
5. Create stock receipt header and items.
6. Increase physical inventory.
7. Update purchase order received quantities.
8. Record stock movements.
9. Update purchase order status.
10. Commit the transaction.

### 14.2 Transaction Requirements

The following operations must succeed together:

- Stock receipt creation.
- Receipt item creation.
- Inventory updates.
- Purchase order item updates.
- Stock movement creation.
- Purchase order status update.

If any operation fails, the complete transaction must roll back.

## 15. Sales Order System Design

### 15.1 New Order Page

The New Order page must retrieve existing data using GET requests.

Required data:

- Active customers.
- Active warehouses.
- Active products.
- Available stock for the selected warehouse.

Opening the page must not automatically create a sales order.

### 15.2 Order Creation

1. User selects customer and warehouse.
2. User adds products and quantities.
3. JavaScript displays estimated order totals.
4. User submits the order.
5. Backend validates customer and warehouse.
6. Backend validates product references.
7. Backend retrieves authoritative selling prices.
8. Backend calculates order totals.
9. Backend creates order header and items.
10. Backend commits the draft order.
11. Frontend displays the created order.

Draft creation must not reserve or deduct inventory.

### 15.3 Order Confirmation

1. Retrieve and lock the draft order.
2. Validate order status.
3. Lock affected inventory records.
4. Validate available quantities.
5. Reserve all required stock.
6. Update order status.
7. Record reservation movements.
8. Commit the transaction.

If any item has insufficient stock, the entire confirmation must fail.

### 15.4 Order Status Transitions

```text
DRAFT
  |
CONFIRMED
  |
PARTIALLY_DISPATCHED
  |
DISPATCHED
```

A confirmed order may transition directly to DISPATCHED.

Eligible draft orders may be cancelled.

Confirmed orders without dispatches may be cancelled by releasing their reserved quantities.

Partially dispatched orders require an appropriate remaining-order resolution workflow.

## 16. Stock Dispatch System Design

### 16.1 Dispatch Workflow

1. Select a confirmed or partially dispatched sales order.
2. Enter dispatch quantities.
3. Validate remaining dispatchable quantities.
4. Lock the order and inventory records.
5. Validate stock reservations.
6. Create dispatch header and items.
7. Reduce physical inventory.
8. Reduce reserved inventory.
9. Update dispatched quantities.
10. Record stock movements.
11. Update order status.
12. Commit the transaction.

### 16.2 Dispatch Integrity

Dispatch quantities must not exceed the remaining ordered quantities.

The corresponding reserved quantities must be sufficient.

Duplicate dispatch requests must not deduct stock twice.

## 17. Stock Transfer System Design

1. Select source warehouse.
2. Select destination warehouse.
3. Select products and quantities.
4. Validate warehouse identifiers.
5. Reject identical source and destination warehouses.
6. Lock affected inventory records.
7. Validate available source stock.
8. Decrease source physical inventory.
9. Increase destination physical inventory.
10. Create transfer records.
11. Record source and destination stock movements.
12. Commit the complete transaction.

The initial system supports immediate transfers.

A failed destination update must roll back the source inventory update.

## 18. Returns System Design

### 18.1 Sales Returns

- Reference the original sales dispatch.
- Validate eligible return quantities.
- Consider previously returned quantities.
- Identify product condition.
- Increase sellable inventory only for eligible products.
- Track damaged returns separately.
- Record the return transaction.
- Record applicable stock movements.

### 18.2 Purchase Returns

- Reference the original purchase receipt.
- Validate eligible return quantities.
- Validate available inventory.
- Reduce physical inventory.
- Record return details and stock movements.

Applicable financial adjustments must be coordinated with billing.

Detailed return and credit adjustment rules will be finalized before implementation.

## 19. Billing and Payment System Design

### 19.1 Invoice Generation

1. Retrieve an eligible fully dispatched sales order.
2. Verify that an invoice does not already exist.
3. Retrieve authoritative order totals.
4. Generate a unique invoice number.
5. Create invoice header and line items.
6. Commit the invoice transaction.

### 19.2 Payment Recording

1. Retrieve and lock the invoice.
2. Calculate outstanding balance.
3. Validate payment amount.
4. Create the payment record.
5. Recalculate outstanding balance.
6. Update invoice payment status.
7. Commit the transaction.

### 19.3 Payment Statuses

- UNPAID
- PARTIALLY_PAID
- PAID

Outstanding Balance = Invoice Total - Recorded Payments

Financial adjustments from returns must be included once the credit adjustment workflow is implemented.

## 20. Database Transaction Management

The system will use transactional MySQL tables with the InnoDB storage engine.

### 20.1 ACID Properties

Atomicity:

All related database operations must succeed together or fail together.

Consistency:

Database records must satisfy business rules and constraints.

Isolation:

Concurrent transactions must not cause invalid inventory or financial calculations.

Durability:

Successfully committed transactions must remain persisted.

### 20.2 Transaction Boundaries

The outer business service must own the transaction boundary.

Nested inventory and stock movement functions must not independently commit a shared transaction.

Expected business errors and unexpected database errors must trigger appropriate rollback behavior.

### 20.3 SQLAlchemy Session Management

- Use request-scoped database sessions.
- Do not share sessions between concurrent requests.
- Close sessions after use.
- Roll back failed transactions.
- Keep transactions short.
- Avoid external network calls inside inventory transactions.

## 21. Concurrency Control

Multiple users may attempt to reserve or modify the same inventory simultaneously.

### 21.1 Overselling Prevention

Example:

Available stock is 10 units.

User A attempts to confirm an order for 8 units.

User B attempts to confirm an order for 5 units.

Without concurrency control, both users may read the same available quantity and create invalid reservations.

### 21.2 Proposed Solution

Use database row-level locking or equivalent conditional atomic updates.

For row-level locking:

1. Begin a transaction.
2. Lock the required inventory rows.
3. Read current quantities.
4. Validate available stock.
5. Update reserved quantities.
6. Commit the transaction.
7. Release database locks.

### 21.3 Deadlock Prevention

- Acquire inventory locks in a consistent order.
- Keep transactions short.
- Avoid unnecessary database operations.
- Handle deadlocks using bounded retries where safe.
- Retry the complete transaction rather than individual partial updates.

The unique product and warehouse constraint must also protect concurrent creation of inventory records.

## 22. Idempotency and Duplicate Prevention

The system must prevent repeated requests from creating duplicate business transactions.

Critical operations include:

- Stock receiving.
- Sales order confirmation.
- Stock dispatch.
- Stock transfers.
- Returns.
- Invoice generation.
- Payment recording.

Proposed mechanisms:

- Idempotency keys for critical create operations.
- Unique database constraints.
- Order status validation.
- Database transaction locking.
- Frontend submission button disabling.

For operations using idempotency keys:

- Scope keys to the appropriate operation and caller.
- Store keys with request fingerprints and operation results.
- Return the existing result for an identical completed request.
- Reject reuse of a key with different request data.
- Coordinate idempotency records with business transactions.

Frontend button disabling alone is not sufficient for duplicate prevention.

## 23. Database Connection Management

The application will use SQLAlchemy connection pooling.

Proposed configuration:

- MySQL database driver: PyMySQL.
- Connection health checking.
- Configurable connection pool size.
- Configurable connection timeout.
- Request-scoped database sessions.

Connection pool settings will be finalized after local verification and performance testing.

Database credentials must be loaded from environment configuration.

## 24. Security System Design

### 24.1 Authentication Security

- Argon2 password hashing.
- Signed JWT access tokens.
- Token expiration validation.
- Active account validation.
- Generic invalid-credential responses.

### 24.2 Authorization Security

- Backend role-based authorization.
- Explicit permission checks.
- Resource access validation.
- Restricted administrator operations.

### 24.3 API Security

- Request schema validation.
- Restricted CORS configuration.
- Safe error responses.
- Appropriate request size limits.
- Login rate limiting before production.

### 24.4 Frontend Security

- Safe DOM rendering.
- Avoid unsafe HTML insertion.
- Handle expired authentication.
- Do not expose backend secrets.
- Do not treat hidden buttons as authorization.

### 24.5 Database Security

- Dedicated application database user.
- Least-privilege database permissions.
- Separate migration privileges where practical.
- Parameterized queries.
- Restricted database network access.
- Regular backups.

### 24.6 Production Security

- HTTPS.
- Secure secret management.
- Appropriate production session management.
- Security monitoring.
- Dependency vulnerability review.

## 25. Error Handling and Failure Recovery

| Failure | Expected System Behavior |
|---|---|
| Invalid input | Return validation error |
| Invalid token | Reject unauthorized request |
| Insufficient permissions | Return forbidden response |
| Duplicate SKU | Return conflict response |
| Insufficient stock | Reject complete operation |
| Database transaction failure | Roll back related changes |
| Database unavailable | Return safe service error |
| Duplicate request | Return existing result or conflict |
| Network interruption | Allow safe recovery or retry |

Internal stack traces and database credentials must not be exposed to users.

## 26. Dashboard and Reporting System

Dashboard and report endpoints must retrieve actual database records.

### 26.1 Dashboard Data

- Product count (active).
- Category, Supplier, Customer, and Warehouse counts (active).
- Pending Purchase Order & Pending Sales Order counts.
- Low-stock product alerts.
- Sales, Purchase, Invoiced, and Payment totals & Outstanding balance.
- Recent stock movement transactions and 6-month sales/purchase trends.

### 26.2 Reporting Strategy

- Use SQL aggregation.
- Use validated date filters.
- Apply pagination where appropriate.
- Use database indexes.
- Distinguish invoiced sales from collected payments.
- Exclude cancelled and draft orders from completed sales calculations.

Initial dashboard statistics will be calculated directly from MySQL.

Caching may be introduced only when justified by measured performance.

## 27. Notification System Design *(Deferred / Not Implemented)*

The initial notification system will use MySQL-backed application notifications.

Notification events may include:

- Low-stock conditions.
- Purchase order receiving updates.
- Sales order confirmation.
- Sales order dispatch.
- Pending payments.

Notifications must be accessible only to authorized recipients.

Notification creation must not cause inconsistent business transactions.

Repeated low-stock alerts should be deduplicated.

## 28. Logging and Audit Design

Application logs will record:

- Application startup.
- Request processing errors.
- Database connection errors.
- Authentication failures.
- Unexpected exceptions.

Audit logs will record:

- User identifier.
- Module name.
- Action.
- Affected record identifier.
- Timestamp.
- Appropriate non-sensitive change details.

Passwords, tokens, and database credentials must never be logged.

Critical audit records should be committed with their corresponding business transactions where required.

## 29. Performance and Scalability

### 29.1 Initial Performance Strategy

- Database indexing.
- Pagination.
- Efficient queries.
- Connection pooling.
- Short transactions.
- Avoid unnecessary API requests.
- Avoid repeated database queries.

### 29.2 Proposed Indexes

- users.email
- products.sku
- products.category_id
- inventory(product_id, warehouse_id)
- purchase_orders.order_number
- purchase_orders.status
- sales_orders.order_number
- sales_orders.status
- stock_movements(product_id, warehouse_id, created_at)
- invoices.invoice_number
- payments.invoice_id

Final indexes will be defined during database design and validated against query patterns.

### 29.3 Future Scalability

Potential enhancements include:

- Multiple FastAPI workers.
- Redis caching.
- Background task processing.
- Read replicas.
- Dedicated reporting infrastructure.

These components will not be introduced until required.

## 30. Deployment System Design

### 30.1 Local Development

```text
Browser
  |
Frontend HTTP Server
127.0.0.1:5500
  |
FastAPI Backend
127.0.0.1:8001
  |
MySQL Server
127.0.0.1:3306
  |
stockflow_v2_db
```

Ports are proposed and must be verified before startup.

### 30.2 Production Deployment

```text
Internet
  |
HTTPS Reverse Proxy
  |
  +-- Static Frontend
  |
  +-- FastAPI Application
          |
          +-- Private MySQL Database
```

Docker-based deployment will be implemented after core functionality is verified.

## 31. Backup and Recovery

The system must support:

- Regular database backups.
- Secure backup storage.
- Database restoration procedures.
- Migration version tracking.
- Recovery testing.

Development, testing, and production databases must remain separate.

Backup frequency and recovery objectives must be established before production deployment.

## 32. System Testing Strategy

Testing must include:

- Authentication tests.
- Authorization tests.
- CRUD operation tests.
- Database persistence tests.
- Frontend integration tests.
- Inventory calculation tests.
- Concurrent order confirmation tests.
- Duplicate transaction tests.
- Transaction rollback tests.
- Partial receiving tests.
- Partial dispatch tests.
- Stock transfer tests.
- Return validation tests.
- Payment concurrency tests.
- Dashboard accuracy tests.

Automated tests must use an isolated test database.

## 33. End-to-End Acceptance Scenario

1. Provision the initial administrator.
2. Log in successfully.
3. Create a category.
4. Create a supplier.
5. Create a customer.
6. Create a warehouse.
7. Create a product.
8. Create a purchase order for 100 units.
9. Approve the purchase order.
10. Receive 100 units.
11. Verify physical inventory is 100 units.
12. Create a draft sales order for 20 units.
13. Verify inventory remains unchanged.
14. Confirm the sales order.
15. Verify reserved stock is 20 units.
16. Verify available stock is 80 units.
17. Dispatch 20 units.
18. Verify physical stock is 80 units.
19. Verify reserved stock is zero.
20. Generate an invoice.
21. Record payment.
22. Verify outstanding balance.
23. Verify transaction history.
24. Verify dashboard statistics.
25. Refresh the application and confirm data persistence.

## 34. Architectural Decisions

| Decision | Selected Approach |
|---|---|
| Backend architecture | Modular Monolith |
| Frontend | Vanilla JavaScript |
| Database | MySQL InnoDB |
| ORM | SQLAlchemy |
| Authentication | JWT and Argon2 |
| Inventory consistency | Database transactions and locking |
| Duplicate prevention | Idempotency and unique constraints |
| Monetary calculations | Decimal |
| Stock quantities | Whole units |
| Payments | Manual recording |
| Deployment | Docker-based deployment later |
| Caching | Deferred until required |
| Background processing | Deferred until required |

## 35. Conclusion

StockFlow V2 will use a secure, modular, transaction-oriented system design.

The architecture will prioritize accurate inventory management, reliable database persistence, readable code, secure business workflows, and complete frontend-to-backend integration.

Every module will be implemented incrementally and verified before proceeding to dependent modules.