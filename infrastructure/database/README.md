# Database infrastructure

PostgreSQL/PostGIS configuration and initialization remain under
`infrastructure/postgres/`. Preserve existing database volumes and datasets.
Database migrations belong to the backend migration system; never drop data
volumes as part of routine development.
