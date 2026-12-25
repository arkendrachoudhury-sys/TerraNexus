from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.database import settings
from app.modules.credentials.credential_router import router as credentials_router
from app.modules.openeo.openeo_client import OpenEOBackendError
from app.modules.openeo.openeo_router import router as openeo_router

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="API foundation for the TerraNexus geospatial platform.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(credentials_router)
app.include_router(openeo_router)


@app.exception_handler(OpenEOBackendError)
def handle_openeo_backend_error(
    request: Request,
    exc: OpenEOBackendError,
) -> JSONResponse:
    del request
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "detail": exc.message},
    )


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "terranexus-api"}


@app.get("/ready", tags=["system"])
def ready() -> dict[str, str]:
    engine = None
    try:
        engine = create_engine(settings.database_url)
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            connection.execute(text("SELECT PostGIS_Version()"))
    except (SQLAlchemyError, RuntimeError, OSError):
        return {
            "status": "not_ready",
            "service": "terranexus-api",
            "database": "unavailable",
            "detail": "database connection or PostGIS readiness check failed",
        }
    finally:
        if engine is not None:
            engine.dispose()

    return {
        "status": "ready",
        "service": "terranexus-api",
        "database": "connected",
    }


@app.get("/api/v1/capabilities", tags=["system"])
def capabilities() -> dict[str, object]:
    return {
        "platform": "TerraNexus",
        "status": "foundation",
        "capabilities": {
            "map_workspace": "frontend preview",
            "openeo_provider": "openEO API provider with authenticated discovery and batch processing",
            "stac_catalogue": "planned",
            "raster_processing": "planned",
            "vector_processing": "planned",
            "analysis_jobs": "planned",
            "openeo_batch_jobs": "provider-backed remote batch processing",
        },
        "notice": "Planned capabilities are not yet implemented.",
    }
