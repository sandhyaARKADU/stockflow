# ==========================================
# 1. IMPORT REQUIRED MODULES
# ==========================================

import os
from logging.config import fileConfig

from alembic import context

from sqlalchemy import create_engine, pool
from sqlalchemy.engine import URL

from dotenv import dotenv_values

from core.config import settings, ENV_FILE
from core.database import Base

import models


# ==========================================
# 2. LOAD ALEMBIC CONFIGURATION
# ==========================================

config = context.config


# ==========================================
# 3. CONFIGURE ALEMBIC LOGGING
# ==========================================

if config.config_file_name is not None:

    fileConfig(config.config_file_name)


# ==========================================
# 4. LOAD MIGRATION CREDENTIALS
# ==========================================

configured_url = config.get_main_option("sqlalchemy.url")

if configured_url:

    migration_database_url = configured_url

else:

    migration_config = dotenv_values(ENV_FILE)

    migration_user = (
        os.getenv("MIGRATION_DB_USER")
        or migration_config.get("MIGRATION_DB_USER")
    )

    migration_password = (
        os.getenv("MIGRATION_DB_PASSWORD")
        or migration_config.get("MIGRATION_DB_PASSWORD")
    )


    # ==========================================
    # 5. VALIDATE MIGRATION CREDENTIALS
    # ==========================================

    if not migration_user or not migration_password:

        raise ValueError(
            "Migration database credentials are missing"
        )

    if migration_password.startswith("REPLACE_WITH_"):

        raise ValueError(
            "Invalid migration database password"
        )

    if migration_user == settings.db_user:

        raise ValueError(
            "Migration user must be different from application user"
        )


    # ==========================================
    # 6. CREATE MIGRATION DATABASE URL
    # ==========================================

    migration_database_url = URL.create(

        drivername="mysql+pymysql",

        username=migration_user,

        password=migration_password,

        host=settings.db_host,

        port=settings.db_port,

        database=settings.db_name,

        query={
            "charset": "utf8mb4"
        }
    )


# ==========================================
# 7. CONNECT SQLALCHEMY MODEL METADATA
# ==========================================

target_metadata = Base.metadata


# ==========================================
# 8. OFFLINE MIGRATION CONFIGURATION
# ==========================================

def run_migrations_offline():

    # Configure migration without a live connection
    context.configure(

        url=migration_database_url,

        target_metadata=target_metadata,

        literal_binds=True,

        dialect_opts={
            "paramstyle": "named"
        },

        compare_type=True
    )

    # Generate migration SQL
    with context.begin_transaction():

        context.run_migrations()


# ==========================================
# 9. ONLINE MIGRATION CONFIGURATION
# ==========================================

def run_migrations_online():

    # Create a separate migration engine
    migration_engine = create_engine(

        migration_database_url,

        poolclass=pool.NullPool,

        connect_args={
            "connect_timeout": 5
        },

        echo=False
    )

    try:

        # Establish actual MySQL connection
        with migration_engine.connect() as connection:

            # Configure Alembic migration context
            context.configure(

                connection=connection,

                target_metadata=target_metadata,

                compare_type=True
            )

            # Execute database migrations
            with context.begin_transaction():

                context.run_migrations()

    finally:

        # Release migration engine resources
        migration_engine.dispose()


# ==========================================
# 10. SELECT MIGRATION EXECUTION MODE
# ==========================================

if context.is_offline_mode():

    run_migrations_offline()

else:

    run_migrations_online()