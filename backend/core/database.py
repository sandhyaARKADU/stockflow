# ==========================================
# 1. IMPORT REQUIRED MODULES
# ==========================================

from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from core.config import settings


# ==========================================
# 2. CREATE DATABASE CONNECTION URL
# ==========================================

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=settings.db_user,
    password=settings.db_password.get_secret_value(),
    host=settings.db_host,
    port=settings.db_port,
    database=settings.db_name,
    query={"charset": "utf8mb4"}
)


# ==========================================
# 3. CREATE SQLALCHEMY ENGINE
# ==========================================

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    connect_args={"connect_timeout": 5},
    echo=False
)


# ==========================================
# 4. CREATE DATABASE SESSION FACTORY
# ==========================================

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


# ==========================================
# 5. CREATE DECLARATIVE BASE CLASS
# ==========================================

class Base(DeclarativeBase):
    pass


# ==========================================
# 6. DATABASE SESSION DEPENDENCY
# ==========================================

def get_db():

    db = SessionLocal()

    try:

        yield db

    finally:

        db.close()


def has_committed_match(db: Session, statement) -> bool:
    """Run a scalar existence check in a fresh snapshot when backed by an Engine-bound Session."""

    if isinstance(db, Session):
        bind = db.get_bind()
        if isinstance(bind, Engine):
            # Open a separate connection/snapshot after parent lock acquisition so InnoDB
            # REPEATABLE READ sees prior committed rows without holding AB-BA locks.
            with Session(bind=bind, expire_on_commit=False) as read_db:
                return read_db.execute(statement).scalar_one_or_none() is not None

    return db.execute(statement).scalar_one_or_none() is not None
