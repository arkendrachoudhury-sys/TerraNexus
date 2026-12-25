# TerraNexus Cloud Architecture

## Edge/frontend tier

Vercel serves the built React application and static assets. The application
uses same-origin API routing by default. `VITE_API_URL` may point to an
approved external API origin.

## API tier

The initial Vercel Python function imports the existing FastAPI application.
It provides health, readiness, capabilities and credential endpoints. Heavy
GIS processing, file uploads and long-running jobs must remain out of
serverless function limits and run on persistent compute or workers.

## Data tier

- PostgreSQL/PostGIS: managed external database.
- Redis: managed broker/cache if async jobs are enabled.
- Object storage: managed S3-compatible service for datasets and outputs.
- GeoServer/TiTiler: separate services only if a future vertical slice requires
  OGC or COG tile delivery.

Do not migrate or delete local PostgreSQL or object-storage volumes during
cloud setup.
