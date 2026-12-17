# High-Level Design (HLD)

## StockFlow V2 – Inventory & Order Management System

**Document Version:** 1.1 (Synchronized with Implemented V2 Core)  
**Project Name:** StockFlow V2  
**Document Status:** Synchronized Baseline  
**Architecture:** Three-Tier Architecture with Modular Monolith Backend (13 Active Modules; 20 App Tables)  
**Reference Document:** SRS.md

---

## 1. Introduction

### 1.1 Purpose

This document defines the high-level architecture, major application components, module responsibilities, communication mechanisms, database architecture, security architecture, and deployment strategy of StockFlow V2.

### 1.2 Scope

StockFlow V2 is a full-stack inventory and order management application designed to manage products, categories, suppliers, customers, warehouses, inventory, purchase orders, sales orders, stock movements, billing, payments, reports, and notifications.

### 1.3 Design Objectives

- Maintain a clean and modular architecture.
- Separate frontend and backend responsibilities.
- Maintain independent module-specific JavaScript files.
- Implement secure authentication and authorization.
- Maintain accurate inventory and order transactions.
- Ensure reliable MySQL database persistence.
- Support maintainability, testing, and future expansion.
- Provide understandable file-to-file execution flows.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, Vanilla JavaScript |
| Backend | Python FastAPI |
| Database | MySQL |
| ORM | SQLAlchemy |
| Data Validation | Pydantic |
| Authentication | JWT |
| Password Hashing | Argon2 |
| Database Migrations | Alembic |
| API Documentation | Swagger UI |
| Testing | Pytest |
| Version Control | Git (local `.gitignore` configured; repository init pending) |
| Deployment | Local Uvicorn + Python static server (Docker planned/deferred) |

## 3. System Architecture

StockFlow V2 will follow a three-tier architecture with a modular monolith backend.

```text
+--------------------------------------+
|          PRESENTATION LAYER          |
|                                      |
|       HTML + CSS + JavaScript        |
|       Module-specific UI Pages       |
+------------------+-------------------+
                   |
            HTTP / REST API
             JSON Requests
             JSON Responses
                   |
+------------------v-------------------+
|          APPLICATION LAYER           |
|                                      |
|              FastAPI                 |
|                                      |
|   Routers                            |
|   Schemas                            |
|   Authentication Dependencies        |
|   Services                           |
|   SQLAlchemy Models                  |
|   Database Session Management        |
+------------------+-------------------+
                   |
             SQLAlchemy ORM
                   |
+------------------v-------------------+
|              DATA LAYER              |
|                                      |
|                MySQL                 |
|           stockflow_v2_db            |
+--------------------------------------+
```

### 3.1 Presentation Layer

Responsibilities:

- Display application pages.
- Collect user input.
- Perform basic client-side validation.
- Handle form submissions.
- Send HTTP requests to backend APIs.
- Manage frontend authentication state.
- Display API responses.
- Display loading, success, and error messages.
- Retrieve updated data from backend APIs.

Each module will maintain its own HTML, CSS, and JavaScript files.

### 3.2 Application Layer

Responsibilities:

- Receive and process HTTP requests.
- Validate incoming request data.
- Authenticate users.
- Enforce role-based permissions.
- Execute business logic.
- Manage database transactions.
- Retrieve and persist business records.
- Return structured API responses.

### 3.3 Data Layer

Responsibilities:

- Store application records.
- Maintain primary and foreign key relationships.
- Enforce database constraints.
- Support transactions.
- Maintain data integrity.
- Support efficient data retrieval through indexing.

## 4. Architecture Pattern

### 4.1 Modular Monolith

The backend will run as a single FastAPI application containing multiple independent business modules.

Each module will have clearly defined responsibilities and interfaces.

The initial implementation will not use microservices.

### 4.2 Advantages

- Simple local development.
- Easier debugging.
- Centralized authentication.
- Straightforward database transactions.
- Reduced infrastructure complexity.
- Clear module boundaries.
- Easier integration testing.

## 5. Frontend Architecture

### 5.1 Frontend Components

Each applicable module will contain:

```text
module_name/
├── module_name.html
├── css/
│   └── module_name.css
└── js/
    └── module_name.js
```

### 5.2 Frontend Responsibilities

HTML:

- Define page structure.
- Create forms, tables, buttons, and navigation.

CSS:

- Define page layout.
- Maintain responsive styling.
- Display visual states and messages.

JavaScript:

- Access HTML elements.
- Register event listeners.
- Collect and validate form values.
- Prepare API request payloads.
- Send requests using fetch().
- Handle API responses.
- Render database-driven records.
- Update the user interface.

### 5.3 Shared Frontend Utilities

Shared files may contain:

- API base URL configuration.
- Authentication utilities.
- Common request headers.
- Reusable navigation or UI utilities.

Module-specific business logic must remain inside the corresponding module JavaScript file.

Unrelated module functionality must not be merged into a single JavaScript file.

### 5.4 Frontend Data Management

- Business data must be retrieved from backend APIs.
- Business records must not be maintained exclusively in browser storage.
- Page initialization must not automatically create unrelated records.
- Create operations must follow intentional user actions.
- Successful API operations must update the displayed data.
- Frontend calculations are for presentation and must be validated by the backend.

## 6. Backend Architecture

### 6.1 Backend Module Structure

```text
module_name/
├── __init__.py
├── router.py
├── schemas.py
└── service.py
```

Database models will be maintained separately in the models directory.

### 6.2 Application Entry Point

File: backend/main.py

Responsibilities:

- Initialize the FastAPI application.
- Configure application middleware.
- Register module routers.
- Configure application lifecycle.
- Provide application health endpoints.

### 6.3 Router Layer

File: router.py

Responsibilities:

- Define API endpoints.
- Receive HTTP requests.
- Declare request and response schemas.
- Obtain database sessions.
- Enforce authentication and authorization.
- Call service functions.
- Return appropriate HTTP responses.

### 6.4 Schema Layer

File: schemas.py

Responsibilities:

- Define request models.
- Define response models.
- Validate input data.
- Define create and update schemas.
- Control API serialization.

### 6.5 Service Layer

File: service.py

Responsibilities:

- Implement business logic.
- Execute database operations.
- Validate business rules.
- Coordinate dependent modules.
- Manage business transactions.
- Handle expected business errors.

### 6.6 Model Layer

Directory: backend/models/

Responsibilities:

- Define SQLAlchemy ORM models.
- Map Python classes to MySQL tables.
- Define columns and data types.
- Define primary and foreign keys.
- Define relationships and constraints.

### 6.7 Core Layer

Directory: backend/core/

Expected files:

- config.py
- database.py

Responsibilities:

- Load environment configuration.
- Configure the database engine.
- Configure database sessions.
- Provide database session dependencies.
- Maintain centralized application settings.

## 7. Application Modules

| Module ID | Module | Responsibility |
|---|---|---|
| M01 | Authentication | Registration, login, logout, token validation |
| M02 | Users | User profiles, roles and permissions |
| M03 | Categories | Product category management |
| M04 | Suppliers | Supplier information management |
| M05 | Customers | Customer information management |
| M06 | Warehouses | Warehouse management |
| M07 | Products | Product details, SKU and pricing |
| M08 | Inventory | Physical, reserved and available stock |
| M09 | Purchase Orders | Supplier purchase order management |
| M10 | Stock In | Product receiving |
| M11 | Sales Orders | Customer order management |
| M12 | Stock Out | Product dispatch |
| M13 | Stock Transfers | Warehouse stock transfers |
| M14 | Returns | Purchase and sales returns |
| M15 | Billing and Payments | Invoices and payment records |
| M16 | Search and Filters | Record searching and filtering |
| M17 | History | Stock movement and transaction history |
| M18 | Dashboard | Business statistics |
| M19 | Reports | Business and inventory reports |
| M20 | Notifications | Application alerts |
| M21 | Audit Logs | Important user activities |

## 8. Module Dependency Design

### 8.1 Authentication Dependencies

Authentication and authorization will be used by all protected modules.

### 8.2 Product Dependencies

Product Management depends on:

- Categories.
- Suppliers, where applicable.

### 8.3 Inventory Dependencies

Inventory Management depends on:

- Products.
- Warehouses.

### 8.4 Purchase Order Dependencies

Purchase Orders depend on:

- Suppliers.
- Products.
- Warehouses.

Stock In depends on:

- Purchase Orders.
- Inventory.
- Products.
- Warehouses.

### 8.5 Sales Order Dependencies

Sales Orders depend on:

- Customers.
- Products.
- Warehouses.
- Inventory.

Stock Out depends on:

- Confirmed Sales Orders.
- Inventory.
- Products.
- Warehouses.

### 8.6 Additional Dependencies

Stock Transfers depend on Inventory and Warehouses.

Returns depend on original purchase or sales transactions.

Billing depends on eligible Sales Orders.

Payments depend on Invoices.

Dashboard and Reports retrieve information from relevant business modules.

Audit Logs record important authenticated business actions.

Shared business operations must use explicit service interfaces rather than duplicated inventory logic.

## 9. High-Level Database Design

Database Name: stockflow_v2_db

### 9.1 Proposed Database Tables

| Table | Responsibility |
|---|---|
| users | User accounts |
| roles | Application roles |
| categories | Product categories |
| suppliers | Supplier information |
| customers | Customer information |
| warehouses | Warehouse information |
| products | Product information |
| inventory | Warehouse-specific product quantities |
| purchase_orders | Purchase order headers |
| purchase_order_items | Purchase order line items |
| stock_receipts | Product receiving transactions |
| stock_receipt_items | Received product quantities |
| sales_orders | Sales order headers |
| sales_order_items | Sales order line items |
| stock_dispatches | Product dispatch transactions |
| stock_dispatch_items | Dispatched product quantities |
| stock_movements | Inventory movement history |
| stock_transfers | Warehouse transfer headers |
| stock_transfer_items | Warehouse transfer line items |
| returns | Purchase and sales return headers |
| return_items | Returned product quantities |
| invoices | Sales invoices |
| invoice_items | Invoice line items |
| payments | Payment transactions |
| notifications | Application notifications |
| audit_logs | Important application activities |

The final table structures, column definitions, constraints, and relationships will be established during Database Design and LLD.

### 9.2 Database Design Principles

- Use primary keys for record identification.
- Use foreign keys for relationships.
- Maintain unique SKU and order identifiers.
- Use DECIMAL for monetary values.
- Use integer quantities for the initial scope.
- Maintain unique product and warehouse inventory combinations.
- Use database transactions for related business operations.
- Maintain historical records.
- Use appropriate indexes.
- Manage schema changes through Alembic migrations.

## 10. API Architecture

The backend will expose REST APIs.

### 10.1 HTTP Methods

| Method | Purpose |
|---|---|
| GET | Retrieve records |
| POST | Create records or execute business actions |
| PUT | Fully update existing records |
| PATCH | Partially update records or change status |
| DELETE | Delete eligible records |

### 10.2 Proposed API Groups

```text
/auth
/users
/categories
/suppliers
/customers
/warehouses
/products
/inventory
/purchase-orders
/stock-in
/sales-orders
/stock-out
/stock-transfers
/returns
/invoices
/payments
/search
/history
/dashboard
/reports
/notifications
/audit-logs
```

### 10.3 HTTP Response Status Codes

| Status Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 204 | Successful request without response body |
| 400 | Invalid business request |
| 401 | Missing or invalid authentication |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 409 | Resource or business state conflict |
| 422 | Request validation error |
| 500 | Internal server error |

The detailed endpoint contracts will be defined during API Design.

## 11. Authentication Architecture

### 11.1 Registration Flow

```text
Registration Form
       |
       v
register.js
       |
       v
POST /auth/register
       |
       v
Authentication Router
       |
       v
Request Schema Validation
       |
       v
Authentication Service
       |
       v
Password Hashing
       |
       v
SQLAlchemy User Model
       |
       v
MySQL Users Table
       |
       v
Registration Response
```

Public registration must not allow self-assignment of privileged roles.

The first administrator will be provisioned through a controlled setup process.

### 11.2 Login Flow

```text
Login Form
       |
       v
login.js
       |
       v
POST /auth/login
       |
       v
Authentication Router
       |
       v
Authentication Service
       |
       v
Retrieve User from MySQL
       |
       v
Verify Hashed Password
       |
       v
Generate JWT Access Token
       |
       v
Return Authentication Response
       |
       v
Redirect to Dashboard
```

### 11.3 Protected API Flow

- The frontend sends the access token in the Authorization header.
- The backend validates the token.
- The backend identifies the current user.
- The backend verifies account status.
- The backend verifies required permissions.
- The requested business operation is executed only when authorized.

### 11.4 Token Management

The initial development version may use short-lived access tokens stored in sessionStorage.

The frontend must handle token expiration and unauthorized responses.

Client-side logout removes the stored token.

Production token storage, revocation, and session security will be reviewed before deployment.

## 12. Business Workflow Architecture

### 12.1 Purchase Order Workflow

```text
Supplier Selection
       |
Product Selection
       |
Purchase Order Creation
       |
Purchase Order Approval
       |
Product Receiving
       |
Inventory Increase
       |
Stock Movement Record
       |
Purchase Order Status Update
```

Purchase order creation must not increase inventory.

Inventory increases only after a successful receiving operation.

Partial receiving must be supported.

### 12.2 Sales Order Workflow

```text
Customer Selection
       |
Product Selection
       |
Draft Sales Order
       |
Available Stock Validation
       |
Order Confirmation
       |
Inventory Reservation
       |
Product Dispatch
       |
Physical and Reserved Stock Reduction
       |
Stock Movement Record
       |
Invoice and Payment Management
```

Draft orders must not deduct physical stock.

Confirmation must reserve sufficient available stock.

Dispatch must reduce physical stock and the corresponding reserved stock.

### 12.3 Stock Transfer Workflow

```text
Select Source Warehouse
       |
Select Destination Warehouse
       |
Select Product and Quantity
       |
Validate Available Stock
       |
Reduce Source Inventory
       |
Increase Destination Inventory
       |
Record Stock Movements
       |
Commit Transaction
```

Initial stock transfers will be immediate and atomic.

### 12.4 Returns Workflow

Returns must reference eligible original transactions.

Return quantities must be validated against received or dispatched quantities.

Inventory adjustments must depend on the return type and product condition.

## 13. Inventory Architecture

### 13.1 Inventory Quantities

Physical Stock:

Quantity physically held in a warehouse.

Reserved Stock:

Quantity allocated to confirmed sales orders but not yet dispatched.

Available Stock:

Physical Stock minus Reserved Stock.

### 13.2 Inventory Rules

- Physical stock must not be negative.
- Reserved stock must not be negative.
- Reserved stock must not exceed physical stock.
- Available stock must not be negative.
- Stock movements must be traceable.
- Inventory changes must be performed through authorized business operations.
- The frontend must not directly modify inventory quantities without backend validation.

### 13.3 Inventory Transaction Management

Related operations must execute within a single database transaction.

For example, sales order dispatch must update:

- Inventory quantities.
- Dispatch records.
- Sales order item quantities.
- Sales order status.
- Stock movement records.

If any required operation fails, all related changes must roll back.

Concurrent inventory operations must use appropriate database locking or atomic updates to prevent overselling.

Duplicate receiving and dispatch requests must not create duplicate inventory movements.

## 14. Security Architecture

### 14.1 Authentication

- JWT-based authentication.
- Argon2 password hashing.
- Access token expiration.
- Current user validation.

### 14.2 Authorization

- Role-based access control.
- Backend permission enforcement.
- Protected API endpoints.
- Resource-level access checks where required.

### 14.3 Database Security

- Environment-based credentials.
- Parameterized database operations.
- Restricted database permissions.
- No plaintext password storage.
- No hardcoded secrets.

### 14.4 Frontend Security

- Input validation.
- Safe rendering of user-provided content.
- Appropriate token handling.
- Restricted CORS configuration.
- HTTPS in production.

### 14.5 Audit Security

Audit logs must not contain passwords, access tokens, database credentials, or unnecessary sensitive information.

## 15. Error Handling Architecture

The application will maintain consistent error handling.

Expected errors include:

- Invalid authentication.
- Insufficient permissions.
- Invalid request data.
- Duplicate records.
- Missing records.
- Insufficient stock.
- Invalid order status.
- Database transaction failures.

The backend will return appropriate HTTP status codes and understandable error messages.

The frontend will display meaningful errors without exposing internal stack traces.

Unexpected server errors will be logged securely.

## 16. Dashboard and Reporting Architecture

Dashboard and report information must be generated from actual database records.

The backend will perform aggregation and filtering.

Expected statistics include:

- Active product count.
- Supplier and customer count.
- Warehouse count.
- Purchase order count.
- Sales order count.
- Low-stock products.
- Pending orders.
- Sales revenue.
- Outstanding payments.
- Recent stock movements.

Hardcoded business statistics must not be used.

## 17. Logging and Monitoring

The application will support:

- Application startup logs.
- API error logs.
- Database connection error logs.
- Authentication failure logs.
- Important business operation logs.
- Audit records.

Sensitive values must not be included in logs.

## 18. Deployment Architecture

### 18.1 Local Development

```text
Developer Machine
       |
       +-- Frontend HTTP Server
       |   Port: 5500
       |
       +-- FastAPI Backend
       |   Port: 8001
       |
       +-- MySQL Database
           Port: 3306
```

These are proposed local development ports.

Available ports must be verified during Project Setup.

### 18.2 Production Deployment

```text
User Browser
       |
      HTTPS
       |
Reverse Proxy
       |
       +-- Frontend Static Files
       |
       +-- FastAPI Application
                 |
                 v
           MySQL Database
```

Docker-based deployment will be introduced after the core application is verified.

Production configuration must include secure secrets, restricted network access, database backups, and HTTPS.

## 19. Testing Architecture

The application will support:

- Unit testing.
- Schema validation testing.
- Authentication testing.
- Authorization testing.
- API testing.
- Database integration testing.
- Frontend functionality testing.
- End-to-end testing.
- Regression testing.

Testing must verify actual database persistence.

Automated database tests must use an isolated test database.

Existing business data must not be modified by automated tests.

## 20. Current Project Structure

*(Matches actual implemented 13-module layout; deferred directories such as `stock_transfers/`, `returns/`, `search/`, `history/`, `notifications/`, `audit_logs/`, and `TEST_PLAN.md` are omitted until future implementation)*

```text
stockflow/
├── README.md
├── .gitignore
├── docs/
│   ├── SRS.md
│   ├── HLD.md
│   ├── LLD.md
│   ├── SYSTEM_DESIGN.md
│   ├── DATABASE_DESIGN.md
│   └── API_DESIGN.md
├── frontend/
│   ├── config.js
│   ├── authentication/ (login, register, change_password, session)
│   ├── users/
│   ├── categories/
│   ├── suppliers/
│   ├── customers/
│   ├── warehouses/
│   ├── products/
│   ├── inventory/
│   ├── purchase_orders/
│   ├── stock_in/
│   ├── sales_orders/ (sales_orders, new_order)
│   ├── stock_out/
│   ├── billing/ (billing, invoice_details, payments)
│   ├── dashboard/
│   └── reports/
└── backend/
    ├── core/ (config.py, database.py)
    ├── authentication/
    ├── users/
    ├── categories/
    ├── suppliers/
    ├── customers/
    ├── warehouses/
    ├── products/
    ├── inventory/
    ├── purchase_orders/
    ├── stock_in/
    ├── sales_orders/
    ├── stock_out/
    ├── billing/
    ├── payments/
    ├── dashboard/
    ├── reports/
    ├── models/ (20 SQLAlchemy models)
    ├── migrations/ (head: c4e8f1a29b10)
    ├── scripts/ (bootstrap_admin.py)
    ├── tests/
    ├── main.py
    ├── pytest.ini
    ├── alembic.ini
    ├── requirements.txt
    ├── .env.example
    └── .env (excluded from Git)
```

## 21. Development Strategy

The application will be developed module by module.

For each module:

1. Define module requirements.
2. Design database tables.
3. Define API contracts.
4. Implement database models.
5. Implement schemas.
6. Implement services.
7. Implement routers.
8. Register routers.
9. Test backend APIs.
10. Verify database persistence.
11. Implement frontend HTML.
12. Implement frontend CSS.
13. Implement frontend JavaScript.
14. Integrate frontend and backend.
15. Perform positive and negative testing.
16. Explain complete file-to-file execution flow.
17. Verify module completion.

Dependent modules will be implemented only after their prerequisites are verified.

## 22. Architectural Assumptions

- The initial application supports a single business with multiple warehouses.
- The default currency is INR.
- Product quantities use whole units.
- Payments are recorded manually.
- Notifications are displayed inside the application.
- The backend uses a modular monolith architecture.
- Frontend and backend remain separate during development.
- Existing StockFlow application files and database records remain unaffected.

## 23. Conclusion

StockFlow V2 will use a modular, secure, maintainable, and database-driven architecture.

The High-Level Design establishes the overall application architecture and module boundaries.

Detailed class definitions, function responsibilities, validation rules, database schemas, API contracts, and implementation flows will be defined in subsequent design documents.