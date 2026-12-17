# Software Requirements Specification (SRS)

## StockFlow V2 – Inventory & Order Management System

**Document Version:** 1.1 (Synchronized with Implemented V2 Core)  
**Project Name:** StockFlow V2  
**Document Status:** Synchronized Baseline  
**Application Type:** Full Stack Web Application  
**Architecture:** Modular Monolith

---

## 1. Introduction

### 1.1 Purpose

The purpose of StockFlow V2 is to provide a centralized inventory and order management system that enables businesses to manage products, suppliers, customers, warehouses, purchase orders, sales orders, inventory movements, billing, payments, and reports.

### 1.2 Project Scope

The **implemented V2 core** supports (13 modules):

- User authentication, password change with immediate JWT revocation (`token_version`), and RBAC authorization
- User & role administration (`ADMIN`)
- Category, supplier, customer, warehouse, and product management
- Inventory tracking (`physical`, `reserved`, `available`)
- Purchase order management & Stock In receiving (with `Idempotency-Key`)
- Sales order management, reservation, cancellation & Stock Out dispatch (with `Idempotency-Key`)
- Billing and manual payment management (with `Idempotency-Key`)
- Role-gated operational Dashboard and 6 filterable CSV-exportable Reports

**Deferred / Planned for Future Releases (Not Implemented in Current Source Code):**

- Warehouse stock transfers (`FR-13`)
- Purchase and sales returns (`FR-14`)
- Standalone global `/search` module (`FR-16` — module-level search/filters are implemented directly on resource endpoints)
- Standalone `/history` module (`FR-17` — stock movements are exposed via `/reports/stock-movements`)
- Notifications (`FR-20`)
- Audit logging module (`FR-21`)
- Docker container deployment (`Docker`) and GitHub remote hosting (pending repository initialization)

### 1.3 Target Users

- Retail business owners
- Wholesalers
- Distributors
- Inventory managers
- Sales employees
- Warehouse employees

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python FastAPI |
| Database | MySQL |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Authentication | JWT |
| Password Hashing | Argon2 |
| Database Migrations | Alembic |
| API Documentation | Swagger UI |
| Testing | Pytest |
| Version Control | Git and GitHub |
| Deployment | Docker |

## 3. User Roles

### 3.1 Administrator

- Manage users and permissions.
- Manage all application modules.
- View business reports.
- Monitor audit logs.
- Manage application settings.

### 3.2 Manager

- Manage products and categories.
- Manage suppliers and customers.
- Manage warehouses.
- Create and approve purchase and sales orders.
- Monitor inventory.
- View reports.

### 3.3 Sales Staff

- View active categories, products (excluding `purchase_price`), inventory, and warehouses.
- Create, read, and update customer information (`activate`/`deactivate` remain `ADMIN`/`MANAGER` only).
- Create, edit, confirm, cancel, and read sales orders.
- View invoices, payment balances, payments, and sales/payment/outstanding/inventory/stock-movement reports. Invoice generation and payment recording are restricted to `ADMIN` and `MANAGER`.

### 3.4 Warehouse Staff

- View active categories, products (excluding `purchase_price`), inventory, and warehouses.
- View purchase orders and execute Stock In and Stock Out (`Idempotency-Key` required).
- View operational dashboard summaries, inventory reports, and stock movement reports (`Suppliers` and `Customers` endpoints are restricted from `WAREHOUSE_STAFF`).
- *(Deferred)* Inter-warehouse stock transfers are planned for a future release.

Public registration must not allow users to assign themselves privileged roles. Privileged accounts must be provisioned through an authorized process.

## 4. Functional Requirements

### FR-01: Authentication

- User registration.
- User login.
- User logout.
- Secure password hashing.
- JWT token generation and validation.
- Current user identification.
- Protected API endpoints.
- Role-based authorization.

### FR-02: User Management

- View users.
- Update user profiles.
- Assign authorized roles.
- Activate and deactivate users.
- Manage user permissions.

### FR-03: Category Management

- Create categories.
- Retrieve categories.
- Update categories.
- Delete or deactivate categories when permitted.
- Prevent duplicate category names within the business.

### FR-04: Supplier Management

- Create supplier records.
- View supplier information.
- Update supplier details.
- Deactivate suppliers.
- Search suppliers.

### FR-05: Customer Management

- Create customer records.
- View customer information.
- Update customer details.
- Deactivate customers.
- Search customers.
- View customer order history.

### FR-06: Warehouse Management

- Create warehouses.
- Update warehouse details.
- View warehouse information.
- Activate and deactivate warehouses.
- View warehouse-specific inventory.

### FR-07: Product Management

- Create products.
- Generate or assign unique SKU values.
- Assign product categories.
- Associate suppliers with products.
- Maintain purchase and selling prices.
- Update product details.
- Deactivate products.
- Search and filter products.
- Define low-stock thresholds.

### FR-08: Inventory Management

- Track physical stock.
- Track reserved stock.
- Calculate available stock.
- Maintain warehouse-specific quantities.
- Prevent negative inventory.
- Record authorized inventory adjustments.
- Identify low-stock products.

### FR-09: Purchase Order Management

- Create purchase orders.
- Select suppliers.
- Select products and quantities.
- Calculate purchase order totals.
- Manage purchase order statuses.
- View purchase order details.
- Cancel eligible purchase orders.
- Track partial and complete receipts.

### FR-10: Stock In

- Receive products against purchase orders.
- Validate received quantities.
- Update warehouse inventory.
- Record stock movement transactions.
- Update purchase order receiving status.
- Prevent duplicate receiving operations.

### FR-11: Sales Order Management

- Create new sales orders.
- Select customers.
- Select products and quantities.
- Validate product availability.
- Calculate order totals.
- Reserve inventory when orders are confirmed.
- View and manage sales orders.
- Cancel eligible sales orders.
- Release reserved inventory upon cancellation.

### FR-12: Stock Out

- Dispatch products against confirmed sales orders.
- Validate dispatch quantities.
- Reduce physical and reserved inventory.
- Update sales order status.
- Record stock movement transactions.
- Prevent duplicate dispatch operations.

### FR-13: Stock Transfer

- Select source and destination warehouses.
- Select products and transfer quantities.
- Validate available source inventory.
- Update source warehouse inventory.
- Update destination warehouse inventory.
- Record transfer transactions.
- Prevent invalid or duplicate transfers.

### FR-14: Returns Management

- Process eligible sales returns.
- Process eligible purchase returns.
- Validate return quantities against original transactions.
- Update inventory according to return conditions.
- Maintain return history.
- Prevent duplicate returns.

### FR-15: Billing and Payments

- Generate sales invoices.
- Maintain invoice line items.
- Record payments.
- Support partial payments.
- Calculate outstanding balances.
- Maintain payment history.
- Prevent unauthorized financial adjustments.

Initial implementation will record payments without integrating a live payment gateway.

### FR-16: Search and Filters

- Search products by name and SKU.
- Search customers and suppliers.
- Filter orders by status and date.
- Filter inventory by warehouse.
- Support sorting and pagination.

### FR-17: Transaction History

- View stock receiving history.
- View stock dispatch history.
- View stock transfer history.
- View inventory adjustment history.
- Filter transactions by product, warehouse, type, and date.

### FR-18: Dashboard

Display actual database-driven information:

- Total active products.
- Total customers.
- Total suppliers.
- Total warehouses.
- Total purchase orders.
- Total sales orders.
- Pending orders.
- Low-stock products.
- Sales revenue.
- Recent transactions.

### FR-19: Reports

- Daily sales reports.
- Monthly sales reports.
- Purchase reports.
- Inventory reports.
- Warehouse-wise stock reports.
- Low-stock reports.
- Outstanding payment reports.

### FR-20: Notifications

- Low-stock alerts.
- Purchase order updates.
- Sales order updates.
- Pending payment alerts.

Initial notifications will be displayed inside the application.

### FR-21: Audit Logs

- Record important user actions.
- Record the affected module and record identifier.
- Record action timestamps.
- Track important business record changes.
- Restrict audit log access to authorized users.

## 5. Business Rules

### BR-01: Inventory Calculation

Physical stock represents the quantity currently held in a warehouse.

Available stock = Physical stock - Reserved stock.

Physical stock and reserved stock must never be negative.

Reserved stock must not exceed physical stock.

### BR-02: Purchase Orders

Creating a purchase order must not increase physical inventory.

Inventory increases only when products are successfully received.

Received quantities must not exceed the remaining approved purchase quantity.

### BR-03: Sales Orders

Creating a draft sales order must not deduct physical inventory.

Confirming a sales order must validate and reserve available stock.

Dispatching a confirmed sales order must reduce physical stock and the corresponding reserved stock.

### BR-04: Order Cancellation

Cancelling an eligible confirmed sales order must release its remaining reserved stock.

Dispatched quantities must be handled through the appropriate return workflow rather than simple cancellation.

### BR-05: Stock Transfers

Source and destination warehouses must be different.

The source warehouse must have sufficient available stock.

The initial implementation will perform immediate warehouse transfers within a single database transaction.

### BR-06: Product Pricing

Purchase and selling prices must be non-negative.

The backend must validate all financial calculations.

Monetary values must use decimal-based storage and calculations.

### BR-07: Unique Identifiers

Product SKU values, purchase order numbers, sales order numbers, and invoice numbers must be unique within the business.

### BR-08: Database Transactions

Related inventory and order updates must execute atomically.

Failed operations must roll back all related changes.

Concurrent operations must not cause overselling or duplicate stock movements.

### BR-09: Data Integrity

Records referenced by historical transactions must not be deleted in a way that breaks transaction history.

Use deactivation or restricted deletion where appropriate.

### BR-10: Frontend Data Integrity

The frontend must retrieve business data from backend APIs.

Business records must not be stored exclusively in JavaScript arrays or browser storage.

Opening a page must not automatically create unrelated business records.

## 6. Non-Functional Requirements

### 6.1 Security

- Secure password hashing.
- JWT-based authentication.
- Backend role-based authorization.
- Input validation.
- Protection against SQL injection.
- Protection against cross-site scripting.
- Secure environment configuration.
- Restricted access to sensitive information.
- HTTPS in production.

### 6.2 Performance

- Database indexing.
- Pagination for large datasets.
- Efficient SQL queries.
- Optimized dashboard aggregations.

### 6.3 Reliability

- Database transaction management.
- Proper commit and rollback handling.
- Consistent error responses.
- Prevention of duplicate transactions.
- Database backup and recovery procedures.

### 6.4 Maintainability

- Module-wise frontend and backend architecture.
- Separate HTML, CSS, and JavaScript files.
- Separate routers, schemas, and services.
- Separate SQLAlchemy models.
- Meaningful code comments.
- Consistent naming conventions.
- Clear documentation.

### 6.5 Usability

- Simple and responsive user interface.
- Clear navigation.
- Form validation.
- Loading indicators.
- Success and error messages.
- Confirmation for destructive operations.

### 6.6 Scalability

- Modular application architecture.
- Reusable database and authentication utilities.
- Support for future feature expansion.

## 7. External Interface Requirements

### 7.1 Frontend Interface

The application will provide browser-based pages using HTML, CSS, and JavaScript.

Each business module will maintain its own frontend files.

### 7.2 Backend Interface

The backend will expose REST APIs using FastAPI.

HTTP methods:

- GET: Retrieve data.
- POST: Create records or execute appropriate business actions.
- PUT: Replace existing records.
- PATCH: Partially update records.
- DELETE: Delete eligible records.

### 7.3 Database Interface

The application will use MySQL through SQLAlchemy.

Database Name: stockflow_v2_db

### 7.4 API Documentation

FastAPI Swagger UI will provide interactive API documentation and testing.

## 8. Application Constraints

- Frontend and backend must remain separate.
- Unrelated JavaScript module logic must not be merged into a single file.
- Backend business logic must not be concentrated in main.py.
- All business records must be persisted in MySQL.
- Secrets must not be committed to Git.
- The existing StockFlow application and database must remain unaffected.
- Each module must be implemented and verified before proceeding to dependent modules.

## 9. Testing Requirements

Every applicable module must undergo:

- Unit testing.
- API testing.
- Frontend functionality testing.
- Authentication testing.
- Authorization testing.
- Input validation testing.
- Database persistence testing.
- Negative testing.
- Integration testing.
- End-to-end testing.

## 10. Acceptance Criteria

The application will be considered complete when:

- Authentication and authorization work correctly.
- All planned modules satisfy their approved requirements.
- Frontend pages communicate with the correct backend APIs.
- Business records persist in MySQL.
- Inventory calculations are accurate.
- Purchase and sales workflows are consistent.
- Unauthorized requests are rejected.
- Dashboard and reports use actual database records.
- Required tests pass.
- Project documentation reflects the actual implementation.

## 11. Assumptions and Initial Scope

- The initial application supports one business with multiple warehouses.
- INR is the default currency.
- Product quantities are initially represented as whole units.
- Payments are recorded manually in the initial version.
- Notifications are initially application-based.
- Advanced accounting, tax compliance, and live payment integrations are outside the initial scope.

## 12. Future Enhancements

- Barcode scanning.
- QR code generation.
- Email notifications.
- Online payment gateway integration.
- Multi-business support.
- Advanced demand forecasting.
- AI-based inventory recommendations.
- Mobile application integration.

## 13. Conclusion

StockFlow V2 will provide a secure, modular, maintainable, and integrated inventory and order management application.

Development will follow a step-by-step approach, with each module independently implemented, tested, documented, and integrated with the remaining application modules.