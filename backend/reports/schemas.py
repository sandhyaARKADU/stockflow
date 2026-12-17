# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


# ======================================
# 2. REPORT TYPES
# ======================================

ReportType = Literal[
    "sales",
    "purchases",
    "inventory",
    "stock-movements",
    "payments",
    "outstanding"
]


# ======================================
# 3. REPORT COLUMN SCHEMA
# ======================================

class ReportColumn(BaseModel):

    key: str

    label: str

    data_type: Literal[
        "text",
        "number",
        "currency",
        "date",
        "datetime"
    ] = "text"


# ======================================
# 4. REPORT SUMMARY SCHEMA
# ======================================

class ReportSummary(BaseModel):

    total_records: int = 0

    total_amount: Decimal | None = None

    physical_stock: int | None = None

    reserved_stock: int | None = None

    available_stock: int | None = None


# ======================================
# 5. REPORT RESPONSE SCHEMA
# ======================================

class ReportResponse(BaseModel):

    report_type: ReportType

    title: str

    columns: list[ReportColumn]

    items: list[
        dict[
            str,
            str | int | Decimal | date | datetime | None
        ]
    ]

    summary: ReportSummary

    page: int = Field(ge=1)

    page_size: int = Field(ge=1)

    total_pages: int = Field(ge=0)

    generated_at: datetime