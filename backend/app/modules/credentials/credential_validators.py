import re

from fastapi import HTTPException, status

from app.modules.credentials.credential_schemas import ALLOWED_PERMISSIONS

PROVIDER_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")


def validate_provider(provider: str) -> str:
    normalized = provider.strip().lower()
    if not PROVIDER_PATTERN.fullmatch(normalized):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provider must contain lowercase letters, numbers, hyphens, or underscores",
        )
    return normalized


def validate_permissions(permissions: list[str]) -> list[str]:
    unknown = sorted(set(permissions) - ALLOWED_PERMISSIONS)
    if unknown:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Unsupported credential permissions",
        )
    return sorted(set(permissions))
