from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

ALLOWED_PERMISSIONS = frozenset({"read", "write"})


class CredentialCreate(BaseModel):
    provider: str = Field(min_length=2, max_length=64)
    secret: str = Field(min_length=8, max_length=4096)
    permissions: list[str] = Field(default_factory=lambda: ["read"])


class CredentialUpdate(BaseModel):
    secret: str | None = Field(default=None, min_length=8, max_length=4096)
    permissions: list[str] | None = None
    status: str | None = None


class CredentialResponse(BaseModel):
    id: UUID
    provider: str
    key_reference: str
    status: str
    permissions: list[str]
    created_at: datetime
    updated_at: datetime
    rotated_at: datetime | None
    last_used_at: datetime | None


class CredentialTestResponse(BaseModel):
    verification_status: str
    verified_at: datetime | None
    message: str
