from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    load_dotenv(repo_root / ".env", override=False)
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print(
            "PostGIS check requires DATABASE_URL in the environment or repository .env.",
            file=sys.stderr,
        )
        return 2

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.begin() as connection:
            postgis_version = connection.execute(
                text("SELECT PostGIS_Full_Version()")
            ).scalar_one()
            connection.execute(
                text(
                    "CREATE TEMPORARY TABLE rs_postgis_smoke "
                    "(geom geometry(Point, 4326))"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO rs_postgis_smoke (geom) "
                    "VALUES (ST_SetSRID(ST_Point(:longitude, :latitude), 4326))"
                ),
                {"longitude": 1.0, "latitude": 2.0},
            )
            point = connection.execute(
                text("SELECT ST_AsText(geom) FROM rs_postgis_smoke")
            ).scalar_one()
    except SQLAlchemyError:
        print(
            "PostGIS check failed; verify service readiness and DATABASE_URL. "
            "Connection details are not displayed.",
            file=sys.stderr,
        )
        return 1
    finally:
        engine.dispose()

    print(f"{postgis_version}")
    print(f"Temporary geometry round-trip: {point}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
