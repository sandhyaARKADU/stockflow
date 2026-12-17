# ==========================================
# 1. IMPORT REQUIRED MODULES
# ==========================================

from getpass import getpass

from pydantic import ValidationError

from sqlalchemy import select

from sqlalchemy.orm import Session


# ==========================================
# 2. IMPORT DATABASE COMPONENTS
# ==========================================

from core.database import SessionLocal

from core.config import settings


# ==========================================
# 3. IMPORT DATABASE MODELS
# ==========================================

from models.role import Role
from models.user import User


# ==========================================
# 4. IMPORT AUTHENTICATION COMPONENTS
# ==========================================

from authentication.schemas import RegisterRequest

from authentication.security import hash_password


# ==========================================
# 5. DEFINE DEFAULT APPLICATION ROLES
# ==========================================

DEFAULT_ROLES = {
    "ADMIN": "Complete application administration",
    "MANAGER": "Inventory and business operations management",
    "SALES_STAFF": "Customer and sales order management",
    "WAREHOUSE_STAFF": "Warehouse and stock operations"
}


# ==========================================
# 6. INITIALIZE APPLICATION ROLES
# ==========================================

def initialize_roles(db: Session):

    # Iterate through required application roles
    for role_name, description in DEFAULT_ROLES.items():

        # Check whether role already exists
        existing_role = db.execute(
            select(Role).where(
                Role.name == role_name
            )
        ).scalar_one_or_none()

        # Skip existing role
        if existing_role is not None:

            print(f"Role already exists: {role_name}")

            continue

        # Create new role object
        new_role = Role(
            name=role_name,
            description=description
        )

        # Add role to database session
        db.add(new_role)

        print(f"Role prepared: {role_name}")

    # Execute pending INSERT statements
    db.flush()


# ==========================================
# 7. CHECK EXISTING ADMINISTRATOR
# ==========================================

def get_existing_admin(db: Session):

    # Find any existing administrator account
    statement = (
        select(User)
        .join(User.role)
        .where(Role.name == "ADMIN")
        .limit(1)
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ==========================================
# 8. COLLECT ADMINISTRATOR DETAILS
# ==========================================

def collect_admin_details():

    print("\nCreate First Administrator")

    # Collect administrator name
    name = input("Enter administrator name: ").strip()

    # Collect administrator email
    email = input("Enter administrator email: ").strip()

    # Collect password without displaying it
    password = getpass("Enter administrator password: ")

    # Confirm administrator password
    confirm_password = getpass("Confirm password: ")

    # Verify both passwords match
    if password != confirm_password:

        raise ValueError("Passwords do not match")

    # Require a stronger administrator password
    if len(password) < 12:

        raise ValueError(
            "Administrator password must contain at least 12 characters"
        )

    # Validate administrator input
    return RegisterRequest(
        name=name,
        email=email,
        password=password
    )


# ==========================================
# 9. CREATE FIRST ADMINISTRATOR
# ==========================================

def create_admin(
    db: Session,
    admin_data: RegisterRequest
):

    # Verify administrator does not already exist
    if get_existing_admin(db) is not None:

        raise ValueError(
            "Administrator account already exists"
        )

    # Check whether email is already registered
    existing_user = db.execute(
        select(User).where(
            User.email == admin_data.email
        )
    ).scalar_one_or_none()

    # Prevent duplicate email registration
    if existing_user is not None:

        raise ValueError(
            "Email is already registered"
        )

    # Retrieve administrator role
    admin_role = db.execute(
        select(Role).where(
            Role.name == "ADMIN"
        )
    ).scalar_one_or_none()

    # Verify administrator role exists
    if admin_role is None:

        raise ValueError(
            "Administrator role is unavailable"
        )

    # Generate secure password hash
    hashed_password = hash_password(
        admin_data.password
    )

    # Create administrator ORM object
    admin_user = User(
        name=admin_data.name,
        email=admin_data.email,
        hashed_password=hashed_password,
        role=admin_role,
        is_active=True
    )

    # Add administrator to database session
    db.add(admin_user)

    # Execute INSERT statement
    db.flush()

    # Retrieve database-generated values
    db.refresh(admin_user)

    # Return administrator object
    return admin_user


# ==========================================
# 10. MAIN BOOTSTRAP FUNCTION
# ==========================================

def main():

    print("=" * 50)
    print("StockFlow V2 - Administrator Bootstrap")
    print("=" * 50)

    # Prevent accidental initialization of another database
    if settings.db_name != "stockflow_v2_db":

        print("Bootstrap stopped: unexpected database")

        return 1

    print("Database:", settings.db_name)

    # Open database session
    with SessionLocal() as db:

        try:

            # Initialize application roles
            initialize_roles(db)

            # Check existing administrator
            existing_admin = get_existing_admin(db)

            if existing_admin is not None:

                # Save any newly initialized roles
                db.commit()

                print("\nAdministrator already exists")
                print("Existing account was not modified")

                if not existing_admin.is_active:

                    print(
                        "Existing administrator is inactive."
                        " Controlled recovery is required."
                    )

                return 0

            # Collect administrator details
            admin_data = collect_admin_details()

            # Create first administrator
            admin_user = create_admin(
                db,
                admin_data
            )

            # Save roles and administrator
            db.commit()

            print("\nDatabase initialization successful")

            print("Administrator ID:", admin_user.id)
            print("Administrator name:", admin_user.name)
            print("Administrator email:", admin_user.email)
            print("Role:", admin_user.role.name)
            print("Active:", admin_user.is_active)

            print("\nAdministrator created successfully")

            return 0

        except ValidationError:

            # Roll back invalid registration
            db.rollback()

            # Never display raw password validation data
            print("Invalid administrator details")

            return 1

        except ValueError as exc:

            # Roll back unsuccessful initialization
            db.rollback()

            print(str(exc))

            return 1

        except (KeyboardInterrupt, EOFError):

            # Roll back cancelled initialization
            db.rollback()

            print("\nInitialization cancelled")

            return 1

        except Exception:

            # Roll back unexpected failures
            db.rollback()

            # Avoid exposing sensitive database details
            print("Database initialization failed")

            return 1


# ==========================================
# 11. EXECUTE BOOTSTRAP SCRIPT
# ==========================================

if __name__ == "__main__":

    raise SystemExit(main())