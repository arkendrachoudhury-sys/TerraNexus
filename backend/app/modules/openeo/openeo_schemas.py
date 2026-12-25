from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class OpenEOProviderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    backend_url: str = Field(min_length=8, max_length=1024)
    authentication_method: Literal["basic", "oidc"]
    allow_non_production: bool = False
    username: str | None = Field(default=None, min_length=1, max_length=256)
    password: str | None = Field(default=None, min_length=1, max_length=4096)
    oidc_provider_id: str | None = Field(default=None, min_length=1, max_length=20)
    client_id: str | None = Field(default=None, min_length=1, max_length=512)
    client_secret: str | None = Field(default=None, min_length=1, max_length=4096)

    @model_validator(mode="after")
    def validate_authentication_fields(self) -> OpenEOProviderCreate:
        if not self.name.strip():
            raise ValueError("Provider name cannot be blank")
        if self.authentication_method == "basic":
            if not self.username or not self.password:
                raise ValueError("Basic authentication requires a username and password")
            if self.oidc_provider_id or self.client_id or self.client_secret:
                raise ValueError("OIDC settings are only valid for OIDC authentication")
        elif self.username or self.password:
            raise ValueError("Basic credentials are only valid for Basic authentication")
        return self


class OpenEOProviderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    backend_url: str
    api_base_url: str
    api_version: str
    authentication_method: str
    connection_status: str
    production: bool | None
    capabilities_json: dict[str, Any]
    oidc_providers_json: list[dict[str, Any]]
    oidc_provider_id: str | None
    last_verified_at: datetime | None
    last_error_code: str | None
    created_at: datetime
    updated_at: datetime


class OpenEOProcessGraphRequest(BaseModel):
    process_graph: dict[str, Any] = Field(min_length=1)


class OpenEOJobCreate(OpenEOProcessGraphRequest):
    title: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=4096)
    plan: str | None = Field(default=None, max_length=255)
    budget: float | None = Field(default=None, ge=0)


class OpenEOServiceCreate(OpenEOProcessGraphRequest):
    service_type: str = Field(min_length=1, max_length=128)
    title: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None, max_length=4096)
    configuration: dict[str, Any] = Field(default_factory=dict)
    plan: str | None = Field(default=None, max_length=255)
    budget: float | None = Field(default=None, ge=0)


class OpenEOJobCreated(BaseModel):
    id: str
    status_url: str


class OpenEOResourceCreated(BaseModel):
    id: str
    status_url: str


class OpenEOOIDCStartRequest(BaseModel):
    provider_id: str | None = Field(default=None, min_length=1, max_length=20)


class OpenEOOIDCStartResponse(BaseModel):
    authorization_url: str


class OpenEOConnectionStatus(BaseModel):
    provider_id: UUID
    connection_status: str
    last_verified_at: datetime | None
    message: str
