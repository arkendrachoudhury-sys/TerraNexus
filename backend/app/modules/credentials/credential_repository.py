from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.credentials.credential_models import UserCredential


class CredentialRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_owner(self, tenant_id: str, user_id: str) -> list[UserCredential]:
        statement = (
            select(UserCredential)
            .where(UserCredential.tenant_id == tenant_id)
            .where(UserCredential.user_id == user_id)
            .order_by(UserCredential.created_at.desc())
        )
        return list(self.db.scalars(statement))

    def get_for_owner(
        self, credential_id: UUID, tenant_id: str, user_id: str
    ) -> UserCredential | None:
        statement = (
            select(UserCredential)
            .where(UserCredential.id == credential_id)
            .where(UserCredential.tenant_id == tenant_id)
            .where(UserCredential.user_id == user_id)
        )
        return self.db.scalar(statement)

    def get_by_provider(
        self, provider: str, tenant_id: str, user_id: str
    ) -> UserCredential | None:
        statement = (
            select(UserCredential)
            .where(UserCredential.provider == provider)
            .where(UserCredential.tenant_id == tenant_id)
            .where(UserCredential.user_id == user_id)
        )
        return self.db.scalar(statement)
