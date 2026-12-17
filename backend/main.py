# ==========================================
# 1. IMPORT FASTAPI COMPONENTS
# ==========================================

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    status
)

from fastapi.middleware.cors import CORSMiddleware

from fastapi.exceptions import RequestValidationError

from fastapi.responses import JSONResponse

# Import Category Management Router

from categories.router import router as categories_router


# Import User Management routers

from users.router import router as users_router

from users.router import roles_router

# Import Supplier Management Router

from suppliers.router import router as suppliers_router


# Import Customer Management Router

from customers.router import router as customers_router

# Import Warehouse Management Router

from warehouses.router import router as warehouses_router
# Import Product Management Router

from products.router import router as products_router

# Import Inventory Management Router

from inventory.router import router as inventory_router

# Purchase Order Router

from purchase_orders.router import router as purchase_order_router

# Stock In Router

from stock_in.router import router as stock_in_router

# Sales Order Router
from sales_orders.router import router as sales_order_router

# Stock Out Router
from stock_out.router import router as stock_out_router
# Billing Router
from billing.router import router as billing_router

# Payments Router
from payments.router import router as payments_router

# Dashboard Router

from dashboard.router import router as dashboard_router

# Reports Router

from reports.router import router as reports_router

# ==========================================
# 2. IMPORT SQLALCHEMY COMPONENTS
# ==========================================

from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError


# ==========================================
# 3. IMPORT CORE CONFIGURATION
# ==========================================

from core.config import settings

from core.database import get_db


# ==========================================
# 4. IMPORT AUTHENTICATION ROUTER
# ==========================================

from authentication.router import (
    router as authentication_router
)



# ==========================================
# 5. INITIALIZE FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title=f"{settings.app_name} API",
    description=(
        "Inventory and Stock Management System Backend APIs"
    ),
    version=settings.app_version,
    debug=settings.debug
)


# ==========================================
# 6. CONFIGURE CORS MIDDLEWARE
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_origin
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==========================================
# 7. SECURE REQUEST VALIDATION ERRORS
# ==========================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):

    # Create safe validation error response
    safe_errors = []

    # Process individual validation errors
    for error in exc.errors():

        # Do not return raw request values
        # Passwords and other sensitive inputs
        # must not appear in error responses
        safe_errors.append({
            "type": error.get(
                "type",
                "validation_error"
            ),
            "loc": [
                part if isinstance(part, int)
                else "body" if part == "body"
                else "field"
                for part in error.get("loc", [])
            ],
            "msg": "Invalid request value"
        })

    # Return HTTP 422 validation response
    return JSONResponse(
        status_code=422,
        content={
            "detail": safe_errors
        }
    )


# ==========================================
# 8. CONNECT AUTHENTICATION ROUTER
# ==========================================

app.include_router(
    authentication_router
)


# Connect User Management Router

app.include_router(users_router)


# Connect Roles Router

app.include_router(roles_router)

# Connect Category Management Router

app.include_router(categories_router)

# Connect Supplier Management Router

app.include_router(suppliers_router)

# Connect Customer Management Router

app.include_router(customers_router)

# Connect Warehouse Management Router

app.include_router(warehouses_router)

# Connect Product Management Router

app.include_router(products_router)

# Connect Inventory Management Router

app.include_router(inventory_router)

# Connect Purchase Order Router

app.include_router(purchase_order_router)

# Connect Stock In Router

app.include_router(stock_in_router)

# Connect Sales Order Router
app.include_router(sales_order_router)

# Connect Stock Out Router
app.include_router(stock_out_router)

# Connect Billing Router
app.include_router(billing_router)

# Connect Payments Router
app.include_router(payments_router)
# Connect Dashboard Router

app.include_router(dashboard_router)

# Connect Reports Router

app.include_router(reports_router)


# ==========================================
# 9. ROOT API ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {
        "application": settings.app_name,
        "message": (
            f"Welcome to {settings.app_name} API"
        ),
        "version": settings.app_version,
        "status": "running"
    }


# ==========================================
# 10. APPLICATION HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "StockFlow Backend"
    }


# ==========================================
# 11. DATABASE READINESS CHECK
# ==========================================

@app.get("/health/ready")
def readiness_check(
    db: Session = Depends(get_db)
):

    try:

        # Execute database connectivity query
        result = db.execute(
            text("SELECT 1")
        )

        # Verify database response
        if result.scalar_one() != 1:

            raise HTTPException(
                status_code=(
                    status.HTTP_503_SERVICE_UNAVAILABLE
                ),
                detail="Database unavailable"
            )

    except SQLAlchemyError:

        # Do not expose database error details
        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail="Database unavailable"
        ) from None

    # Return successful readiness response
    return {
        "status": "ready",
        "database": "connected"
    }
