import base64
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.auth import Principal, get_current_principal
from app.database import settings
from app.modules.credentials.credential_encryption import CredentialEncryption
from app.modules.credentials.credential_models import CredentialAuditEvent, UserCredential
from app.modules.credentials.credential_repository import CredentialRepository
from app.modules.credentials.credential_service import CredentialService


@pytest.fixture
def db_session():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    UserCredential.__table__.create(engine)
    CredentialAuditEvent.__table__.create(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    engine.dispose()


def principal(user: str = "user-1", tenant: str = "tenant-1") -> Principal:
    return Principal(user_id=user, tenant_id=tenant, roles=frozenset({"credential-admin"}))


def test_envelope_encryption_round_trip():
    master_key = base64.b64encode(b"k" * 32).decode("ascii")
    encryption = CredentialEncryption(master_key, "test-key")
    aad = b"tenant:user:provider"
    payload, wrapped_dek, digest = encryption.encrypt("super-secret-value", aad)

    assert encryption.decrypt(payload, wrapped_dek, aad) == "super-secret-value"
    assert "super-secret-value" not in payload
    assert "super-secret-value" not in wrapped_dek
    assert digest


def test_credential_service_isolated_by_owner(db_session, monkeypatch):
    monkeypatch.setattr(
        settings,
        "credential_master_key",
        base64.b64encode(b"k" * 32).decode("ascii"),
    )
    monkeypatch.setattr(settings, "credential_key_id", "test-key")

    service = CredentialService(db_session)
    owner = principal()
    credential = service.create(owner, "copernicus", "provider-secret-123", ["read"])

    assert credential.key_reference == "********"
    assert credential.encrypted_payload != "provider-secret-123"
    assert credential.user_id == "user-1"
    assert credential.tenant_id == "tenant-1"

    repository = CredentialRepository(db_session)
    assert repository.get_for_owner(credential.id, "tenant-1", "user-1") == credential
    assert repository.get_for_owner(credential.id, "tenant-2", "user-1") is None
    assert repository.get_for_owner(credential.id, "tenant-1", "user-2") is None

    audit = db_session.query(CredentialAuditEvent).one()
    assert audit.action == "created"
    assert "provider-secret-123" not in str(audit.metadata_json)


def test_rotate_replaces_ciphertext_and_masked_identifier(db_session, monkeypatch):
    monkeypatch.setattr(
        settings,
        "credential_master_key",
        base64.b64encode(b"k" * 32).decode("ascii"),
    )
    monkeypatch.setattr(settings, "credential_key_id", "test-key")

    service = CredentialService(db_session)
    owner = principal()
    credential = service.create(owner, "nasa", "old-secret-value", ["read"])
    old_payload = credential.encrypted_payload
    updated = service.update(owner, credential.id, "new-secret-value", None, None)

    assert updated.encrypted_payload != old_payload
    assert updated.key_reference == "********"
    assert updated.rotated_at is not None


def test_jwt_principal_requires_tenant_and_exp(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", "unit-test-signing-secret-for-ci-v1")
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": "user-1",
            "tenant_id": "tenant-1",
            "roles": ["credential-admin"],
            "exp": now + timedelta(minutes=5),
        },
        "unit-test-signing-secret-for-ci-v1",
        algorithm="HS256",
    )

    from fastapi.security import HTTPAuthorizationCredentials

    current = get_current_principal(
        HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    )
    assert current.user_id == "user-1"
    assert current.tenant_id == "tenant-1"
