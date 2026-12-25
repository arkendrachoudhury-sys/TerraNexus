from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import Principal, get_current_principal
from app.database import get_db
from app.modules.credentials.credential_repository import CredentialRepository
from app.modules.credentials.credential_schemas import (
    CredentialCreate,
    CredentialResponse,
    CredentialTestResponse,
    CredentialUpdate,
)
from app.modules.credentials.credential_service import CredentialService
from app.modules.openeo.openeo_models import OpenEOProvider
from app.modules.openeo.openeo_service import OpenEOProviderService

router = APIRouter(prefix="/api/v1/credentials", tags=["credentials"])
db_dependency = Depends(get_db)
principal_dependency = Depends(get_current_principal)


@router.get("", response_model=list[CredentialResponse])
def list_credentials(
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> list:
    return CredentialRepository(db).list_for_owner(principal.tenant_id, principal.user_id)


@router.post("", response_model=CredentialResponse, status_code=201)
def create_credential(
    body: CredentialCreate,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> CredentialResponse:
    return CredentialService(db).create(
        principal,
        body.provider,
        body.secret,
        body.permissions,
    )


@router.patch("/{credential_id}", response_model=CredentialResponse)
def update_credential(
    credential_id: UUID,
    body: CredentialUpdate,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> CredentialResponse:
    return CredentialService(db).update(
        principal,
        credential_id,
        body.secret,
        body.permissions,
        body.status,
    )


@router.delete("/{credential_id}", status_code=204)
def delete_credential(
    credential_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> None:
    CredentialService(db).delete(principal, credential_id)


@router.post("/{credential_id}/test", response_model=CredentialTestResponse)
def test_credential(
    credential_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> CredentialTestResponse:
    provider = db.scalar(
        select(OpenEOProvider)
        .where(OpenEOProvider.credential_id == credential_id)
        .where(OpenEOProvider.tenant_id == principal.tenant_id)
        .where(OpenEOProvider.user_id == principal.user_id)
    )
    if provider is None:
        CredentialService(db).test_connectivity(principal, credential_id)
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Connectivity testing is not implemented for this credential provider",
        )
    verified = OpenEOProviderService(db).verify_provider(principal, provider.id)
    return CredentialTestResponse(
        verification_status=verified.connection_status,
        verified_at=verified.last_verified_at,
        message="The openEO backend accepted the saved credentials.",
    )
