from sqlalchemy.orm import Session

from app.modules.credentials.credential_models import CredentialAuditEvent


def record_audit(
    db: Session,
    *,
    tenant_id: str,
    user_id: str,
    provider: str,
    action: str,
    credential_id=None,
) -> None:
    db.add(
        CredentialAuditEvent(
            tenant_id=tenant_id,
            user_id=user_id,
            credential_id=credential_id,
            provider=provider,
            action=action,
            metadata_json={},
        )
    )
