from __future__ import annotations

import base64
import json
import socket
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.auth import Principal
from app.database import settings
from app.modules.credentials.credential_encryption import CredentialEncryption
from app.modules.credentials.credential_models import CredentialAuditEvent, UserCredential
from app.modules.openeo.openeo_client import OpenEOBackendClient, OpenEOBackendError
from app.modules.openeo.openeo_links import add_safe_resource_links, safe_external_url
from app.modules.openeo.openeo_models import OpenEOAuthFlow, OpenEOProvider
from app.modules.openeo.openeo_schemas import OpenEOProviderCreate
from app.modules.openeo.openeo_service import OpenEOProviderService

BACKEND_URL = "https://openeo.example/api"
API_URL = "https://openeo.example/api/v1"
PUBLIC_ADDRESS = "93.184.216.34"


@pytest.fixture
def db_session():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    CredentialAuditEvent.__table__.create(engine)
    UserCredential.__table__.create(engine)
    OpenEOProvider.__table__.create(engine)
    OpenEOAuthFlow.__table__.create(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def public_dns(monkeypatch):
    def resolve(host: str, port: int, **kwargs):
        return [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                (PUBLIC_ADDRESS, port),
            )
        ]

    monkeypatch.setattr(socket, "getaddrinfo", resolve)


@pytest.fixture
def encryption_settings(monkeypatch):
    monkeypatch.setattr(
        settings,
        "credential_master_key",
        base64.b64encode(b"k" * 32).decode("ascii"),
    )
    monkeypatch.setattr(settings, "credential_key_id", "test-key")
    monkeypatch.setattr(settings, "openeo_timeout_seconds", 5)


def principal(user_id: str = "user-1", tenant_id: str = "tenant-1") -> Principal:
    return Principal(
        user_id=user_id,
        tenant_id=tenant_id,
        roles=frozenset({"credential-admin"}),
    )


def capabilities(*, production: bool = True) -> dict:
    return {
        "api_version": "1.3.0",
        "backend_version": "test",
        "production": production,
        "endpoints": [
            {"path": "/collections", "methods": ["GET"]},
            {"path": "/collections/{collection_id}", "methods": ["GET"]},
            {"path": "/processes", "methods": ["GET"]},
            {"path": "/validation", "methods": ["POST"]},
            {"path": "/jobs", "methods": ["GET", "POST"]},
            {"path": "/jobs/{job_id}", "methods": ["GET"]},
            {
                "path": "/jobs/{job_id}/results",
                "methods": ["GET", "POST", "DELETE"],
            },
            {"path": "/service_types", "methods": ["GET"]},
            {"path": "/services", "methods": ["GET", "POST"]},
            {"path": "/services/{service_id}", "methods": ["GET"]},
        ],
    }


def provider_create_body(**overrides) -> OpenEOProviderCreate:
    data = {
        "name": "Research openEO",
        "backend_url": BACKEND_URL,
        "authentication_method": "basic",
        "username": "researcher",
        "password": "do-not-return-this-password",
    }
    data.update(overrides)
    return OpenEOProviderCreate(**data)


def discovery_handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/api/.well-known/openeo":
        return httpx.Response(
            200,
            json={
                "versions": [
                    {
                        "url": API_URL,
                        "api_version": "1.3.0",
                        "production": True,
                    },
                    {
                        "url": "https://openeo.example/api/v9",
                        "api_version": "2.0.0",
                        "production": True,
                    },
                ]
            },
        )
    if request.url.path == "/api/v1":
        return httpx.Response(200, json=capabilities())
    return httpx.Response(404, json={"code": "NotFound"})


def test_discovery_selects_supported_api_and_refuses_unsafe_redirects(public_dns):
    discovery = OpenEOBackendClient.discover(
        BACKEND_URL,
        allow_non_production=False,
        transport=httpx.MockTransport(discovery_handler),
    )
    assert discovery.api_base_url == API_URL
    assert discovery.api_version == "1.3.0"
    assert discovery.production is True
    assert discovery.supported_operations["/jobs/{job_id}/results"] == [
        "GET",
        "POST",
        "DELETE",
    ]

    redirect_transport = httpx.MockTransport(
        lambda request: httpx.Response(
            302,
            headers={"Location": "https://unsafe.example/"},
        )
    )
    with (
        OpenEOBackendClient(API_URL, "1.3.0", transport=redirect_transport) as client,
        pytest.raises(OpenEOBackendError, match="will not follow"),
    ):
        client.get_collections("token")


def test_nonproduction_backend_requires_explicit_confirmation(public_dns):
    def nonproduction_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/.well-known/openeo":
            return httpx.Response(
                200,
                json={
                    "versions": [
                        {
                            "url": API_URL,
                            "api_version": "1.3.0",
                            "production": False,
                        }
                    ]
                },
            )
        return httpx.Response(200, json=capabilities(production=False))

    with pytest.raises(OpenEOBackendError, match="Confirm"):
        OpenEOBackendClient.discover(
            BACKEND_URL,
            allow_non_production=False,
            transport=httpx.MockTransport(nonproduction_handler),
        )


def test_provider_registration_and_basic_verification_are_truthful(
    db_session,
    encryption_settings,
    public_dns,
):
    observed = []

    def handler(request: httpx.Request) -> httpx.Response:
        observed.append(request)
        if request.url.path in {"/api/.well-known/openeo"}:
            return discovery_handler(request)
        if request.url.path == "/api/v1":
            return httpx.Response(200, json=capabilities())
        if request.url.path == "/api/v1/credentials/basic":
            expected_credentials = base64.b64encode(
                b"researcher:do-not-return-this-password"
            ).decode("ascii")
            assert request.headers["Authorization"] == f"Basic {expected_credentials}"
            return httpx.Response(200, json={"access_token": "provider-access-token"})
        if request.url.path == "/api/v1/collections":
            assert request.headers["Authorization"] == "Bearer provider-access-token"
            return httpx.Response(
                200,
                json={"collections": [], "links": []},
            )
        return httpx.Response(404, json={"code": "NotFound"})

    service = OpenEOProviderService(
        db_session,
        client_transport=httpx.MockTransport(handler),
    )
    provider = service.create_provider(principal(), provider_create_body())

    assert provider.connection_status == "unverified"
    credential = db_session.get(UserCredential, provider.credential_id)
    assert credential is not None
    assert credential.key_reference == "********"
    assert "do-not-return-this-password" not in credential.encrypted_payload

    verified = service.verify_provider(principal(), provider.id)
    assert verified.connection_status == "verified"
    assert verified.last_verified_at is not None
    stored = json.loads(service.credential_service.decrypt_owned(principal(), credential))
    assert stored["password"] == "do-not-return-this-password"
    assert stored["access_token"] == "provider-access-token"
    assert {request.url.path for request in observed} >= {
        "/api/.well-known/openeo",
        "/api/v1",
        "/api/v1/credentials/basic",
        "/api/v1/collections",
    }


def test_credential_verification_fails_when_backend_rejects_basic_auth(
    db_session,
    encryption_settings,
    public_dns,
):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/.well-known/openeo":
            return discovery_handler(request)
        if request.url.path == "/api/v1":
            return httpx.Response(200, json=capabilities())
        if request.url.path == "/api/v1/credentials/basic":
            return httpx.Response(401, json={"code": "AuthenticationRequired"})
        return httpx.Response(404)

    service = OpenEOProviderService(
        db_session,
        client_transport=httpx.MockTransport(handler),
    )
    provider = service.create_provider(principal(), provider_create_body())

    with pytest.raises(OpenEOBackendError, match="rejected"):
        service.verify_provider(principal(), provider.id)

    db_session.refresh(provider)
    assert provider.connection_status == "verification_failed"
    assert provider.last_error_code == "BackendAuthenticationFailed"


def test_collection_process_discovery_and_graph_validation_use_openapi_version(
    public_dns,
):
    observed = []
    collection = {
        "id": "sentinel-2",
        "title": "Sentinel-2 L2A",
        "extent": {"spatial": {"bbox": [[-5, 35, 40, 70]]}},
        "links": [{"rel": "about", "href": "https://data.example/about"}],
    }
    process = {"id": "ndvi", "parameters": [{"name": "data"}]}

    def handler(request: httpx.Request) -> httpx.Response:
        observed.append(request)
        if request.url.path == "/api/v1/collections":
            return httpx.Response(200, json={"collections": [collection], "links": []})
        if request.url.path == "/api/v1/collections/sentinel-2":
            return httpx.Response(200, json=collection)
        if request.url.path == "/api/v1/processes":
            return httpx.Response(200, json={"processes": [process], "links": []})
        if request.url.path == "/api/v1/validation":
            return httpx.Response(200, json={"errors": []})
        return httpx.Response(404)

    with OpenEOBackendClient(
        API_URL,
        "1.3.0",
        transport=httpx.MockTransport(handler),
    ) as client:
        collections = client.get_collections("provider-token")
        collection_metadata = client.get_collection("provider-token", "sentinel-2")
        processes = client.get_processes("provider-token")
        validation = client.validate_process_graph(
            "provider-token",
            {"ndvi": {"process_id": "ndvi", "arguments": {}, "result": True}},
        )

    assert collections["collections"][0] == collection
    assert collection_metadata["links"][0]["rel"] == "about"
    assert processes["processes"][0] == process
    assert validation["errors"] == []
    assert all(request.headers["OpenEO-Version"] == "1.3.0" for request in observed)
    assert all(request.headers["Authorization"] == "Bearer provider-token" for request in observed)


def test_oidc_authorization_uses_state_nonce_and_pkce(
    db_session,
    encryption_settings,
    monkeypatch,
    public_dns,
):
    monkeypatch.setattr(
        settings,
        "openeo_oidc_redirect_uri",
        "https://terranexus.example/api/v1/openeo/oidc/callback",
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/.well-known/openeo":
            return httpx.Response(
                200,
                json={
                    "versions": [
                        {
                            "url": API_URL,
                            "api_version": "1.3.0",
                            "production": True,
                        }
                    ]
                },
            )
        if request.url.path == "/api/v1":
            return httpx.Response(200, json=capabilities())
        if request.url.path == "/api/v1/credentials/oidc":
            return httpx.Response(
                200,
                json={
                    "providers": [
                        {
                            "id": "test",
                            "issuer": "https://identity.example",
                            "title": "Test IdP",
                            "scopes": ["openid", "profile"],
                            "default_clients": [
                                {
                                    "id": "public-client",
                                    "grant_types": ["authorization_code+pkce"],
                                    "redirect_urls": [
                                        settings.openeo_oidc_redirect_uri
                                    ],
                                }
                            ],
                        }
                    ]
                },
            )
        if request.url.path == "/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json={
                    "issuer": "https://identity.example",
                    "authorization_endpoint": "https://identity.example/authorize",
                    "token_endpoint": "https://identity.example/token",
                    "jwks_uri": "https://identity.example/jwks",
                    "token_endpoint_auth_methods_supported": ["none"],
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )
        return httpx.Response(404, json={"code": "NotFound"})

    service = OpenEOProviderService(
        db_session,
        client_transport=httpx.MockTransport(handler),
    )
    provider = service.create_provider(
        principal(),
        provider_create_body(
            authentication_method="oidc",
            username=None,
            password=None,
        ),
    )
    authorization_url = service.start_oidc_authorization(
        principal(),
        provider.id,
        None,
    )
    query = parse_qs(urlsplit(authorization_url).query)

    assert urlsplit(authorization_url).netloc == "identity.example"
    assert query["client_id"] == ["public-client"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["scope"] == ["openid profile"]
    assert len(query["code_challenge"][0]) == 43
    assert query["state"][0]
    assert query["nonce"][0]
    flow = db_session.query(OpenEOAuthFlow).one()
    assert query["state"][0] not in flow.encrypted_payload
    assert query["nonce"][0] not in flow.encrypted_payload


def test_oidc_callback_validates_id_token_and_verifies_provider(
    db_session,
    encryption_settings,
    monkeypatch,
    public_dns,
):
    monkeypatch.setattr(
        settings,
        "openeo_oidc_redirect_uri",
        "https://terranexus.example/api/v1/openeo/oidc/callback",
    )
    signing_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_numbers = signing_key.public_key().public_numbers()

    def encode_integer(value: int) -> str:
        encoded = value.to_bytes((value.bit_length() + 7) // 8, "big")
        return base64.urlsafe_b64encode(encoded).decode("ascii").rstrip("=")

    advertised_provider = {
        "id": "test",
        "issuer": "https://identity.example",
        "title": "Test IdP",
        "scopes": ["openid", "profile"],
        "default_clients": [
            {
                "id": "public-client",
                "grant_types": ["authorization_code+pkce"],
                "redirect_urls": [settings.openeo_oidc_redirect_uri],
            }
        ],
    }
    now = int(datetime.now(UTC).timestamp())
    id_token = ""
    observed_code_verifier = []
    observed_refresh_requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/.well-known/openeo":
            return httpx.Response(
                200,
                json={
                    "versions": [
                        {
                            "url": API_URL,
                            "api_version": "1.3.0",
                            "production": True,
                        }
                    ]
                },
            )
        if request.url.path == "/api/v1":
            return httpx.Response(200, json=capabilities())
        if request.url.path == "/api/v1/credentials/oidc":
            return httpx.Response(200, json={"providers": [advertised_provider]})
        if request.url.path == "/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json={
                    "issuer": "https://identity.example",
                    "authorization_endpoint": "https://identity.example/authorize",
                    "token_endpoint": "https://identity.example/token",
                    "jwks_uri": "https://identity.example/jwks",
                    "token_endpoint_auth_methods_supported": ["none"],
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )
        if request.url.path == "/token":
            token_request = parse_qs(request.content.decode("ascii"))
            if token_request["grant_type"] == ["authorization_code"]:
                observed_code_verifier.append(token_request["code_verifier"][0])
                access_token = "oidc-access-token"
            else:
                observed_refresh_requests.append(token_request["refresh_token"][0])
                access_token = "refreshed-access-token"
            return httpx.Response(
                200,
                json={
                    "access_token": access_token,
                    "refresh_token": "oidc-refresh-token",
                    "expires_in": 3600,
                    "id_token": id_token if token_request["grant_type"] == ["authorization_code"] else None,
                },
            )
        if request.url.path == "/jwks":
            return httpx.Response(
                200,
                json={
                    "keys": [
                        {
                            "kid": "test-key",
                            "kty": "RSA",
                            "use": "sig",
                            "alg": "RS256",
                            "n": encode_integer(public_numbers.n),
                            "e": encode_integer(public_numbers.e),
                        }
                    ]
                },
            )
        if request.url.path == "/api/v1/collections":
            assert request.headers["Authorization"] in {
                "Bearer oidc-access-token",
                "Bearer refreshed-access-token",
            }
            return httpx.Response(200, json={"collections": [], "links": []})
        return httpx.Response(404, json={"code": "NotFound"})

    service = OpenEOProviderService(
        db_session,
        client_transport=httpx.MockTransport(handler),
    )
    provider = service.create_provider(
        principal(),
        provider_create_body(
            authentication_method="oidc",
            username=None,
            password=None,
        ),
    )
    authorization_url = service.start_oidc_authorization(
        principal(),
        provider.id,
        None,
    )
    query = parse_qs(urlsplit(authorization_url).query)
    flow = db_session.query(OpenEOAuthFlow).one()
    flow_encryption = CredentialEncryption(
        settings.credential_master_key,
        flow.key_id,
    )
    flow_payload = json.loads(
        flow_encryption.decrypt(
            flow.encrypted_payload,
            flow.encrypted_dek,
            b"terranexus-openeo-oidc-flow-v1:" + flow.state_hash.encode("ascii"),
        )
    )
    id_token = jwt.encode(
        {
            "iss": "https://identity.example",
            "aud": "public-client",
            "sub": "test-user",
            "iat": now,
            "exp": now + 300,
            "nonce": query["nonce"][0],
        },
        signing_key,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )

    verified = service.complete_oidc_callback(query["state"][0], "authorization-code")

    assert verified.connection_status == "verified"
    assert verified.last_verified_at is not None
    assert observed_code_verifier == [flow_payload["verifier"]]
    assert db_session.query(OpenEOAuthFlow).count() == 0
    credential = db_session.get(UserCredential, verified.credential_id)
    assert credential is not None
    saved = json.loads(service.credential_service.decrypt_owned(principal(), credential))
    assert saved["access_token"] == "oidc-access-token"
    assert saved["refresh_token"] == "oidc-refresh-token"

    saved["expires_at"] = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    service._save_secret_data(principal(), credential, saved)
    service.collections(principal(), verified.id)
    refreshed = json.loads(service.credential_service.decrypt_owned(principal(), credential))
    assert observed_refresh_requests == ["oidc-refresh-token"]
    assert refreshed["access_token"] == "refreshed-access-token"


def test_web_links_preserve_metadata_and_mark_unsafe_targets_unopenable():
    payload = {
        "links": [
            {"rel": "self", "href": "https://data.example/result.json"},
            {"rel": "alternate", "href": "https://data.example/result.html"},
            {"rel": "about", "href": "https://data.example/about"},
            {
                "rel": "canonical",
                "href": "https://data.example/result.json?signature=private",
                "title": "Canonical result",
                "type": "application/json",
            },
            {"rel": "about", "href": "javascript:alert(1)", "title": "Unsafe"},
            {"rel": "alternate", "href": "http://example.org/data"},
            {"rel": "self", "href": "https://127.0.0.1/private"},
        ],
        "assets": {
            "result.tif": {
                "href": "https://data.example/result.tif",
                "type": "image/tiff; application=geotiff",
            }
        },
    }
    result = add_safe_resource_links(payload, API_URL)

    assert result["links"][3]["rel"] == "canonical"
    assert [link["rel"] for link in result["links"][:4]] == [
        "self",
        "alternate",
        "about",
        "canonical",
    ]
    assert result["links"][3]["title"] == "Canonical result"
    assert result["links"][3]["type"] == "application/json"
    assert result["links"][3]["safe_href"] == payload["links"][3]["href"]
    assert result["links"][4]["safe_href"] is None
    assert result["links"][5]["safe_href"] is None
    assert result["links"][6]["safe_href"] is None
    assert result["assets"]["result.tif"]["safe_href"] == payload["assets"]["result.tif"]["href"]
    assert safe_external_url("https://user:pw@example.org/") is None


def test_batch_job_lifecycle_uses_official_start_cancel_and_result_paths(public_dns):
    observed = []

    def handler(request: httpx.Request) -> httpx.Response:
        observed.append((request.method, request.url.path))
        if request.method == "POST" and request.url.path == "/api/v1/jobs":
            return httpx.Response(
                201,
                headers={
                    "OpenEO-Identifier": "job-42",
                    "Location": "https://unsafe.example/redirect",
                },
            )
        if request.method == "POST" and request.url.path.endswith("/jobs/job-42/results"):
            return httpx.Response(202)
        if request.method == "DELETE" and request.url.path.endswith("/jobs/job-42/results"):
            return httpx.Response(204)
        if request.method == "GET" and request.url.path.endswith("/jobs/job-42/results"):
            return httpx.Response(
                200,
                json={
                    "assets": {
                        "ndvi.tif": {
                            "href": "https://data.example/ndvi.tif",
                            "type": "image/tiff; application=geotiff",
                            "roles": ["data"],
                        }
                    },
                    "links": [
                        {
                            "rel": "canonical",
                            "href": "https://data.example/collection.json",
                            "type": "application/json",
                            "title": "Result metadata",
                        }
                    ],
                },
            )
        return httpx.Response(404, json={"code": "NotFound"})

    with OpenEOBackendClient(
        API_URL,
        "1.3.0",
        transport=httpx.MockTransport(handler),
    ) as client:
        job_id, status_url = client.create_job(
            "provider-token",
            {"process": {"process_graph": {"load": {"process_id": "load_collection"}}}},
        )
        client.start_job("provider-token", job_id)
        client.cancel_job("provider-token", job_id)
        results = client.get_job_results("provider-token", job_id)

    assert job_id == "job-42"
    assert status_url == f"{API_URL}/jobs/job-42"
    assert ("POST", "/api/v1/jobs/job-42/results") in observed
    assert ("DELETE", "/api/v1/jobs/job-42/results") in observed
    assert ("GET", "/api/v1/jobs/job-42/results") in observed
    assert results["assets"]["ndvi.tif"]["type"] == "image/tiff; application=geotiff"
