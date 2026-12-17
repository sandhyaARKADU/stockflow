from sqlalchemy import text
# ==========================================
# 1. IMPORT REQUIRED SQLALCHEMY COMPONENTS
# ==========================================

from sqlalchemy import (
    Column,
    BigInteger,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    func,
    false
)

from sqlalchemy.orm import relationship


# ==========================================
# 2. IMPORT DECLARATIVE BASE
# ==========================================

from core.database import Base


# ==========================================
# 3. DEFINE USER DATABASE MODEL
# ==========================================

class User(Base):

    # Define MySQL table name
    __tablename__ = "users"


    # ======================================
    # 4. PRIMARY KEY
    # ======================================

    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )


    # ======================================
    # 5. USER FULL NAME
    # ======================================

    name = Column(
        String(100),
        nullable=False
    )


    # ======================================
    # 6. USER EMAIL ADDRESS
    # ======================================

    email = Column(
        String(255),
        unique=True,
        nullable=False
    )


    # ======================================
    # 7. HASHED PASSWORD
    # ======================================

    hashed_password = Column(
        String(255),
        nullable=False
    )


    # ======================================
    # 8. ROLE FOREIGN KEY
    # ======================================

    role_id = Column(
        BigInteger,
        ForeignKey(
            "roles.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )


    # ======================================
    # 9. ACCOUNT ACTIVATION STATUS
    # ======================================

    is_active = Column(
        Boolean,
        default=False,
        server_default=false(),
        nullable=False
    )

    token_version = Column(
        Integer,
        default=1,
        server_default=text("1"),
        nullable=False
    )


    # ======================================
    # 10. CREATED TIMESTAMP
    # ======================================

    created_at = Column(
        DateTime,
        server_default=text("(UTC_TIMESTAMP())"),
        nullable=False
    )


    # ======================================
    # 11. UPDATED TIMESTAMP
    # ======================================

    updated_at = Column(
        DateTime,
        server_default=text("(UTC_TIMESTAMP())"),
        onupdate=func.utc_timestamp(),
        nullable=False
    )


    # ======================================
    # 12. ROLE RELATIONSHIP
    # ======================================

    role = relationship(
        "Role",
        back_populates="users"
    )