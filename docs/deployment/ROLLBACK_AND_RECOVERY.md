# Rollback and Recovery

## Application rollback

In Vercel, restore the last known-good production deployment and promote it
again. Do not delete the replacement deployment until the rollback is
verified.

## API and database rollback

Restore database migrations or data only from an approved backup procedure.
Do not drop or recreate existing PostGIS volumes. If an external API
deployment fails, roll it back to the previous container/function revision
and keep the last-known-good frontend origin in CORS configuration.

## Secret recovery

If a secret is exposed, stop publication, revoke or rotate it at the provider,
remove it from logs and source history where authorized, and notify the
repository owner. Never include the secret value in incident documentation.
