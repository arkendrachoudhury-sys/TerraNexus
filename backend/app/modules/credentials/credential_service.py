from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.auth import Principal
from app.database import settings
from app.modules.credentials.credential_audit import record_audit
from app.modules.credentials.credential_encryption import CredentialEncryption
from app.modules.credentials.credential_models import UserCredential
from app.modules.credentials.credential_permissions import require_owner, require_role
from app.modules.credentials.credential_repository import CredentialRepository
from app.modules.credentials.credential_validators import validate_permissions, validate_provider


class CredentialService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = CredentialRepository(db)
        self.encryption = CredentialEncryption(
            settings.credential_master_key,
            settings.credential_key_id,
        )

    def _aad(self, principal: Principal, provider: str) -> bytes:
        return (
            b"terranexus-user-credential-v1:"
            + principal.tenant_id.encode("utf-8")
            + b":"
            + principal.user_id.encode("utf-8")
            + b":"
            + provider.encode("utf-8")
        )

    def create(
        self,
        principal: Principal,
        provider: str,
        secret: str,
        permissions: list[str],
        *,
        commit: bool = True,
    ) -> UserCredential:
        require_role(principal)
        provider = validate_provider(provider)
        permissions = validate_permissions(permissions)
        if secret.strip() != secret or len(secret) > 16384:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Credential secret is invalid",
            )
        if self.repository.get_by_provider(provider, principal.tenant_id, principal.user_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A credential already exists for this provider",
            )

        aad = self._aad(principal, provider)
        payload, encrypted_dek, _ = self.encryption.encrypt(secret, aad)
        credential = UserCredential(
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
            provider=provider,
            key_reference=self._key_reference(secret),
            encrypted_payload=payload,
            encrypted_dek=encrypted_dek,
            key_id=settings.credential_key_id,
            status="active",
            permissions=permissions,
        )
        self.db.add(credential)
        self.db.flush()
        record_audit(
            self.db,
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
            provider=provider,
            action="created",
            credential_id=credential.id,
        )
        if commit:
            self.db.commit()
            self.db.refresh(credential)
        return credential

    def decrypt_owned(self, principal: Principal, credential: UserCredential) -> str:
        require_role(principal)
        require_owner(principal, credential)
        if credential.status != "active":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Credential is not active",
            )
        return self.encryption.decrypt(
            credential.encrypted_payload,
            credential.encrypted_dek,
            self._aad(principal, credential.provider),
        )

    def replace_secret(
        self,
        principal: Principal,
        credential: UserCredential,
        secret: str,
        *,
        commit: bool = True,
    ) -> UserCredential:
        require_role(principal)
        require_owner(principal, credential)
        if not secret or secret.strip() != secret or len(secret) > 16384:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Credential secret is invalid",
            )
        payload, encrypted_dek, _ = self.encryption.encrypt(
            secret,
            self._aad(principal, credential.provider),
        )
        credential.encrypted_payload = payload
        credential.encrypted_dek = encrypted_dek
        credential.key_reference = self._key_reference(secret)
        credential.key_id = settings.credential_key_id
        credential.rotated_at = datetime.now(UTC)
        credential.updated_at = datetime.now(UTC)
        if commit:
            self.db.commit()
            self.db.refresh(credential)
        return credential

    def update(
        self,
        principal: Principal,
        credential_id: UUID,
        secret: str | None,
        permissions: list[str] | None,
        status_value: str | None,
    ) -> UserCredential:
        require_role(principal)
        credential = self.repository.get_for_owner(
            credential_id, principal.tenant_id, principal.user_id
        )
        if credential is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credential not found")
        require_owner(principal, credential)

        if secret is not None:
            if secret.strip() != secret:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Credential secret is invalid",
                )
            aad = self._aad(principal, credential.provider)
            payload, encrypted_dek, _ = self.encryption.encrypt(secret, aad)
            credential.encrypted_payload = payload
            credential.encrypted_dek = encrypted_dek
            credential.key_reference = self._key_reference(secret)
            credential.key_id = settings.credential_key_id
            credential.rotated_at = datetime.now(UTC)
        if permissions is not None:
            credential.permissions = validate_permissions(permissions)
        if status_value is not None:
            if status_value not in {"active", "disabled", "revoked"}:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Invalid credential status",
                )
            credential.status = status_value
        credential.updated_at = datetime.now(UTC)
        record_audit(
            self.db,
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
            provider=credential.provider,
            action="updated",
            credential_id=credential.id,
        )
        self.db.commit()
        self.db.refresh(credential)
        return credential

    def delete(self, principal: Principal, credential_id: UUID) -> None:
        require_role(principal)
        credential = self.repository.get_for_owner(
            credential_id, principal.tenant_id, principal.user_id
        )
        if credential is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credential not found")
        require_owner(principal, credential)
        record_audit(
            self.db,
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
            provider=credential.provider,
            action="deleted",
            credential_id=credential.id,
        )
        self.db.delete(credential)
        self.db.commit()

    def test_connectivity(self, principal: Principal, credential_id: UUID) -> None:
        require_role(principal)
        credential = self.repository.get_for_owner(
            credential_id, principal.tenant_id, principal.user_id
        )
        if credential is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credential not found")
        require_owner(principal, credential)
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Provider connectivity testing is not implemented",
        )

    @staticmethod
    def _key_reference(secret: str) -> str:
        del secret
        return "********"
