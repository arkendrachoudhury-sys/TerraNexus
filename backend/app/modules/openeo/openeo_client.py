from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import dataclass
from typing import Any, Self
from urllib.parse import quote, urljoin, urlsplit, urlunsplit

import httpx

from app.database import settings

SUPPORTED_API_MAJOR = 1
SUPPORTED_API_MAX_MINOR = 3
_VERSION_PATTERN = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
_IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9_.~-]{1,255}$")


class OpenEOBackendError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


@dataclass(frozen=True)
class OpenEODiscovery:
    backend_url: str
    api_base_url: str
    api_version: str
    production: bool | None
    capabilities: dict[str, Any]
    supported_operations: dict[str, list[str]]


def _allowed_hosts() -> set[str]:
    return {
        host.strip().lower().rstrip(".")
        for host in settings.openeo_allowed_hosts.split(",")
        if host.strip()
    }


def validate_remote_url(
    value: str,
    *,
    allow_path_query: bool = False,
    resolve_host: bool = True,
) -> str:
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError("A valid HTTPS URL is required") from exc

    if (
        parsed.scheme != "https"
        or not hostname
        or parsed.username
        or parsed.password
        or parsed.fragment
        or (not allow_path_query and parsed.query)
    ):
        raise ValueError("Provider URLs must use HTTPS and cannot contain credentials")

    normalized_host = hostname.lower().rstrip(".")
    approved_hosts = _allowed_hosts()
    if normalized_host not in approved_hosts and resolve_host:
        try:
            results = socket.getaddrinfo(
                normalized_host,
                port or 443,
                type=socket.SOCK_STREAM,
            )
        except OSError as exc:
            raise ValueError("Provider hostname could not be resolved") from exc
        addresses = {result[4][0] for result in results}
        if not addresses:
            raise ValueError("Provider hostname could not be resolved")
        for address_text in addresses:
            try:
                address = ipaddress.ip_address(address_text)
            except ValueError as exc:
                raise ValueError("Provider hostname resolved to an invalid address") from exc
            if not address.is_global:
                raise ValueError("Provider URLs must resolve to public IP addresses")

    path = parsed.path.rstrip("/")
    return urlunsplit((parsed.scheme, parsed.netloc, path, parsed.query, parsed.fragment))


def _parse_api_version(value: Any) -> tuple[int, int, int] | None:
    if not isinstance(value, str):
        return None
    match = _VERSION_PATTERN.fullmatch(value)
    if not match:
        return None
    version = tuple(int(part) for part in match.groups())
    if version[0] != SUPPORTED_API_MAJOR or version[1] > SUPPORTED_API_MAX_MINOR:
        return None
    return version


class OpenEOBackendClient:
    def __init__(
        self,
        api_base_url: str,
        api_version: str = "",
        *,
        timeout_seconds: float | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.api_base_url = validate_remote_url(api_base_url)
        self.api_version = api_version
        self._owns_transport = transport is None
        self._http = httpx.Client(
            timeout=timeout_seconds or settings.openeo_timeout_seconds,
            follow_redirects=False,
            transport=transport,
        )

    def close(self) -> None:
        if self._owns_transport:
            self._http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @classmethod
    def discover(
        cls,
        backend_url: str,
        *,
        allow_non_production: bool,
        timeout_seconds: float | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> OpenEODiscovery:
        normalized_backend_url = validate_remote_url(backend_url)
        discovery_client = cls(
            normalized_backend_url,
            timeout_seconds=timeout_seconds,
            transport=transport,
        )
        try:
            well_known_url = urljoin(
                normalized_backend_url.rstrip("/") + "/",
                ".well-known/openeo",
            )
            selected_version: tuple[int, int, int] | None = None
            response = discovery_client._send(
                "GET",
                well_known_url,
                expected_statuses={200, 404, 405},
                include_api_version=False,
            )

            if response is not None and response.status_code == 200:
                discovery_body = discovery_client._json_object(response)
                versions = discovery_body.get("versions")
                if not isinstance(versions, list):
                    raise OpenEOBackendError(
                        502,
                        "InvalidDiscoveryResponse",
                        "openEO version discovery returned an invalid response",
                    )
                candidates = [
                    item
                    for item in versions
                    if isinstance(item, dict)
                    and _parse_api_version(item.get("api_version")) is not None
                    and isinstance(item.get("url"), str)
                ]
                production_candidates = [
                    item for item in candidates if item.get("production") is True
                ]
                selected_candidates = production_candidates or candidates
                selected_candidates.sort(
                    key=lambda item: _parse_api_version(item.get("api_version")) or (0, 0, 0),
                    reverse=True,
                )
                if not selected_candidates:
                    raise OpenEOBackendError(
                        501,
                        "UnsupportedApiVersion",
                        "The backend does not advertise an openEO API version supported by TerraNexus",
                    )
                selected = selected_candidates[0]
                selected_version = _parse_api_version(selected.get("api_version"))
                if selected.get("production") is not True and not allow_non_production:
                    raise OpenEOBackendError(
                        422,
                        "NonProductionBackend",
                        "Confirm that this non-production backend may be used before connecting",
                    )
                try:
                    api_base_url = validate_remote_url(selected["url"])
                except ValueError as exc:
                    raise OpenEOBackendError(
                        502,
                        "InvalidDiscoveryURL",
                        "openEO version discovery advertised an unsafe API URL",
                    ) from exc
            else:
                api_base_url = normalized_backend_url

            discovery_client.api_base_url = api_base_url
            capabilities_response = discovery_client._send(
                "GET",
                api_base_url,
                expected_statuses={200},
                include_api_version=False,
            )
            capabilities = discovery_client._json_object(capabilities_response)

            api_version = capabilities.get("api_version")
            capability_version = _parse_api_version(api_version)
            if capability_version is None:
                raise OpenEOBackendError(
                    501,
                    "UnsupportedApiVersion",
                    "The backend API version is missing or unsupported",
                )
            if selected_version is not None and capability_version != selected_version:
                raise OpenEOBackendError(
                    502,
                    "InconsistentApiVersion",
                    "The openEO version discovery and capabilities responses disagree",
                )
            if not isinstance(capabilities.get("endpoints"), list):
                raise OpenEOBackendError(
                    502,
                    "InvalidCapabilities",
                    "openEO capabilities did not include endpoint declarations",
                )
            production = capabilities.get("production")
            if production is not True and not allow_non_production:
                raise OpenEOBackendError(
                    422,
                    "NonProductionBackend",
                    "Confirm that this non-production backend may be used before connecting",
                )

            operations: dict[str, list[str]] = {}
            for endpoint in capabilities["endpoints"]:
                if not isinstance(endpoint, dict):
                    continue
                path = endpoint.get("path")
                methods = endpoint.get("methods")
                if isinstance(path, str) and isinstance(methods, list):
                    operations[path] = [
                        method.upper()
                        for method in methods
                        if isinstance(method, str)
                    ]

            return OpenEODiscovery(
                backend_url=normalized_backend_url,
                api_base_url=api_base_url,
                api_version=api_version,
                production=production if isinstance(production, bool) else None,
                capabilities=capabilities,
                supported_operations=operations,
            )
        finally:
            discovery_client.close()

    def _api_url(self, path: str) -> str:
        if path.startswith("https://"):
            return validate_remote_url(path, allow_path_query=True)
        return urljoin(self.api_base_url.rstrip("/") + "/", path.lstrip("/"))

    def _send(
        self,
        method: str,
        url: str,
        *,
        expected_statuses: set[int],
        token: str | None = None,
        basic_auth: httpx.BasicAuth | None = None,
        json_body: dict[str, Any] | None = None,
        form_body: dict[str, str] | None = None,
        include_api_version: bool = True,
    ) -> httpx.Response:
        validate_remote_url(url, allow_path_query=True)
        headers = {"Accept": "application/json"}
        if include_api_version and self.api_version:
            headers["OpenEO-Version"] = self.api_version
        if token:
            headers["Authorization"] = f"Bearer {token}"

        try:
            response = self._http.request(
                method,
                url,
                headers=headers,
                auth=basic_auth,
                json=json_body,
                data=form_body,
            )
        except httpx.TimeoutException as exc:
            raise OpenEOBackendError(
                504,
                "BackendTimeout",
                "The openEO backend request timed out",
            ) from exc
        except httpx.RequestError as exc:
            raise OpenEOBackendError(
                502,
                "BackendUnavailable",
                "The openEO backend could not be reached",
            ) from exc

        if 300 <= response.status_code < 400:
            raise OpenEOBackendError(
                502,
                "UnsafeRedirect",
                "The openEO backend returned a redirect that TerraNexus will not follow",
            )
        if response.status_code not in expected_statuses:
            code = "BackendRequestFailed"
            if response.status_code in {401, 403}:
                code = "BackendAuthenticationFailed"
            elif response.status_code == 404:
                code = "BackendResourceNotFound"
            elif response.status_code == 429:
                code = "BackendRateLimited"
            raise OpenEOBackendError(
                502 if response.status_code >= 500 or response.status_code in {401, 403} else response.status_code,
                code,
                f"The openEO backend rejected the request ({code})",
            )
        return response

    @staticmethod
    def _json_object(response: httpx.Response) -> dict[str, Any]:
        try:
            value = response.json()
        except ValueError as exc:
            raise OpenEOBackendError(
                502,
                "InvalidBackendResponse",
                "The openEO backend returned invalid JSON",
            ) from exc
        if not isinstance(value, dict):
            raise OpenEOBackendError(
                502,
                "InvalidBackendResponse",
                "The openEO backend returned an unexpected response",
            )
        return value

    def request_json(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        basic_auth: httpx.BasicAuth | None = None,
        json_body: dict[str, Any] | None = None,
        expected_statuses: set[int] | None = None,
    ) -> tuple[httpx.Response, dict[str, Any] | None]:
        expected = expected_statuses or {200}
        response = self._send(
            method,
            self._api_url(path),
            expected_statuses=expected,
            token=token,
            basic_auth=basic_auth,
            json_body=json_body,
        )
        if not response.content:
            return response, None
        return response, self._json_object(response)

    def request_external_json(
        self,
        method: str,
        url: str,
        *,
        json_body: dict[str, Any] | None = None,
        form_body: dict[str, str] | None = None,
        basic_auth: httpx.BasicAuth | None = None,
        expected_statuses: set[int] | None = None,
    ) -> tuple[httpx.Response, dict[str, Any] | None]:
        response = self._send(
            method,
            validate_remote_url(url, allow_path_query=True),
            expected_statuses=expected_statuses or {200},
            basic_auth=basic_auth,
            json_body=json_body,
            form_body=form_body,
            include_api_version=False,
        )
        if not response.content:
            return response, None
        return response, self._json_object(response)

    def list_oidc_providers(self) -> dict[str, Any]:
        _, body = self.request_json("GET", "credentials/oidc")
        if body is None or not isinstance(body.get("providers"), list):
            raise OpenEOBackendError(
                502,
                "InvalidOIDCResponse",
                "The openEO backend returned an invalid OIDC provider list",
            )
        for provider in body["providers"]:
            if (
                not isinstance(provider, dict)
                or not isinstance(provider.get("id"), str)
                or not re.fullmatch(r"[\w\d]{1,20}", provider["id"])
                or not isinstance(provider.get("issuer"), str)
                or not isinstance(provider.get("title"), str)
            ):
                raise OpenEOBackendError(
                    502,
                    "InvalidOIDCResponse",
                    "The openEO backend returned an invalid OIDC provider entry",
                )
        return body

    def authenticate_basic(self, username: str, password: str) -> str:
        _, body = self.request_json(
            "GET",
            "credentials/basic",
            basic_auth=httpx.BasicAuth(username, password),
        )
        token = body.get("access_token") if body else None
        if not isinstance(token, str) or not token:
            raise OpenEOBackendError(
                502,
                "InvalidAuthenticationResponse",
                "The openEO backend did not return an access token",
            )
        return token

    def get_collections(self, token: str) -> dict[str, Any]:
        _, body = self.request_json("GET", "collections", token=token)
        return body or {}

    def get_collection(self, token: str, collection_id: str) -> dict[str, Any]:
        _, body = self.request_json(
            "GET",
            f"collections/{quote(collection_id, safe='')}",
            token=token,
        )
        return body or {}

    def get_processes(self, token: str) -> dict[str, Any]:
        _, body = self.request_json("GET", "processes", token=token)
        return body or {}

    def validate_process_graph(
        self,
        token: str,
        process_graph: dict[str, Any],
    ) -> dict[str, Any]:
        _, body = self.request_json(
            "POST",
            "validation",
            token=token,
            json_body={"process_graph": process_graph},
        )
        if body is None or not isinstance(body.get("errors"), list):
            raise OpenEOBackendError(
                502,
                "InvalidValidationResponse",
                "The openEO backend returned an invalid process validation response",
            )
        return body

    def list_jobs(self, token: str) -> dict[str, Any]:
        _, body = self.request_json("GET", "jobs", token=token)
        return body or {}

    def create_job(
        self,
        token: str,
        body: dict[str, Any],
    ) -> tuple[str, str]:
        response, _ = self.request_json(
            "POST",
            "jobs",
            token=token,
            json_body=body,
            expected_statuses={201},
        )
        job_id = response.headers.get("OpenEO-Identifier")
        if not isinstance(job_id, str) or not _IDENTIFIER_PATTERN.fullmatch(job_id):
            raise OpenEOBackendError(
                502,
                "InvalidJobResponse",
                "The openEO backend did not return a valid job identifier",
            )
        return job_id, self._api_url(f"jobs/{quote(job_id, safe='')}")

    def get_job(self, token: str, job_id: str) -> dict[str, Any]:
        self._validate_identifier(job_id)
        _, body = self.request_json(
            "GET",
            f"jobs/{quote(job_id, safe='')}",
            token=token,
        )
        return body or {}

    def start_job(self, token: str, job_id: str) -> None:
        self._validate_identifier(job_id)
        self.request_json(
            "POST",
            f"jobs/{quote(job_id, safe='')}/results",
            token=token,
            expected_statuses={202},
        )

    def cancel_job(self, token: str, job_id: str) -> None:
        self._validate_identifier(job_id)
        self.request_json(
            "DELETE",
            f"jobs/{quote(job_id, safe='')}/results",
            token=token,
            expected_statuses={204},
        )

    def get_job_results(self, token: str, job_id: str) -> dict[str, Any]:
        self._validate_identifier(job_id)
        _, body = self.request_json(
            "GET",
            f"jobs/{quote(job_id, safe='')}/results",
            token=token,
        )
        return body or {}

    def get_service_types(self, token: str) -> dict[str, Any]:
        _, body = self.request_json("GET", "service_types", token=token)
        return body or {}

    def list_services(self, token: str) -> dict[str, Any]:
        _, body = self.request_json("GET", "services", token=token)
        return body or {}

    def create_service(
        self,
        token: str,
        body: dict[str, Any],
    ) -> tuple[str, str]:
        response, _ = self.request_json(
            "POST",
            "services",
            token=token,
            json_body=body,
            expected_statuses={201},
        )
        service_id = response.headers.get("OpenEO-Identifier")
        if not isinstance(service_id, str) or not _IDENTIFIER_PATTERN.fullmatch(service_id):
            raise OpenEOBackendError(
                502,
                "InvalidServiceResponse",
                "The openEO backend did not return a valid service identifier",
            )
        return service_id, self._api_url(f"services/{quote(service_id, safe='')}")

    def get_service(self, token: str, service_id: str) -> dict[str, Any]:
        self._validate_identifier(service_id)
        _, body = self.request_json(
            "GET",
            f"services/{quote(service_id, safe='')}",
            token=token,
        )
        return body or {}

    @staticmethod
    def _validate_identifier(identifier: str) -> None:
        if not _IDENTIFIER_PATTERN.fullmatch(identifier):
            raise OpenEOBackendError(
                422,
                "InvalidIdentifier",
                "The requested openEO resource identifier is invalid",
            )
