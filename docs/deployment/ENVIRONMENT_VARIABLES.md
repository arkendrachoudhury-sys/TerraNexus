# Deployment Environment Variables

## Frontend

| Name | Scope | Purpose |
|---|---|---|
| `VITE_API_URL` | preview, production | Optional external API origin. Leave empty for same-origin routing. |

Frontend variables are public. Never place credentials or private keys in
`VITE_*` values.

## Backend

| Name | Scope | Purpose |
|---|---|---|
| `DATABASE_URL` | preview, production | Managed PostgreSQL/PostGIS connection |
| `CORS_ORIGINS` | preview, production | Exact comma-separated HTTPS frontend origins |
| `JWT_SECRET` | preview, production | JWT signing secret |
| `CREDENTIAL_MASTER_KEY` | preview, production | Base64-encoded 32-byte credential envelope key |
| `CREDENTIAL_KEY_ID` | preview, production | Key identifier used for credential records |

Generate independent values per environment. Use placeholders in
`.env.example`; never copy live secrets into source control or logs.
