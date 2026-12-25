# openEO Provider

TerraNexus treats openEO as an Earth Observation processing provider, separate
from basemap sources such as OpenStreetMap. The integration discovers and
uses a remote openEO backend; it does not implement raster processing in the
browser.

## Supported capabilities

The provider negotiates the API URL through `/.well-known/openeo` when the
backend advertises it, then reads the backend capabilities document. It
supports openEO API 1.0.x through 1.3.x and checks the advertised endpoint
methods before each operation. Unsupported API versions and unavailable
operations are reported explicitly.

Supported operations include:

- Provider registration, capability/version discovery and connection status.
- Collection listing and metadata retrieval; process discovery and remote
  process-graph validation.
- Batch-job creation, status/list retrieval, start, cancellation and result
  retrieval.
- Secondary-service discovery and creation.
- Preservation of openEO resource links, including `self`, `alternate`,
  `about` and `canonical` relations, titles and media types.

The GIS map accepts only HTTPS XYZ tile templates from openEO secondary
services. GeoTIFF and other result assets remain downloadable resources;
MapLibre does not directly render those files. No output is represented as a
scientific observation or as locally validated analysis.

## Authentication and credential handling

Basic authentication uses the openEO `GET /credentials/basic` endpoint and
stores its returned bearer token for subsequent API calls. OIDC is preferred:
TerraNexus discovers the backend's OIDC providers, uses Authorization Code
with PKCE, validates the state, nonce, issuer, audience and signed ID token,
and refreshes access tokens when the issuer returns a refresh token. The
connection is marked verified only after an authenticated collection request
succeeds.

Provider secrets and tokens are encrypted using the existing user-credential
service. API responses never return saved values; the credential reference is
masked. “Saved” and “verified” are distinct states. A failed verification
does not report success.

The current application requires a TerraNexus bearer token with the
`credential-admin` role for provider management. The interactive TerraNexus
sign-in/token-issuance flow is not yet implemented; without that token the UI
reports the authentication requirement instead of simulating a connection.
Generic credentials that are not linked to an openEO provider do not have a
connectivity implementation.

## Configuration

Configure these values in the backend environment. `.env.example` contains
placeholders only.

| Variable | Purpose |
| --- | --- |
| `CREDENTIAL_MASTER_KEY` | Base64-encoded 32-byte encryption key for stored credentials. Keep private and back it up securely. |
| `CREDENTIAL_KEY_ID` | Identifier for the active credential-encryption key. |
| `OPENEO_TIMEOUT_SECONDS` | Per-request timeout in seconds (1–120; default 15). |
| `OPENEO_ALLOWED_HOSTS` | Optional comma-separated exact hostnames for administrator-approved private openEO backends. Empty by default. |
| `OPENEO_OIDC_REDIRECT_URI` | Exact public HTTPS API callback URI registered with the OIDC client, for example `https://api.example.com/api/v1/openeo/oidc/callback`. |
| `CORS_ORIGINS` | Comma-separated exact frontend origins when the API is hosted on a different origin. |
| `VITE_API_URL` | Frontend API origin; leave blank when Vercel routes `/api/v1/*` to the same-origin API function. |

Use the callback URL exactly as configured in the OIDC client. Ensure API
access logs redact query strings on `/api/v1/openeo/oidc/callback`, which
contains the authorization code and state. Do not put backend secrets in
`VITE_*` variables.

Provider URLs and advertised API/OIDC endpoints must use HTTPS. TerraNexus
rejects redirects from backend API requests, rejects non-public DNS addresses
by default, and validates external resource-link schemes and literal IP
addresses before exposing links. `OPENEO_ALLOWED_HOSTS` bypasses the public-DNS
check for an exact configured hostname; configure it only for reviewed
endpoints. Network-level egress controls are still required because DNS can
change between validation and connection. A Vercel function cannot reach a
private network unless the deployment has an explicitly supported network
path to it.

## Deployment

The frontend and FastAPI API can use the repository's existing Vercel
configuration. Set the environment values in the Vercel project or the
separately hosted backend, not in source control. For same-origin Vercel API
routing, leave `VITE_API_URL` blank. If frontend and API are on different
origins, set `VITE_API_URL` to the HTTPS API origin and add the exact frontend
origin to backend `CORS_ORIGINS`.

Apply the database migration before enabling the provider:

```powershell
cd backend
alembic upgrade head
```

The API requires the managed PostgreSQL/PostGIS database and the credential
encryption key. Vercel's API function is intended for bounded stateless
requests; openEO batch processing runs on the remote provider. Do not run
large scientific processing in the browser or in the Vercel request handler.
See [Vercel deployment](./deployment/VERCEL_DEPLOYMENT.md) for the platform's
general deployment requirements.

## Limitations

- Provider capabilities gate operations. A backend that does not advertise an
  operation returns an explicit unsupported-capability response.
- Browser login to TerraNexus and user token issuance are not implemented.
- Only Basic and the advertised OIDC Authorization Code + PKCE flow are
  supported. Other authentication methods are not emulated.
- MapLibre overlays require a provider-published HTTPS XYZ service. Direct
  rendering of GeoTIFF, WMS, or arbitrary raster formats is not implemented.
- External resources remain hosted by their providers. Their availability,
  licensing, provenance and scientific quality are not independently
  guaranteed by TerraNexus.
