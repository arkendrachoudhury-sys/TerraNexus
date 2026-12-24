from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import Principal, get_current_principal
from app.database import get_db
from app.modules.credentials.credential_repository import CredentialRepository
from app.modules.credentials.credential_schemas import (
    CredentialCreate,
    CredentialResponse,
    CredentialUpdate,
)
from app.modules.credentials.credential_service import CredentialService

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


@router.post("/{credential_id}/test", status_code=501)
def test_credential(
    credential_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> None:
    CredentialService(db).test_connectivity(principal, credential_id)
