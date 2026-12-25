# Production Checklist

- Owner approval is recorded for public deployment and external provisioning.
- Branch is isolated and deployment paths contain no unrelated dirty files.
- Frontend dependencies are installed from the lockfile.
- Frontend lint, tests and production build pass.
- Backend Ruff and pytest pass.
- Secret and staged-diff scans report no credentials or private datasets.
- Preview frontend loads over HTTPS.
- `/health` returns `ok`.
- `/ready` reports database/PostGIS availability only after infrastructure is
  actually configured.
- CORS contains exact approved origins.
- No private values are present in frontend or source code.
- Rollback procedure is reviewed.
- Independent PR review is completed before production merge.

## Current evidence

- Frontend responds anonymously at https://terranexus-phi.vercel.app.
- `/health` returns `{"status":"ok","service":"terranexus-api"}`.
- `/ready` is explicitly not ready because no production
  PostgreSQL/PostGIS `DATABASE_URL` is configured.
