from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(UTC)


class OpenEOProvider(Base):
    __tablename__ = "openeo_providers"
    __table_args__ = (
        CheckConstraint(
            "authentication_method IN ('basic', 'oidc')",
            name="ck_openeo_providers_authentication_method",
        ),
        CheckConstraint(
            "connection_status IN "
            "('unverified', 'verified', 'verification_failed', 'auth_required')",
            name="ck_openeo_providers_connection_status",
        ),
        Index("idx_openeo_providers_owner", "tenant_id", "user_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False)
    user_id: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    backend_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    api_base_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    api_version: Mapped[str] = mapped_column(String(32), nullable=False)
    authentication_method: Mapped[str] = mapped_column(String(16), nullable=False)
    connection_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="unverified"
    )
    production: Mapped[bool | None] = mapped_column(Boolean)
    allow_non_production: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    capabilities_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    oidc_providers_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    oidc_provider_id: Mapped[str | None] = mapped_column(String(20))
    credential_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("credential_user_credentials.id", ondelete="SET NULL"),
        unique=True,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error_code: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )


class OpenEOAuthFlow(Base):
    __tablename__ = "openeo_oidc_flows"
    __table_args__ = (Index("idx_openeo_oidc_flows_expiry", "expires_at"),)

    state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    provider_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("openeo_providers.id", ondelete="CASCADE"),
        nullable=False,
    )
    tenant_id: Mapped[str] = mapped_column(String(128), nullable=False)
    user_id: Mapped[str] = mapped_column(String(128), nullable=False)
    encrypted_payload: Mapped[str] = mapped_column(Text, nullable=False)
    encrypted_dek: Mapped[str] = mapped_column(Text, nullable=False)
    key_id: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
