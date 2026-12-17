# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import date

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response
)

from sqlalchemy.orm import Session

from core.database import get_db

from models.user import User

from authentication.dependencies import require_roles

from reports.schemas import (
    ReportType,
    ReportResponse
)

from reports.service import (
    generate_report,
    export_report_csv,
    ReportValidationError,
    ReportExportLimitError
)


# ======================================
# 2. ROUTER CONFIGURATION
# ======================================

router = APIRouter(

    prefix="/reports",

    tags=["Reports"]

)


# ======================================
# 3. ROLE CONFIGURATION
# ======================================

reports_access = require_roles(

    "ADMIN",

    "MANAGER",

    "SALES_STAFF",

    "WAREHOUSE_STAFF"

)


REPORT_PERMISSIONS = {

    "sales": {
        "ADMIN", "MANAGER", "SALES_STAFF"
    },

    "purchases": {
        "ADMIN", "MANAGER"
    },

    "inventory": {
        "ADMIN", "MANAGER",
        "SALES_STAFF", "WAREHOUSE_STAFF"
    },

    "stock-movements": {
        "ADMIN", "MANAGER",
        "SALES_STAFF", "WAREHOUSE_STAFF"
    },

    "payments": {
        "ADMIN", "MANAGER", "SALES_STAFF"
    },

    "outstanding": {
        "ADMIN", "MANAGER", "SALES_STAFF"
    }

}


# ======================================
# 4. VALIDATE REPORT PERMISSION
# ======================================

def validate_report_permission(
    report_type,
    role
):

    allowed_roles = REPORT_PERMISSIONS[report_type]

    if role not in allowed_roles:

        raise HTTPException(

            status_code=403,

            detail="You do not have permission "
                   "to access this report"

        )


# ======================================
# 5. GENERATE OR EXPORT REPORT
# ======================================

@router.get(
    "/{report_type}",
    response_model=ReportResponse,
    responses={
        200: {
            "content": {
                "text/csv": {
                    "schema": {
                        "type": "string"
                    }
                }
            }
        }
    }
)
def retrieve_report(

    report_type: ReportType,

    start_date: date | None = Query(None),

    end_date: date | None = Query(None),

    warehouse_id: int | None = Query(
        None,
        ge=1,
        le=9223372036854775807
    ),

    page: int = Query(
        1,
        ge=1,
        le=1000000
    ),

    page_size: int = Query(
        20,
        ge=1,
        le=100
    ),

    export_csv: bool = Query(False),

    db: Session = Depends(get_db),

    current_user: User = Depends(reports_access)

):

    # Validate role before executing SQL

    validate_report_permission(

        report_type,

        current_user.role.name

    )

    try:

        # Export CSV report

        if export_csv:

            csv_content = export_report_csv(

                db=db,

                report_type=report_type,

                start_date=start_date,

                end_date=end_date,

                warehouse_id=warehouse_id

            )

            filename = f"stockflow-{report_type}.csv"

            return Response(

                content="\ufeff" + csv_content,

                media_type="text/csv",

                headers={

                    "Content-Disposition":
                        f'attachment; filename="{filename}"',

                    "Cache-Control": "no-store"

                }

            )

        # Generate JSON report

        return generate_report(

            db=db,

            report_type=report_type,

            start_date=start_date,

            end_date=end_date,

            warehouse_id=warehouse_id,

            page=page,

            page_size=page_size

        )

    except ReportValidationError as error:

        raise HTTPException(

            status_code=400,

            detail=str(error)

        )

    except ReportExportLimitError as error:

        raise HTTPException(

            status_code=400,

            detail=str(error)

        )