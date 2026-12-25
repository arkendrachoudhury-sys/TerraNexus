from __future__ import annotations

import base64
import hashlib
import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode, urljoin, urlsplit
from uuid import UUID, uuid4

import httpx
import jwt
from fastapi import HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.auth import Principal
from app.database import settings
from app.modules.credentials.credential_encryption import CredentialEncryption
from app.modules.credentials.credential_models import UserCredential
from app.modules.credentials.credential_permissions import require_role
from app.modules.credentials.credential_repository import CredentialRepository
from app.modules.credentials.credential_service import CredentialService
from app.modules.openeo.openeo_client import (
    OpenEOBackendClient,
    OpenEOBackendError,
    validate_remote_url,
)
from app.modules.openeo.openeo_links import add_safe_resource_links
from app.modules.openeo.openeo_models import OpenEOAuthFlow, OpenEOProvider
from app.modules.openeo.openeo_schemas import (
    OpenEOJobCreate,
    OpenEOProviderCreate,
    OpenEOServiceCreate,
)

_OIDC_FLOW_AAD_PREFIX = b"terranexus-openeo-oidc-flow-v1:"
_OIDC_SECRET_VERSION = 1


class OpenEOProviderService:
    def __init__(
        self,
        db: Session,
        *,
        client_transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.db = db
        self.credential_service = CredentialService(db)
        self.credential_repository = CredentialRepository(db)
        self.client_transport = client_transport

    def _require_owner(self, principal: Principal, provider_id: UUID) -> OpenEOProvider:
        require_role(principal)
        provider = self.db.scalar(
            select(OpenEOProvider)
            .where(OpenEOProvider.id == provider_id)
            .where(OpenEOProvider.tenant_id == principal.tenant_id)
            .where(OpenEOProvider.user_id == principal.user_id)
        )
        if provider is None:
            raise HTTPException(status_code=404, detail="openEO provider not found")
        return provider

    def list_providers(self, principal: Principal) -> list[OpenEOProvider]:
        require_role(principal)
        statement = (
            select(OpenEOProvider)
            .where(OpenEOProvider.tenant_id == principal.tenant_id)
            .where(OpenEOProvider.user_id == principal.user_id)
            .order_by(OpenEOProvider.created_at.desc())
        )
        return list(self.db.scalars(statement))

    def get_provider(self, principal: Principal, provider_id: UUID) -> OpenEOProvider:
        return self._require_owner(principal, provider_id)

    def create_provider(
        self,
        principal: Principal,
        body: OpenEOProviderCreate,
    ) -> OpenEOProvider:
        require_role(principal)
        try:
            discovery = OpenEOBackendClient.discover(
                body.backend_url,
                allow_non_production=body.allow_non_production,
                timeout_seconds=settings.openeo_timeout_seconds,
                transport=self.client_transport,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        oidc_providers: list[dict[str, Any]] = []
        selected_oidc_provider_id = body.oidc_provider_id
        if body.authentication_method == "oidc":
            with OpenEOBackendClient(
                discovery.api_base_url,
                discovery.api_version,
                timeout_seconds=settings.openeo_timeout_seconds,
                transport=self.client_transport,
            ) as client:
                provider_payload = client.list_oidc_providers()
            oidc_providers = provider_payload["providers"]
            if not oidc_providers:
                raise HTTPException(
                    status_code=501,
                    detail="This openEO backend does not advertise an OIDC provider",
                )
            if selected_oidc_provider_id is None:
                first_provider = oidc_providers[0]
                selected_oidc_provider_id = first_provider.get("id")
            if not any(item.get("id") == selected_oidc_provider_id for item in oidc_providers):
                raise HTTPException(
                    status_code=422,
                    detail="The selected OIDC provider is not advertised by this backend",
                )
            oidc_providers = add_safe_resource_links(
                oidc_providers,
                discovery.api_base_url,
            )

        provider_id = uuid4()
        credential_provider = f"openeo_{provider_id.hex}"
        if body.authentication_method == "basic":
            secret_data: dict[str, Any] = {
                "version": _OIDC_SECRET_VERSION,
                "method": "basic",
                "username": body.username,
                "password": body.password,
            }
        else:
            secret_data = {
                "version": _OIDC_SECRET_VERSION,
                "method": "oidc",
                "client_id": body.client_id,
                "client_secret": body.client_secret,
            }

        provider = OpenEOProvider(
            id=provider_id,
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
            name=body.name.strip(),
            backend_url=discovery.backend_url,
            api_base_url=discovery.api_base_url,
            api_version=discovery.api_version,
            authentication_method=body.authentication_method,
            connection_status="unverified",
            production=discovery.production,
            allow_non_production=body.allow_non_production,
            capabilities_json={
                "title": discovery.capabilities.get("title"),
                "description": discovery.capabilities.get("description"),
                "operations": discovery.supported_operations,
            },
            oidc_providers_json=oidc_providers,
            oidc_provider_id=selected_oidc_provider_id,
        )

        with self.db.begin():
            self.db.add(provider)
            self.db.flush()
            credential = self.credential_service.create(
                principal,
                credential_provider,
                json.dumps(secret_data, separators=(",", ":"), sort_keys=True),
                ["read"],
                commit=False,
            )
            provider.credential_id = credential.id
        self.db.refresh(provider)
        return provider

    def delete_provider(self, principal: Principal, provider_id: UUID) -> None:
        provider = self._require_owner(principal, provider_id)
        credential = (
            self.credential_repository.get_for_owner(
                provider.credential_id,
                principal.tenant_id,
                principal.user_id,
            )
            if provider.credential_id
            else None
        )
        if credential is not None:
            provider.credential_id = None
        self.db.execute(delete(OpenEOAuthFlow).where(OpenEOAuthFlow.provider_id == provider.id))
        self.db.delete(provider)
        self.db.commit()
        if credential is not None:
            self.credential_service.delete(principal, credential.id)

    def _credential(
        self,
        principal: Principal,
        provider: OpenEOProvider,
    ) -> UserCredential:
        if provider.credential_id is None:
            raise HTTPException(
                status_code=409,
                detail="No saved credentials are linked to this openEO provider",
            )
        credential = self.credential_repository.get_for_owner(
            provider.credential_id,
            principal.tenant_id,
            principal.user_id,
        )
        if credential is None:
            raise HTTPException(
                status_code=409,
                detail="Saved provider credentials are unavailable",
            )
        return credential

    def _secret_data(
        self,
        principal: Principal,
        provider: OpenEOProvider,
    ) -> tuple[UserCredential, dict[str, Any]]:
        credential = self._credential(principal, provider)
        try:
            value = json.loads(self.credential_service.decrypt_owned(principal, credential))
        except (json.JSONDecodeError, TypeError) as exc:
            raise HTTPException(
                status_code=500,
                detail="Stored openEO credentials are invalid",
            ) from exc
        if not isinstance(value, dict) or value.get("version") != _OIDC_SECRET_VERSION:
            raise HTTPException(
                status_code=500,
                detail="Stored openEO credentials are invalid",
            )
        return credential, value

    def _save_secret_data(
        self,
        principal: Principal,
        credential: UserCredential,
        value: dict[str, Any],
        *,
        commit: bool = True,
    ) -> None:
        self.credential_service.replace_secret(
            principal,
            credential,
            json.dumps(value, separators=(",", ":"), sort_keys=True),
            commit=commit,
        )

    def _client(self, provider: OpenEOProvider) -> OpenEOBackendClient:
        return OpenEOBackendClient(
            provider.api_base_url,
            provider.api_version,
            timeout_seconds=settings.openeo_timeout_seconds,
            transport=self.client_transport,
        )

    @staticmethod
    def _require_operation(
        provider: OpenEOProvider,
        path: str,
        method: str,
    ) -> None:
        operations = provider.capabilities_json.get("operations", {})
        methods = operations.get(path, []) if isinstance(operations, dict) else []
        if method.upper() not in methods:
            raise HTTPException(
                status_code=501,
                detail=f"The openEO backend does not advertise {method.upper()} {path}",
            )

    def _get_access_token(
        self,
        principal: Principal,
        provider: OpenEOProvider,
    ) -> str:
        credential, secret_data = self._secret_data(principal, provider)
        token = secret_data.get("access_token")
        if provider.authentication_method == "basic":
            if not isinstance(token, str) or not token:
                raise HTTPException(
                    status_code=409,
                    detail="Verify the saved Basic credentials before using this provider",
                )
            return token

        if not isinstance(token, str) or not token:
            raise HTTPException(
                status_code=409,
                detail="Complete OIDC sign-in before using this provider",
            )
        expires_at_text = secret_data.get("expires_at")
        if not isinstance(expires_at_text, str):
            return token
        try:
            expires_at = datetime.fromisoformat(expires_at_text)
        except ValueError:
            raise HTTPException(
                status_code=500,
                detail="Stored openEO token expiration is invalid",
            ) from None
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at > datetime.now(UTC) + timedelta(seconds=60):
            return token

        refresh_token = secret_data.get("refresh_token")
        if not isinstance(refresh_token, str) or not refresh_token:
            provider.connection_status = "auth_required"
            provider.last_error_code = "TokenExpired"
            self.db.commit()
            raise HTTPException(
                status_code=409,
                detail="The openEO access token expired; sign in again",
            )

        try:
            refreshed = self._refresh_oidc_token(secret_data, refresh_token)
        except OpenEOBackendError as exc:
            provider.connection_status = "auth_required"
            provider.last_error_code = exc.code
            self.db.commit()
            raise HTTPException(status_code=502, detail=exc.message) from exc
        secret_data.update(refreshed)
        if "expires_at" not in refreshed:
            secret_data.pop("expires_at", None)
        self._save_secret_data(principal, credential, secret_data)
        return secret_data["access_token"]

    def verify_provider(
        self,
        principal: Principal,
        provider_id: UUID,
    ) -> OpenEOProvider:
        provider = self._require_owner(principal, provider_id)
        self._require_operation(provider, "/collections", "GET")
        credential, secret_data = self._secret_data(principal, provider)
        try:
            with self._client(provider) as client:
                if provider.authentication_method == "basic":
                    username = secret_data.get("username")
                    password = secret_data.get("password")
                    if not isinstance(username, str) or not isinstance(password, str):
                        raise HTTPException(
                            status_code=409,
                            detail="Saved Basic credentials are incomplete",
                        )
                    token = client.authenticate_basic(username, password)
                else:
                    token = secret_data.get("access_token")
                    if not isinstance(token, str) or not token:
                        raise HTTPException(
                            status_code=409,
                            detail="Complete OIDC sign-in before verifying this provider",
                        )
                client.get_collections(token)
        except OpenEOBackendError as exc:
            provider.connection_status = "verification_failed"
            provider.last_error_code = exc.code
            self.db.commit()
            raise

        if provider.authentication_method == "basic":
            secret_data["access_token"] = token
            self._save_secret_data(principal, credential, secret_data, commit=False)
        provider.connection_status = "verified"
        provider.last_verified_at = datetime.now(UTC)
        provider.last_error_code = None
        self.db.commit()
        self.db.refresh(provider)
        return provider

    def start_oidc_authorization(
        self,
        principal: Principal,
        provider_id: UUID,
        requested_provider_id: str | None,
    ) -> str:
        provider = self._require_owner(principal, provider_id)
        if provider.authentication_method != "oidc":
            raise HTTPException(
                status_code=409,
                detail="This provider is not configured for OIDC authentication",
            )
        redirect_uri = settings.openeo_oidc_redirect_uri
        if not redirect_uri:
            raise HTTPException(
                status_code=503,
                detail="OPENEO_OIDC_REDIRECT_URI must be configured before OIDC sign-in",
            )
        try:
            redirect_uri = validate_remote_url(
                redirect_uri,
                allow_path_query=True,
                resolve_host=False,
            )
        except ValueError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        selected_id = requested_provider_id or provider.oidc_provider_id
        oidc_provider = next(
            (
                item
                for item in provider.oidc_providers_json
                if item.get("id") == selected_id
            ),
            None,
        )
        if oidc_provider is None:
            raise HTTPException(
                status_code=422,
                detail="The selected OIDC provider is not available",
            )
        issuer = oidc_provider.get("issuer")
        if not isinstance(issuer, str) or issuer.endswith("/"):
            raise HTTPException(
                status_code=502,
                detail="The openEO backend advertised an invalid OIDC issuer",
            )
        try:
            issuer = validate_remote_url(issuer, resolve_host=True)
        except ValueError as exc:
            raise HTTPException(
                status_code=502,
                detail="The openEO backend advertised an unsafe OIDC issuer",
            ) from exc
        _, secret_data = self._secret_data(principal, provider)
        metadata_url = urljoin(issuer.rstrip("/") + "/", ".well-known/openid-configuration")
        with self._client(provider) as client:
            _, metadata = client.request_external_json("GET", metadata_url)
        if metadata is None or metadata.get("issuer") != issuer:
            raise HTTPException(
                status_code=502,
                detail="The OIDC issuer metadata did not match the advertised issuer",
            )
        authorization_endpoint = metadata.get("authorization_endpoint")
        token_endpoint = metadata.get("token_endpoint")
        jwks_uri = metadata.get("jwks_uri")
        if not all(isinstance(item, str) for item in (authorization_endpoint, token_endpoint, jwks_uri)):
            raise HTTPException(
                status_code=502,
                detail="The OIDC issuer metadata is incomplete",
            )
        try:
            authorization_endpoint = validate_remote_url(
                authorization_endpoint,
                allow_path_query=True,
            )
            token_endpoint = validate_remote_url(token_endpoint, allow_path_query=True)
            jwks_uri = validate_remote_url(jwks_uri, allow_path_query=True)
        except ValueError as exc:
            raise HTTPException(
                status_code=502,
                detail="The OIDC issuer advertised an unsafe endpoint URL",
            ) from exc

        client_id = secret_data.get("client_id")
        if not isinstance(client_id, str) or not client_id:
            default_clients = oidc_provider.get("default_clients", [])
            for default_client in default_clients:
                if not isinstance(default_client, dict):
                    continue
                grants = default_client.get("grant_types", [])
                redirect_urls = default_client.get("redirect_urls", [])
                if (
                    "authorization_code+pkce" in grants
                    and redirect_uri in redirect_urls
                    and isinstance(default_client.get("id"), str)
                ):
                    client_id = default_client["id"]
                    break
        if not isinstance(client_id, str) or not client_id:
            raise HTTPException(
                status_code=422,
                detail="Configure an OIDC client ID whose redirect URL matches OPENEO_OIDC_REDIRECT_URI",
            )

        scopes = oidc_provider.get("scopes")
        if not isinstance(scopes, list):
            scopes = ["openid"]
        scope_values = [scope for scope in scopes if isinstance(scope, str)]
        if "openid" not in scope_values:
            raise HTTPException(
                status_code=502,
                detail="The openEO OIDC provider did not advertise the required openid scope",
            )
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        verifier = _base64url(secrets.token_bytes(32))
        challenge = _base64url(hashlib.sha256(verifier.encode("ascii")).digest())
        state_hash = hashlib.sha256(state.encode("ascii")).hexdigest()
        expires_at = datetime.now(UTC) + timedelta(minutes=10)
        flow_payload = {
            "nonce": nonce,
            "verifier": verifier,
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "issuer": issuer,
            "token_endpoint": token_endpoint,
            "jwks_uri": jwks_uri,
            "token_endpoint_auth_methods_supported": metadata.get(
                "token_endpoint_auth_methods_supported",
                ["client_secret_basic"],
            ),
            "id_token_signing_alg_values_supported": metadata.get(
                "id_token_signing_alg_values_supported",
                ["RS256"],
            ),
            "oidc_provider_id": selected_id,
        }
        flow_encryption = CredentialEncryption(
            settings.credential_master_key,
            settings.credential_key_id,
        )
        encrypted_payload, encrypted_dek, _ = flow_encryption.encrypt(
            json.dumps(flow_payload, separators=(",", ":"), sort_keys=True),
            _OIDC_FLOW_AAD_PREFIX + state_hash.encode("ascii"),
        )
        flow = OpenEOAuthFlow(
            state_hash=state_hash,
            provider_id=provider.id,
            tenant_id=principal.tenant_id,
            user_id=principal.user_id,
            encrypted_payload=encrypted_payload,
            encrypted_dek=encrypted_dek,
            key_id=settings.credential_key_id,
            expires_at=expires_at,
        )
        self.db.add(flow)
        self.db.commit()

        query: dict[str, str] = {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "scope": " ".join(scope_values),
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
        auth_params = oidc_provider.get("authorization_parameters")
        if isinstance(auth_params, dict):
            for key, value in auth_params.items():
                if (
                    isinstance(key, str)
                    and isinstance(value, (str, int, float))
                    and key not in query
                ):
                    query[key] = str(value)
        delimiter = "&" if urlsplit(authorization_endpoint).query else "?"
        return f"{authorization_endpoint}{delimiter}{urlencode(query)}"

    def complete_oidc_callback(
        self,
        state: str,
        code: str,
    ) -> OpenEOProvider:
        state_hash = hashlib.sha256(state.encode("utf-8")).hexdigest()
        flow = self.db.get(OpenEOAuthFlow, state_hash)
        if (
            flow is None
            or flow.consumed_at is not None
            or (
                flow.expires_at.replace(tzinfo=UTC)
                if flow.expires_at.tzinfo is None
                else flow.expires_at
            )
            <= datetime.now(UTC)
        ):
            raise HTTPException(
                status_code=400,
                detail="OIDC sign-in state is invalid or expired",
            )
        flow_encryption = CredentialEncryption(
            settings.credential_master_key,
            flow.key_id,
        )
        try:
            flow_payload = json.loads(
                flow_encryption.decrypt(
                    flow.encrypted_payload,
                    flow.encrypted_dek,
                    _OIDC_FLOW_AAD_PREFIX + state_hash.encode("ascii"),
                )
            )
        except (json.JSONDecodeError, TypeError) as exc:
            raise HTTPException(
                status_code=500,
                detail="Stored OIDC sign-in state is invalid",
            ) from exc
        provider = self.db.get(OpenEOProvider, flow.provider_id)
        if (
            provider is None
            or provider.tenant_id != flow.tenant_id
            or provider.user_id != flow.user_id
        ):
            raise HTTPException(status_code=404, detail="openEO provider not found")
        principal = Principal(
            user_id=flow.user_id,
            tenant_id=flow.tenant_id,
            roles=frozenset({"credential-admin"}),
        )
        credential, secret_data = self._secret_data(principal, provider)
        consumed_at = datetime.now(UTC)
        result = self.db.execute(
            update(OpenEOAuthFlow)
            .where(OpenEOAuthFlow.state_hash == state_hash)
            .where(OpenEOAuthFlow.consumed_at.is_(None))
            .where(OpenEOAuthFlow.expires_at > consumed_at)
            .values(consumed_at=consumed_at)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            self.db.rollback()
            raise HTTPException(
                status_code=400,
                detail="OIDC sign-in state is invalid, expired, or already used",
            )
        self.db.delete(flow)
        self.db.commit()

        token_response = self._exchange_oidc_code(flow_payload, code, secret_data)
        self._verify_oidc_id_token(flow_payload, token_response)
        access_token = token_response.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise OpenEOBackendError(
                502,
                "InvalidOIDCTokenResponse",
                "The OIDC token endpoint did not return an access token",
            )
        with self._client(provider) as client:
            client.get_collections(access_token)

        secret_data["access_token"] = access_token
        refresh_token = token_response.get("refresh_token")
        if isinstance(refresh_token, str) and refresh_token:
            secret_data["refresh_token"] = refresh_token
        else:
            secret_data.pop("refresh_token", None)
        expires_in = token_response.get("expires_in")
        if isinstance(expires_in, (int, float)) and expires_in > 0:
            secret_data["expires_at"] = (
                datetime.now(UTC) + timedelta(seconds=float(expires_in))
            ).isoformat()
        else:
            secret_data.pop("expires_at", None)
        secret_data["issuer"] = flow_payload["issuer"]
        secret_data["client_id"] = flow_payload["client_id"]
        secret_data["oidc_provider_id"] = flow_payload["oidc_provider_id"]
        self._save_secret_data(principal, credential, secret_data, commit=False)
        provider.oidc_provider_id = flow_payload["oidc_provider_id"]
        provider.connection_status = "verified"
        provider.last_verified_at = datetime.now(UTC)
        provider.last_error_code = None
        self.db.commit()
        self.db.refresh(provider)
        return provider

    def _exchange_oidc_code(
        self,
        flow_payload: dict[str, Any],
        code: str,
        secret_data: dict[str, Any],
    ) -> dict[str, Any]:
        client_id = flow_payload["client_id"]
        client_secret = secret_data.get("client_secret")
        body = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": flow_payload["redirect_uri"],
            "client_id": client_id,
            "code_verifier": flow_payload["verifier"],
        }
        auth: httpx.BasicAuth | None = None
        if isinstance(client_secret, str) and client_secret:
            auth_methods = flow_payload.get("token_endpoint_auth_methods_supported")
            if not isinstance(auth_methods, list):
                auth_methods = []
            if "client_secret_basic" in auth_methods or not auth_methods:
                auth = httpx.BasicAuth(client_id, client_secret)
                body.pop("client_id")
            elif "client_secret_post" in auth_methods:
                body["client_secret"] = client_secret
            else:
                raise OpenEOBackendError(
                    501,
                    "UnsupportedOIDCClientAuthentication",
                    "The OIDC issuer does not support a configured client authentication method",
                )
        with self._client_from_oidc_issuer(flow_payload["issuer"]) as client:
            _, token_response = client.request_external_json(
                "POST",
                flow_payload["token_endpoint"],
                form_body=body,
                basic_auth=auth,
            )
        if token_response is None:
            raise OpenEOBackendError(
                502,
                "InvalidOIDCTokenResponse",
                "The OIDC token endpoint returned an empty response",
            )
        return token_response

    def _refresh_oidc_token(
        self,
        secret_data: dict[str, Any],
        refresh_token: str,
    ) -> dict[str, Any]:
        issuer = secret_data.get("issuer")
        client_id = secret_data.get("client_id")
        if not isinstance(issuer, str) or not isinstance(client_id, str):
            raise OpenEOBackendError(
                502,
                "InvalidOIDCConfiguration",
                "Stored OIDC configuration is incomplete",
            )
        issuer = validate_remote_url(issuer)
        metadata_url = urljoin(issuer.rstrip("/") + "/", ".well-known/openid-configuration")
        with self._client_from_oidc_issuer(issuer) as client:
            _, metadata = client.request_external_json("GET", metadata_url)
            if metadata is None or not isinstance(metadata.get("token_endpoint"), str):
                raise OpenEOBackendError(
                    502,
                    "InvalidOIDCMetadata",
                    "The OIDC issuer metadata is incomplete",
                )
            token_endpoint = validate_remote_url(
                metadata["token_endpoint"],
                allow_path_query=True,
            )
            request_body = {
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": client_id,
            }
            client_secret = secret_data.get("client_secret")
            auth = None
            if isinstance(client_secret, str) and client_secret:
                auth_methods = metadata.get("token_endpoint_auth_methods_supported", [])
                if "client_secret_basic" in auth_methods or not auth_methods:
                    auth = httpx.BasicAuth(client_id, client_secret)
                    request_body.pop("client_id")
                elif "client_secret_post" in auth_methods:
                    request_body["client_secret"] = client_secret
                else:
                    raise OpenEOBackendError(
                        501,
                        "UnsupportedOIDCClientAuthentication",
                        "The OIDC issuer does not support a configured client authentication method",
                    )
            _, response = client.request_external_json(
                "POST",
                token_endpoint,
                form_body=request_body,
                basic_auth=auth,
            )
        if response is None or not isinstance(response.get("access_token"), str):
            raise OpenEOBackendError(
                502,
                "InvalidOIDCTokenResponse",
                "The OIDC issuer did not return a refreshed access token",
            )
        result: dict[str, Any] = {
            "access_token": response["access_token"],
        }
        updated_refresh = response.get("refresh_token")
        result["refresh_token"] = (
            updated_refresh if isinstance(updated_refresh, str) else refresh_token
        )
        expires_in = response.get("expires_in")
        if isinstance(expires_in, (int, float)) and expires_in > 0:
            result["expires_at"] = (
                datetime.now(UTC) + timedelta(seconds=float(expires_in))
            ).isoformat()
        return result

    def _verify_oidc_id_token(
        self,
        flow_payload: dict[str, Any],
        token_response: dict[str, Any],
    ) -> None:
        id_token = token_response.get("id_token")
        if not isinstance(id_token, str) or not id_token:
            raise OpenEOBackendError(
                502,
                "InvalidOIDCTokenResponse",
                "The OIDC token endpoint did not return an ID token",
            )
        try:
            token_header = jwt.get_unverified_header(id_token)
            algorithm = token_header.get("alg")
            supported_algorithms = flow_payload.get(
                "id_token_signing_alg_values_supported",
                ["RS256"],
            )
            if (
                not isinstance(supported_algorithms, list)
                or not isinstance(algorithm, str)
                or algorithm == "none"
                or algorithm not in supported_algorithms
            ):
                raise OpenEOBackendError(
                    502,
                    "InvalidOIDCIDToken",
                    "The OIDC ID token uses an unsupported signing algorithm",
                )
            with self._client_from_oidc_issuer(flow_payload["issuer"]) as client:
                _, jwks = client.request_external_json("GET", flow_payload["jwks_uri"])
            keys = jwks.get("keys") if jwks else None
            if not isinstance(keys, list):
                raise OpenEOBackendError(
                    502,
                    "InvalidOIDCJWKS",
                    "The OIDC issuer returned an invalid signing-key set",
                )
            key_id = token_header.get("kid")
            matching_key = next(
                (
                    key
                    for key in keys
                    if isinstance(key, dict) and key.get("kid") == key_id
                ),
                None,
            )
            if matching_key is None:
                raise OpenEOBackendError(
                    502,
                    "InvalidOIDCIDToken",
                    "The OIDC signing key was not found",
                )
            signing_key = jwt.PyJWK.from_dict(matching_key, algorithm=algorithm).key
            claims = jwt.decode(
                id_token,
                signing_key,
                algorithms=[algorithm],
                audience=flow_payload["client_id"],
                issuer=flow_payload["issuer"],
                options={"require": ["exp", "iat", "iss", "sub", "aud", "nonce"]},
            )
            if claims.get("nonce") != flow_payload["nonce"]:
                raise OpenEOBackendError(
                    502,
                    "InvalidOIDCNonce",
                    "The OIDC ID token did not match the sign-in request",
                )
        except OpenEOBackendError:
            raise
        except (jwt.PyJWTError, TypeError, ValueError) as exc:
            raise OpenEOBackendError(
                502,
                "InvalidOIDCIDToken",
                "The OIDC ID token could not be verified",
            ) from exc

    def _client_from_oidc_issuer(self, issuer: str) -> OpenEOBackendClient:
        return OpenEOBackendClient(
            issuer,
            timeout_seconds=settings.openeo_timeout_seconds,
            transport=self.client_transport,
        )

    def _with_token(
        self,
        principal: Principal,
        provider_id: UUID,
        path: str,
        method: str,
        operation: Any,
    ) -> Any:
        provider = self._require_owner(principal, provider_id)
        if provider.connection_status != "verified":
            raise HTTPException(
                status_code=409,
                detail="Verify or sign in to this openEO provider before continuing",
            )
        self._require_operation(provider, path, method)
        token = self._get_access_token(principal, provider)
        with self._client(provider) as client:
            result = operation(client, token, provider)
        if isinstance(result, dict):
            return add_safe_resource_links(result, provider.api_base_url)
        return result

    def collections(self, principal: Principal, provider_id: UUID) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/collections",
            "GET",
            lambda client, token, provider: client.get_collections(token),
        )

    def collection(
        self,
        principal: Principal,
        provider_id: UUID,
        collection_id: str,
    ) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/collections/{collection_id}",
            "GET",
            lambda client, token, provider: client.get_collection(token, collection_id),
        )

    def processes(self, principal: Principal, provider_id: UUID) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/processes",
            "GET",
            lambda client, token, provider: client.get_processes(token),
        )

    def validate_process_graph(
        self,
        principal: Principal,
        provider_id: UUID,
        process_graph: dict[str, Any],
    ) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/validation",
            "POST",
            lambda client, token, provider: client.validate_process_graph(
                token,
                process_graph,
            ),
        )

    def jobs(self, principal: Principal, provider_id: UUID) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/jobs",
            "GET",
            lambda client, token, provider: client.list_jobs(token),
        )

    def create_job(
        self,
        principal: Principal,
        provider_id: UUID,
        body: OpenEOJobCreate,
    ) -> dict[str, str]:
        def create(client: OpenEOBackendClient, token: str, provider: OpenEOProvider) -> dict[str, str]:
            request: dict[str, Any] = {
                "process": {"process_graph": body.process_graph},
            }
            if body.title is not None:
                request["title"] = body.title
            if body.description is not None:
                request["description"] = body.description
            if body.plan is not None:
                request["plan"] = body.plan
            if body.budget is not None:
                request["budget"] = body.budget
            job_id, _ = client.create_job(token, request)
            return {
                "id": job_id,
                "status_url": f"/api/v1/openeo/providers/{provider.id}/jobs/{job_id}",
            }

        return self._with_token(
            principal,
            provider_id,
            "/jobs",
            "POST",
            create,
        )

    def job(
        self,
        principal: Principal,
        provider_id: UUID,
        job_id: str,
    ) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/jobs/{job_id}",
            "GET",
            lambda client, token, provider: client.get_job(token, job_id),
        )

    def start_job(
        self,
        principal: Principal,
        provider_id: UUID,
        job_id: str,
    ) -> dict[str, str]:
        self._with_token(
            principal,
            provider_id,
            "/jobs/{job_id}/results",
            "POST",
            lambda client, token, provider: (
                client.start_job(token, job_id) or {"status": "queued"}
            ),
        )
        return {"status": "start_requested"}

    def cancel_job(
        self,
        principal: Principal,
        provider_id: UUID,
        job_id: str,
    ) -> dict[str, str]:
        self._with_token(
            principal,
            provider_id,
            "/jobs/{job_id}/results",
            "DELETE",
            lambda client, token, provider: (
                client.cancel_job(token, job_id) or {"status": "cancelled"}
            ),
        )
        return {"status": "cancellation_requested"}

    def job_results(
        self,
        principal: Principal,
        provider_id: UUID,
        job_id: str,
    ) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/jobs/{job_id}/results",
            "GET",
            lambda client, token, provider: client.get_job_results(token, job_id),
        )

    def service_types(self, principal: Principal, provider_id: UUID) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/service_types",
            "GET",
            lambda client, token, provider: client.get_service_types(token),
        )

    def services(self, principal: Principal, provider_id: UUID) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/services",
            "GET",
            lambda client, token, provider: client.list_services(token),
        )

    def create_service(
        self,
        principal: Principal,
        provider_id: UUID,
        body: OpenEOServiceCreate,
    ) -> dict[str, str]:
        def create(client: OpenEOBackendClient, token: str, provider: OpenEOProvider) -> dict[str, str]:
            request: dict[str, Any] = {
                "type": body.service_type,
                "process": {"process_graph": body.process_graph},
                "configuration": body.configuration,
            }
            if body.title is not None:
                request["title"] = body.title
            if body.description is not None:
                request["description"] = body.description
            if body.plan is not None:
                request["plan"] = body.plan
            if body.budget is not None:
                request["budget"] = body.budget
            service_id, _ = client.create_service(token, request)
            return {
                "id": service_id,
                "status_url": f"/api/v1/openeo/providers/{provider.id}/services/{service_id}",
            }

        return self._with_token(
            principal,
            provider_id,
            "/services",
            "POST",
            create,
        )

    def service(
        self,
        principal: Principal,
        provider_id: UUID,
        service_id: str,
    ) -> dict[str, Any]:
        return self._with_token(
            principal,
            provider_id,
            "/services/{service_id}",
            "GET",
            lambda client, token, provider: client.get_service(token, service_id),
        )


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")
