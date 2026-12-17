# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


# ======================================
# 2. DASHBOARD SUMMARY RESPONSE
# ======================================

class DashboardSummaryResponse(BaseModel):

    total_products: int

    total_categories: int

    total_suppliers: int | None = None

    total_customers: int | None = None

    total_warehouses: int

    total_sales: Decimal | None = None

    total_purchases: Decimal | None = None

    total_invoiced: Decimal | None = None

    total_payments: Decimal | None = None

    outstanding_balance: Decimal | None = None

    physical_stock: int

    reserved_stock: int

    available_stock: int

    low_stock_count: int

    pending_sales_orders: int | None = None

    pending_purchase_orders: int | None = None

    generated_at: datetime


# ======================================
# 3. LOW STOCK RESPONSE
# ======================================

class LowStockResponse(BaseModel):

    product_id: int

    product_name: str

    sku: str

    warehouse_id: int

    warehouse_name: str

    physical_quantity: int

    reserved_quantity: int

    available_quantity: int

    reorder_level: int


# ======================================
# 4. RECENT TRANSACTION RESPONSE
# ======================================

class RecentTransactionResponse(BaseModel):

    id: int

    product_name: str

    warehouse_name: str

    movement_type: str

    physical_change: int

    reserved_change: int

    created_at: datetime


# ======================================
# 5. MONTHLY TREND RESPONSE
# ======================================

class MonthlyTrendResponse(BaseModel):

    month: str

    total_amount: Decimal

    total_orders: int