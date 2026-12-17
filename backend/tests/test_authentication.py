# ======================================
# 1. IMPORT REQUIRED MODULES
# ======================================

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import jwt
import pytest

from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy.exc import IntegrityError

from main import app
from core.config import settings
from core.database import get_db
from models.role import Role

from authentication import dependencies, security, service
from authentication.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
)


client = TestClient(app)

TEST_JWT_SECRET = "test-only-signing-key-at-least-32-chars-long-0001"


# ======================================
# 2. FIXTURES
# ======================================

@pytest.fixture(autouse=True)
def isolated_jwt_secret(monkeypatch):

    monkeypatch.setattr(
        settings,
        "jwt_secret_key",
        SecretStr(TEST_JWT_SECRET),
    )


def make_user(
    user_id=1,
    name="Test User",
    email="test@example.com",
    role_name="SALES_STAFF",
    is_active=True,
    hashed_password=None,
    token_version=1,
):

    return SimpleNamespace(
        id=user_id,
        name=name,
        email=email,
        role=SimpleNamespace(id=1, name=role_name),
        is_active=is_active,
        hashed_password=hashed_password or security.hash_password("ValidPass123!"),
        token_version=token_version,
        created_at=datetime.now(timezone.utc),
    )


# ======================================
# 3. SCHEMA VALIDATION TESTS
# ======================================

def test_valid_register_request_normalizes_fields():

    req = RegisterRequest(
        name="  Alice   Smith  ",
        email="ALICE@Example.COM",
        password="ValidPassword123",
    )

    assert req.name == "Alice   Smith"
    assert req.email == "alice@example.com"


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "A", "email": "a@example.com", "password": "ValidPassword123"},
        {"name": "Alice", "email": "not-an-email", "password": "ValidPassword123"},
        {"name": "Alice", "email": "a@example.com", "password": "short"},
        {"name": "Alice", "email": "a@example.com", "password": "        "},
        {"name": "Alice", "email": "a@example.com", "password": "ValidPassword123", "role": "ADMIN"},
    ],
)
def test_invalid_register_request(payload):

    with pytest.raises(ValidationError):
        RegisterRequest(**payload)


def test_valid_login_request_normalizes_email():

    req = LoginRequest(email="USER@Example.COM", password="secret")

    assert req.email == "user@example.com"


def test_change_password_rejects_same_or_blank_password():

    with pytest.raises(ValidationError):
        ChangePasswordRequest(
            current_password="SamePassword123",
            new_password="SamePassword123",
        )

    with pytest.raises(ValidationError):
        ChangePasswordRequest(
            current_password="CurrentPassword123",
            new_password="        ",
        )


# ======================================
# 4. PASSWORD HASHING & JWT TESTS
# ======================================

def test_password_hashing_and_verification():

    hashed = security.hash_password("SyntheticTestPass#99")

    assert hashed != "SyntheticTestPass#99"
    assert security.verify_password("SyntheticTestPass#99", hashed) is True
    assert security.verify_password("WrongPass", hashed) is False
    assert security.verify_password("anything", "not-a-valid-hash") is False


def test_jwt_create_and_decode_valid_token():

    token = security.create_access_token(user_id=42)

    assert security.decode_access_token(token) == 42


def test_jwt_rejects_invalid_user_id():

    with pytest.raises(ValueError):
        security.create_access_token(0)


def test_jwt_rejects_expired_token():

    past = datetime.now(timezone.utc) - timedelta(minutes=10)
    token = jwt.encode(
        {
            "sub": "1",
            "iat": past - timedelta(minutes=5),
            "exp": past,
            "type": "access",
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )

    assert security.decode_access_token(token) is None


def test_jwt_rejects_wrong_signature_and_wrong_type():

    now = datetime.now(timezone.utc)
    bad_sig = jwt.encode(
        {
            "sub": "1",
            "iat": now,
            "exp": now + timedelta(minutes=5),
            "type": "access",
        },
        "completely-different-secret-key-at-least-32-chars",
        algorithm="HS256",
    )
    wrong_type = jwt.encode(
        {
            "sub": "1",
            "iat": now,
            "exp": now + timedelta(minutes=5),
            "type": "refresh",
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )

    assert security.decode_access_token(bad_sig) is None
    assert security.decode_access_token(wrong_type) is None


# ======================================
# 5. AUTHENTICATION SERVICE TESTS
# ======================================

def test_register_user_creates_inactive_sales_staff(monkeypatch):

    db = Mock()
    default_role = Role(id=3, name="SALES_STAFF")

    monkeypatch.setattr(service, "get_user_by_email", Mock(return_value=None))
    monkeypatch.setattr(service, "get_role_by_name", Mock(return_value=default_role))

    def refresh_user(obj):
        obj.id = 101
        obj.created_at = datetime.now(timezone.utc)

    db.refresh.side_effect = refresh_user

    user = service.register_user(
        db,
        RegisterRequest(
            name="New Staff",
            email="staff@example.com",
            password="ValidPassword123",
        ),
    )

    assert user.is_active is False
    assert user.role.name == "SALES_STAFF"
    db.commit.assert_called_once()


def test_register_user_duplicate_email_raises(monkeypatch):

    db = Mock()
    monkeypatch.setattr(service, "get_user_by_email", Mock(return_value=make_user()))

    with pytest.raises(service.DuplicateEmailError):
        service.register_user(
            db,
            RegisterRequest(
                name="Dup User",
                email="test@example.com",
                password="ValidPassword123",
            ),
        )

    db.rollback.assert_called_once()


def test_register_user_handles_integrity_duplicate(monkeypatch):

    db = Mock()
    monkeypatch.setattr(service, "get_user_by_email", Mock(return_value=None))
    monkeypatch.setattr(
        service,
        "get_role_by_name",
        Mock(return_value=Role(id=3, name="SALES_STAFF")),
    )
    orig = Mock()
    orig.args = (1062, "Duplicate entry")
    db.flush.side_effect = IntegrityError("INSERT", {}, orig)

    with pytest.raises(service.DuplicateEmailError):
        service.register_user(
            db,
            RegisterRequest(
                name="Race User",
                email="race@example.com",
                password="ValidPassword123",
            ),
        )

    db.rollback.assert_called_once()


def test_authenticate_user_outcomes(monkeypatch):

    db = Mock()

    # Unknown email
    monkeypatch.setattr(service, "get_user_by_email", Mock(return_value=None))
    with pytest.raises(service.InvalidCredentialsError):
        service.authenticate_user(db, LoginRequest(email="x@example.com", password="abc"))

    # Wrong password
    active_user = make_user(is_active=True)
    monkeypatch.setattr(service, "get_user_by_email", Mock(return_value=active_user))
    with pytest.raises(service.InvalidCredentialsError):
        service.authenticate_user(db, LoginRequest(email="test@example.com", password="wrong"))

    # Inactive account
    inactive_user = make_user(is_active=False)
    monkeypatch.setattr(service, "get_user_by_email", Mock(return_value=inactive_user))
    with pytest.raises(service.InactiveAccountError):
        service.authenticate_user(
            db,
            LoginRequest(email="test@example.com", password="ValidPass123!"),
        )

    # Active valid user
    monkeypatch.setattr(service, "get_user_by_email", Mock(return_value=active_user))
    authenticated = service.authenticate_user(
        db,
        LoginRequest(email="test@example.com", password="ValidPass123!"),
    )
    assert authenticated.id == active_user.id


def test_change_password_service():

    user = make_user(is_active=True)
    db = Mock()
    db.execute.return_value.scalar_one_or_none.return_value = user

    with pytest.raises(service.InvalidCurrentPasswordError):
        service.change_password(
            db,
            user.id,
            ChangePasswordRequest(
                current_password="WrongPassword123",
                new_password="NewPassword123!",
            ),
        )

    db.rollback.assert_called_once()
    db.reset_mock()

    service.change_password(
        db,
        user.id,
        ChangePasswordRequest(
            current_password="ValidPass123!",
            new_password="NewPassword123!",
        ),
    )

    assert security.verify_password("NewPassword123!", user.hashed_password)
    assert user.token_version == 2
    db.commit.assert_called_once()


# ======================================
# 6. ROUTER & RBAC DEPENDENCY TESTS
# ======================================

def test_auth_me_and_change_password_require_token():

    assert client.get("/auth/me").status_code == 401
    assert client.patch(
        "/auth/change-password",
        json={"current_password": "OldPassword123", "new_password": "NewPassword123"},
    ).status_code == 401


def test_auth_me_with_valid_and_inactive_user(monkeypatch):

    token = security.create_access_token(user_id=7)
    active_user = make_user(user_id=7, role_name="MANAGER", is_active=True)
    inactive_user = make_user(user_id=7, role_name="MANAGER", is_active=False)

    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=active_user))
    app.dependency_overrides[get_db] = lambda: Mock()

    try:
        res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        assert res.json()["role"] == "MANAGER"

        monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=inactive_user))
        res_inactive = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert res_inactive.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_require_roles_enforces_rbac():

    checker = dependencies.require_roles("ADMIN", "MANAGER")
    allowed = make_user(role_name="ADMIN")
    denied = make_user(role_name="WAREHOUSE_STAFF")

    assert checker(current_user=allowed) is allowed

    with pytest.raises(HTTPException) as exc:
        checker(current_user=denied)

    assert exc.value.status_code == 403


@pytest.mark.parametrize(
    "role_name",
    ["ADMIN", "MANAGER", "SALES_STAFF", "WAREHOUSE_STAFF"],
)
def test_change_password_endpoint_for_all_roles(monkeypatch, role_name):

    token = security.create_access_token(user_id=9)
    user = make_user(user_id=9, role_name=role_name, is_active=True)

    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=user))
    change_mock = Mock()
    monkeypatch.setattr("authentication.router.change_password", change_mock)
    app.dependency_overrides[get_db] = lambda: Mock()

    try:
        res = client.patch(
            "/auth/change-password",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "current_password": "ValidPass123!",
                "new_password": "UpdatedPass456!",
            },
        )
        assert res.status_code == 204
        assert res.content == b""
        change_mock.assert_called_once()
    finally:
        app.dependency_overrides.clear()


def test_change_password_endpoint_rejects_wrong_current_password(monkeypatch):

    token = security.create_access_token(user_id=10)
    user = make_user(user_id=10, role_name="SALES_STAFF", is_active=True)

    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=user))
    monkeypatch.setattr(
        "authentication.router.change_password",
        Mock(side_effect=service.InvalidCurrentPasswordError("Current password is incorrect")),
    )
    app.dependency_overrides[get_db] = lambda: Mock()

    try:
        res = client.patch(
            "/auth/change-password",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "current_password": "WrongPassword123",
                "new_password": "UpdatedPass456!",
            },
        )
        assert res.status_code == 400
        assert res.json()["detail"] == "Current password is incorrect"
    finally:
        app.dependency_overrides.clear()


# ======================================
# 7. TOKEN VERSION INVALIDATION & TIMING HARDENING (REV-002, REV-010)
# ======================================

def test_jwt_requires_valid_version_claim_and_rejects_legacy_tokens():

    token = security.create_access_token(user_id=42, token_version=3)
    assert security.decode_access_token_claims(token) == (42, 3)

    now = datetime.now(timezone.utc)
    for extra in ({}, {"ver": True}, {"ver": 0}, {"ver": "1"}):
        payload = {
            "sub": "42",
            "iat": now,
            "exp": now + timedelta(minutes=5),
            "type": "access",
            **extra,
        }
        bad_token = jwt.encode(payload, TEST_JWT_SECRET, algorithm="HS256")
        assert security.decode_access_token_claims(bad_token) is None
        assert security.decode_access_token(bad_token) is None


def test_get_current_user_rejects_stale_token_version(monkeypatch):

    old_token = security.create_access_token(user_id=7, token_version=1)
    new_token = security.create_access_token(user_id=7, token_version=2)
    updated_user = make_user(user_id=7, role_name="MANAGER", is_active=True, token_version=2)

    monkeypatch.setattr(dependencies, "get_user_by_id", Mock(return_value=updated_user))
    app.dependency_overrides[get_db] = lambda: Mock()

    try:
        res_old = client.get("/auth/me", headers={"Authorization": f"Bearer {old_token}"})
        assert res_old.status_code == 401

        res_new = client.get("/auth/me", headers={"Authorization": f"Bearer {new_token}"})
        assert res_new.status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_authenticate_user_unknown_email_performs_dummy_verify(monkeypatch):

    db = Mock()
    monkeypatch.setattr(service, "get_user_by_email", Mock(return_value=None))
    verify_spy = Mock(return_value=False)
    monkeypatch.setattr(service, "verify_password", verify_spy)

    with pytest.raises(service.InvalidCredentialsError):
        service.authenticate_user(
            db,
            LoginRequest(email="  nobody@example.com  ", password="AnyPassword123!"),
        )

    verify_spy.assert_called_once_with("AnyPassword123!", service.DUMMY_PASSWORD_HASH)


def test_admin_deactivate_and_role_change_increment_token_version(monkeypatch):

    import users.service as user_service

    db = Mock()
    admin_role = Role(id=1, name="ADMIN")
    manager_role = Role(id=2, name="MANAGER")
    target = SimpleNamespace(
        id=99,
        name="Staff",
        email="staff@example.com",
        role_id=3,
        role=Role(id=3, name="SALES_STAFF"),
        is_active=True,
        token_version=1,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    monkeypatch.setattr(user_service, "lock_administrator_role", Mock(return_value=admin_role))
    monkeypatch.setattr(user_service, "get_locked_user", Mock(return_value=target))
    monkeypatch.setattr(user_service, "protect_last_administrator", Mock())
    monkeypatch.setattr(user_service, "get_role_by_name", Mock(return_value=manager_role))

    user_service.update_user_role(
        db,
        user_id=99,
        role_data=SimpleNamespace(role="MANAGER"),
        current_user_id=1,
    )
    assert target.token_version == 2

    user_service.deactivate_user(db, user_id=99, current_user_id=1)
    assert target.is_active is False
    assert target.token_version == 3
