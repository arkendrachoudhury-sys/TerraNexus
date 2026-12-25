"""Add openEO provider registrations and encrypted OIDC flow state.

Revision ID: 0003_openeo_providers
Revises: 0002_user_credentials
Create Date: 2026-12-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_openeo_providers"
down_revision: str | None = "0002_user_credentials"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "UPDATE credential_user_credentials "
        "SET key_reference = '********' "
        "WHERE key_reference <> '********'"
    )
    op.create_table(
        "openeo_providers",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("user_id", sa.String(128), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("backend_url", sa.String(1024), nullable=False),
        sa.Column("api_base_url", sa.String(1024), nullable=False),
        sa.Column("api_version", sa.String(32), nullable=False),
        sa.Column("authentication_method", sa.String(16), nullable=False),
        sa.Column(
            "connection_status",
            sa.String(24),
            nullable=False,
            server_default="unverified",
        ),
        sa.Column("production", sa.Boolean()),
        sa.Column("allow_non_production", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "capabilities_json",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'{}'::json"),
        ),
        sa.Column(
            "oidc_providers_json",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'::json"),
        ),
        sa.Column("oidc_provider_id", sa.String(20)),
        sa.Column(
            "credential_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("credential_user_credentials.id", ondelete="SET NULL"),
            unique=True,
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True)),
        sa.Column("last_error_code", sa.String(128)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "authentication_method IN ('basic', 'oidc')",
            name="ck_openeo_providers_authentication_method",
        ),
        sa.CheckConstraint(
            "connection_status IN "
            "('unverified', 'verified', 'verification_failed', 'auth_required')",
            name="ck_openeo_providers_connection_status",
        ),
    )
    op.create_index(
        "idx_openeo_providers_owner",
        "openeo_providers",
        ["tenant_id", "user_id"],
    )
    op.create_table(
        "openeo_oidc_flows",
        sa.Column("state_hash", sa.String(64), primary_key=True, nullable=False),
        sa.Column(
            "provider_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("openeo_providers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("user_id", sa.String(128), nullable=False),
        sa.Column("encrypted_payload", sa.Text(), nullable=False),
        sa.Column("encrypted_dek", sa.Text(), nullable=False),
        sa.Column("key_id", sa.String(128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("idx_openeo_oidc_flows_expiry", "openeo_oidc_flows", ["expires_at"])


def downgrade() -> None:
    op.drop_index("idx_openeo_oidc_flows_expiry", table_name="openeo_oidc_flows")
    op.drop_table("openeo_oidc_flows")
    op.drop_index("idx_openeo_providers_owner", table_name="openeo_providers")
    op.drop_table("openeo_providers")
