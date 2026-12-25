# Vercel Deployment

## Project layout

- Vercel repository root: repository root.
- Frontend build: `frontend/` to `frontend/dist`.
- Serverless API entry: `api/index.py`.
- API routes: `/health`, `/ready`, `/api/v1/*`, `/docs` and
  `/openapi.json`.
- All other routes are rewritten to `frontend/dist/index.html`.

## Required services

The FastAPI function is suitable for light stateless endpoints only. A
managed PostgreSQL/PostGIS database is required for `/ready` and credential
storage. Redis, MinIO/S3, GDAL/Rasterio jobs and large scientific processing
remain separate persistent or worker infrastructure.

## Environment

Set public and private values only in Vercel environment settings:

- `VITE_API_URL`: normally blank for same-origin routing.
- `DATABASE_URL`: managed PostgreSQL/PostGIS connection string.
- `CORS_ORIGINS`: exact HTTPS preview and production origins.
- `JWT_SECRET`: independent random signing secret.
- `CREDENTIAL_MASTER_KEY`: base64-encoded 32-byte key.
- `CREDENTIAL_KEY_ID`: active key identifier.

Do not place private values in `VITE_*` variables.

## Deployment commands

Install Vercel CLI only when GitHub integration is unavailable:

```powershell
npm install --global vercel
vercel login
vercel
```

Production deployment:

```powershell
vercel --prod
```

## Verified deployment state

- Vercel project: `terranexus`
- Public production URL: https://terranexus-phi.vercel.app
- Preview URL: https://terranexus-nff38p29q-acs-projects-dc98a426.vercel.app
- Frontend: HTTP 200 through the public production URL.
- API health: `/health` returns `status: ok`.
- API readiness: `/ready` reports `not_ready` until a managed
  PostgreSQL/PostGIS `DATABASE_URL` is configured.
- Vercel Authentication was disabled to permit public access.
- GitHub repository connection was established by Vercel.

Production deployment and external account changes require explicit owner
approval. GitHub-native Vercel integration is preferred.
