from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.auth import Principal, get_current_principal
from app.database import get_db
from app.modules.openeo.openeo_schemas import (
    OpenEOConnectionStatus,
    OpenEOJobCreate,
    OpenEOJobCreated,
    OpenEOOIDCStartRequest,
    OpenEOOIDCStartResponse,
    OpenEOProcessGraphRequest,
    OpenEOProviderCreate,
    OpenEOProviderResponse,
    OpenEOResourceCreated,
    OpenEOServiceCreate,
)
from app.modules.openeo.openeo_service import OpenEOProviderService

router = APIRouter(prefix="/api/v1/openeo", tags=["openEO"])
db_dependency = Depends(get_db)
principal_dependency = Depends(get_current_principal)


@router.get("/providers", response_model=list[OpenEOProviderResponse])
def list_providers(
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> list:
    return OpenEOProviderService(db).list_providers(principal)


@router.post(
    "/providers",
    response_model=OpenEOProviderResponse,
    status_code=201,
)
def create_provider(
    body: OpenEOProviderCreate,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> OpenEOProviderResponse:
    return OpenEOProviderService(db).create_provider(principal, body)


@router.delete("/providers/{provider_id}", status_code=204)
def delete_provider(
    provider_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> None:
    OpenEOProviderService(db).delete_provider(principal, provider_id)


@router.post(
    "/providers/{provider_id}/verify",
    response_model=OpenEOProviderResponse,
)
def verify_provider(
    provider_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> OpenEOProviderResponse:
    return OpenEOProviderService(db).verify_provider(principal, provider_id)


@router.post(
    "/providers/{provider_id}/oidc/authorize",
    response_model=OpenEOOIDCStartResponse,
)
def start_oidc_authorization(
    provider_id: UUID,
    body: OpenEOOIDCStartRequest,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> OpenEOOIDCStartResponse:
    authorization_url = OpenEOProviderService(db).start_oidc_authorization(
        principal,
        provider_id,
        body.provider_id,
    )
    return OpenEOOIDCStartResponse(authorization_url=authorization_url)


@router.get("/oidc/callback", include_in_schema=False)
def oidc_callback(
    state: str | None = Query(default=None, min_length=16, max_length=512),
    code: str | None = Query(default=None, min_length=1, max_length=4096),
    error: str | None = Query(default=None, max_length=256),
    db: Session = db_dependency,
) -> HTMLResponse:
    if not state or not code or error:
        return _oidc_result_page(False)
    OpenEOProviderService(db).complete_oidc_callback(state, code)
    return _oidc_result_page(True)


@router.get("/providers/{provider_id}/collections")
def list_collections(
    provider_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).collections(principal, provider_id)


@router.get("/providers/{provider_id}/collections/{collection_id}")
def get_collection(
    provider_id: UUID,
    collection_id: str,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).collection(principal, provider_id, collection_id)


@router.get("/providers/{provider_id}/processes")
def list_processes(
    provider_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).processes(principal, provider_id)


@router.post("/providers/{provider_id}/validation")
def validate_process_graph(
    provider_id: UUID,
    body: OpenEOProcessGraphRequest,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).validate_process_graph(
        principal,
        provider_id,
        body.process_graph,
    )


@router.get("/providers/{provider_id}/jobs")
def list_jobs(
    provider_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).jobs(principal, provider_id)


@router.post(
    "/providers/{provider_id}/jobs",
    response_model=OpenEOJobCreated,
    status_code=201,
)
def create_job(
    provider_id: UUID,
    body: OpenEOJobCreate,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> OpenEOJobCreated:
    return OpenEOJobCreated(
        **OpenEOProviderService(db).create_job(principal, provider_id, body)
    )


@router.get("/providers/{provider_id}/jobs/{job_id}")
def get_job(
    provider_id: UUID,
    job_id: str,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).job(principal, provider_id, job_id)


@router.post("/providers/{provider_id}/jobs/{job_id}/start")
def start_job(
    provider_id: UUID,
    job_id: str,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict[str, str]:
    return OpenEOProviderService(db).start_job(principal, provider_id, job_id)


@router.delete("/providers/{provider_id}/jobs/{job_id}/processing")
def cancel_job(
    provider_id: UUID,
    job_id: str,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict[str, str]:
    return OpenEOProviderService(db).cancel_job(principal, provider_id, job_id)


@router.get("/providers/{provider_id}/jobs/{job_id}/results")
def get_job_results(
    provider_id: UUID,
    job_id: str,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).job_results(principal, provider_id, job_id)


@router.get("/providers/{provider_id}/service-types")
def get_service_types(
    provider_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).service_types(principal, provider_id)


@router.get("/providers/{provider_id}/services")
def list_services(
    provider_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).services(principal, provider_id)


@router.post(
    "/providers/{provider_id}/services",
    response_model=OpenEOJobCreated,
    status_code=201,
)
def create_service(
    provider_id: UUID,
    body: OpenEOServiceCreate,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> OpenEOResourceCreated:
    return OpenEOResourceCreated(
        **OpenEOProviderService(db).create_service(principal, provider_id, body)
    )


@router.get("/providers/{provider_id}/services/{service_id}")
def get_service(
    provider_id: UUID,
    service_id: str,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> dict:
    return OpenEOProviderService(db).service(principal, provider_id, service_id)


@router.get("/providers/{provider_id}/connection-status", response_model=OpenEOConnectionStatus)
def get_connection_status(
    provider_id: UUID,
    db: Session = db_dependency,
    principal: Principal = principal_dependency,
) -> OpenEOConnectionStatus:
    provider = OpenEOProviderService(db).get_provider(principal, provider_id)
    message = {
        "unverified": "Credentials are saved but have not been verified.",
        "verified": "The openEO backend accepted the saved credentials.",
        "verification_failed": "The last connection verification failed.",
        "auth_required": "Sign in to the openEO backend again.",
    }.get(provider.connection_status, "Connection status is unknown.")
    return OpenEOConnectionStatus(
        provider_id=provider.id,
        connection_status=provider.connection_status,
        last_verified_at=provider.last_verified_at,
        message=message,
    )


def _oidc_result_page(success: bool) -> HTMLResponse:
    if success:
        title = "openEO sign-in complete"
        message = "You can return to TerraNexus and refresh the provider status."
    else:
        title = "openEO sign-in not completed"
        message = "Return to TerraNexus and try the provider sign-in again."
    return HTMLResponse(
        f"<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">"
        f"<title>{title}</title><body><h1>{title}</h1><p>{message}</p></body></html>"
    )
