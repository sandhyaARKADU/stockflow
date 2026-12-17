from sqlalchemy import text
# ==========================================
# 1. IMPORT REQUIRED SQLALCHEMY COMPONENTS
# ==========================================

from sqlalchemy import (
    Column,
    BigInteger,
    String,
    DateTime
)

from sqlalchemy.orm import relationship


# ==========================================
# 2. IMPORT DECLARATIVE BASE
# ==========================================

from core.database import Base


# ==========================================
# 3. DEFINE ROLE DATABASE MODEL
# ==========================================

class Role(Base):

    # Define MySQL table name
    __tablename__ = "roles"


    # ======================================
    # 4. PRIMARY KEY
    # ======================================

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )


    # ======================================
    # 5. ROLE NAME
    # ======================================

    name = Column(
        String(50),
        unique=True,
        nullable=False
    )


    # ======================================
    # 6. ROLE DESCRIPTION
    # ======================================

    description = Column(
        String(255),
        nullable=True
    )


    # ======================================
    # 7. CREATED TIMESTAMP
    # ======================================

    created_at = Column(
        DateTime,
        server_default=text("(UTC_TIMESTAMP())"),
        nullable=False
    )


    # ======================================
    # 8. USERS RELATIONSHIP
    # ======================================

    users = relationship(
        "User",
        back_populates="role",
        passive_deletes="all"
    )