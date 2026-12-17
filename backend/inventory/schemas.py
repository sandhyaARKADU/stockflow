# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


# ======================================
# 2. STOCK STATUS TYPES
# ======================================

StockStatus = Literal[
    "IN_STOCK",
    "LOW_STOCK",
    "OUT_OF_STOCK"
]


# ======================================
# 3. INVENTORY RESPONSE SCHEMA
# ======================================

class InventoryResponse(BaseModel):

    id: int

    product_id: int

    sku: str

    product_name: str

    warehouse_id: int

    warehouse_name: str

    unit: str

    physical_quantity: int

    reserved_quantity: int

    available_quantity: int

    reorder_level: int

    stock_status: StockStatus

    product_is_active: bool

    warehouse_is_active: bool

    created_at: datetime

    updated_at: datetime


# ======================================
# 4. PAGINATED INVENTORY RESPONSE
# ======================================

class InventoryListResponse(BaseModel):

    items: list[InventoryResponse]

    total: int

    page: int

    page_size: int


# ======================================
# 5. PRODUCT AVAILABILITY RESPONSE
# ======================================

class AvailabilityResponse(BaseModel):

    product_id: int

    warehouse_id: int

    inventory_exists: bool

    physical_quantity: int

    reserved_quantity: int

    available_quantity: int

    reorder_level: int

    stock_status: StockStatus

    product_is_active: bool

    warehouse_is_active: bool


# ======================================
# 6. INVENTORY SUMMARY RESPONSE
# ======================================

class InventorySummaryResponse(BaseModel):

    total_inventory_records: int = Field(ge=0)

    total_products: int = Field(ge=0)

    total_warehouses: int = Field(ge=0)

    in_stock_records: int = Field(ge=0)

    low_stock_records: int = Field(ge=0)

    out_of_stock_records: int = Field(ge=0)