# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from fastapi import (
    APIRouter,
    Depends,
    Query
)

from sqlalchemy.orm import Session

from core.database import get_db

from models.user import User

from authentication.dependencies import require_roles

from dashboard.schemas import (
    DashboardSummaryResponse,
    LowStockResponse,
    RecentTransactionResponse,
    MonthlyTrendResponse
)

from dashboard.service import (
    get_dashboard_summary,
    get_low_stock_products,
    get_recent_transactions,
    get_sales_trend,
    get_purchase_trend
)


# ======================================
# 2. ROUTER CONFIGURATION
# ======================================

router = APIRouter(

    prefix="/dashboard",

    tags=["Dashboard"]

)


# ======================================
# 3. ROLE-BASED ACCESS
# ======================================

dashboard_access = require_roles(

    "ADMIN",

    "MANAGER",

    "SALES_STAFF",

    "WAREHOUSE_STAFF"

)

sales_access = require_roles(

    "ADMIN",

    "MANAGER",

    "SALES_STAFF"

)

purchase_access = require_roles(

    "ADMIN",

    "MANAGER"

)


# ======================================
# 4. GET DASHBOARD SUMMARY
# ======================================

@router.get(
    "/summary",
    response_model=DashboardSummaryResponse
)
def retrieve_dashboard_summary(

    db: Session = Depends(get_db),

    current_user: User = Depends(
        dashboard_access
    )

):

    return get_dashboard_summary(

        db,

        current_user.role.name

    )


# ======================================
# 5. GET LOW STOCK PRODUCTS
# ======================================

@router.get(
    "/low-stock",
    response_model=list[LowStockResponse]
)
def retrieve_low_stock_products(

    limit: int = Query(
        10,
        ge=1,
        le=100
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        dashboard_access
    )

):

    return get_low_stock_products(
        db,
        limit
    )


# ======================================
# 6. GET RECENT TRANSACTIONS
# ======================================

@router.get(
    "/recent-transactions",
    response_model=list[RecentTransactionResponse]
)
def retrieve_recent_transactions(

    limit: int = Query(
        10,
        ge=1,
        le=100
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(
        dashboard_access
    )

):

    return get_recent_transactions(
        db,
        limit
    )


# ======================================
# 7. GET SALES TREND
# ======================================

@router.get(
    "/sales-trend",
    response_model=list[MonthlyTrendResponse]
)
def retrieve_sales_trend(

    db: Session = Depends(get_db),

    current_user: User = Depends(
        sales_access
    )

):

    return get_sales_trend(db)


# ======================================
# 8. GET PURCHASE TREND
# ======================================

@router.get(
    "/purchase-trend",
    response_model=list[MonthlyTrendResponse]
)
def retrieve_purchase_trend(

    db: Session = Depends(get_db),

    current_user: User = Depends(
        purchase_access
    )

):

    return get_purchase_trend(db)