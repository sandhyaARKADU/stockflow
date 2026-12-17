# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import timezone

from sqlalchemy import (
    select,
    func,
    or_
)

from sqlalchemy.orm import Session

from sqlalchemy.exc import IntegrityError

from models.category import Category

from categories.schemas import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    CategoryListResponse
)


# ======================================
# 2. CUSTOM BUSINESS EXCEPTIONS
# ======================================

class CategoryNotFoundError(Exception):

    pass


class DuplicateCategoryError(Exception):

    pass


# ======================================
# 3. BUILD CATEGORY RESPONSE
# ======================================

def build_category_response(
    category: Category
) -> CategoryResponse:

    created_at = category.created_at

    updated_at = category.updated_at

    # Convert timestamps to UTC
    if created_at.tzinfo is None:

        created_at = created_at.replace(
            tzinfo=timezone.utc
        )

    if updated_at.tzinfo is None:

        updated_at = updated_at.replace(
            tzinfo=timezone.utc
        )

    # Return category response
    return CategoryResponse(
        id=category.id,
        name=category.name,
        description=category.description,
        is_active=category.is_active,
        created_at=created_at,
        updated_at=updated_at
    )


# ======================================
# 4. GET CATEGORY BY NAME
# ======================================

def get_category_by_name(
    db: Session,
    name: str
) -> Category | None:

    statement = select(Category).where(
        Category.name == name
    )

    category = db.execute(
        statement
    ).scalar_one_or_none()

    return category


# ======================================
# 5. GET CATEGORY BY ID
# ======================================

def get_category_by_id(
    db: Session,
    category_id: int,
    active_only: bool = False
) -> Category:

    statement = select(Category).where(
        Category.id == category_id
    )

    # Restrict inactive categories when required
    if active_only:

        statement = statement.where(
            Category.is_active.is_(True)
        )

    category = db.execute(
        statement
    ).scalar_one_or_none()

    if category is None:

        raise CategoryNotFoundError(
            "Category not found"
        )

    return category


# ======================================
# 6. GET CATEGORY WITH DATABASE LOCK
# ======================================

def get_locked_category(
    db: Session,
    category_id: int
) -> Category:

    statement = (
        select(Category)
        .where(Category.id == category_id)
        .with_for_update()
        .execution_options(
            populate_existing=True
        )
    )

    category = db.execute(
        statement
    ).scalar_one_or_none()

    if category is None:

        raise CategoryNotFoundError(
            "Category not found"
        )

    return category


# ======================================
# 7. GET ALL CATEGORIES
# ======================================

def get_all_categories(
    db: Session,
    search: str | None = None,
    is_active: bool | None = None,
    page: int = 1,
    page_size: int = 20
) -> CategoryListResponse:

    # Create category query
    statement = select(Category)

    # Create count query
    count_statement = select(
        func.count(Category.id)
    )

    filters = []

    # Search by name or description
    if search and search.strip():

        search_value = search.strip()

        filters.append(
            or_(
                Category.name.icontains(
                    search_value,
                    autoescape=True
                ),
                Category.description.icontains(
                    search_value,
                    autoescape=True
                )
            )
        )

    # Filter active or inactive categories
    if is_active is not None:

        filters.append(
            Category.is_active == is_active
        )

    # Apply filters
    if filters:

        statement = statement.where(
            *filters
        )

        count_statement = count_statement.where(
            *filters
        )

    # Count matching categories
    total = db.execute(
        count_statement
    ).scalar_one()

    # Calculate pagination offset
    offset = (page - 1) * page_size

    # Apply sorting and pagination
    statement = (
        statement
        .order_by(Category.id.desc())
        .offset(offset)
        .limit(page_size)
    )

    # Retrieve category records
    categories = db.execute(
        statement
    ).scalars().all()

    # Convert database records into responses
    items = [
        build_category_response(category)
        for category in categories
    ]

    return CategoryListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )


# ======================================
# 8. HANDLE DATABASE INTEGRITY ERRORS
# ======================================

def handle_integrity_error(
    db: Session,
    error: IntegrityError
):

    db.rollback()

    error_code = (
        error.orig.args[0]
        if error.orig.args
        else None
    )

    # MySQL duplicate entry error
    if error_code == 1062:

        raise DuplicateCategoryError(
            "Category name already exists"
        ) from None

    raise error


# ======================================
# 9. CREATE NEW CATEGORY
# ======================================

def create_category(
    db: Session,
    category_data: CategoryCreate
) -> CategoryResponse:

    try:

        # Check duplicate category name
        existing_category = get_category_by_name(
            db,
            category_data.name
        )

        if existing_category is not None:

            raise DuplicateCategoryError(
                "Category name already exists"
            )

        # Create category object
        new_category = Category(
            name=category_data.name,
            description=category_data.description,
            is_active=True
        )

        # Add category to database session
        db.add(new_category)

        # Execute INSERT statement
        db.flush()

        # Retrieve generated values
        db.refresh(new_category)

        # Build response
        response = build_category_response(
            new_category
        )

        # Commit transaction
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(
            db,
            error
        )

    except Exception:

        db.rollback()

        raise


# ======================================
# 10. UPDATE EXISTING CATEGORY
# ======================================

def update_category(
    db: Session,
    category_id: int,
    category_data: CategoryUpdate
) -> CategoryResponse:

    try:

        # Retrieve category with row lock
        category = get_locked_category(
            db,
            category_id
        )

        # Check duplicate name
        existing_category = get_category_by_name(
            db,
            category_data.name
        )

        if (
            existing_category is not None
            and existing_category.id != category_id
        ):

            raise DuplicateCategoryError(
                "Category name already exists"
            )

        # Update category fields
        category.name = category_data.name

        category.description = (
            category_data.description
        )

        # Execute UPDATE statement
        db.flush()

        db.refresh(category)

        response = build_category_response(
            category
        )

        # Save changes
        db.commit()

        return response

    except IntegrityError as error:

        handle_integrity_error(
            db,
            error
        )

    except Exception:

        db.rollback()

        raise


# ======================================
# 11. ACTIVATE CATEGORY
# ======================================

def activate_category(
    db: Session,
    category_id: int
) -> CategoryResponse:

    try:

        category = get_locked_category(
            db,
            category_id
        )

        # Activate category
        category.is_active = True

        db.flush()

        db.refresh(category)

        response = build_category_response(
            category
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise


# ======================================
# 12. DEACTIVATE CATEGORY
# ======================================

def deactivate_category(
    db: Session,
    category_id: int
) -> CategoryResponse:

    try:

        category = get_locked_category(
            db,
            category_id
        )

        # Soft deactivate category
        category.is_active = False

        db.flush()

        db.refresh(category)

        response = build_category_response(
            category
        )

        db.commit()

        return response

    except Exception:

        db.rollback()

        raise