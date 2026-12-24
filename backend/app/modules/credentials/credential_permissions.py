from fastapi import HTTPException, status

from app.auth import Principal
from app.modules.credentials.credential_models import UserCredential


def require_owner(principal: Principal, credential: UserCredential) -> None:
    if credential.tenant_id != principal.tenant_id or credential.user_id != principal.user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credential not found",
        )


def require_role(principal: Principal, role: str = "credential-admin") -> None:
    if role not in principal.roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient credential permissions",
        )
