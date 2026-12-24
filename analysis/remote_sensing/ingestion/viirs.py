from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from shapely.geometry.base import BaseGeometry

from remote_sensing.config.settings import settings
from remote_sensing.ingestion.stac_client import STACSearchResult, query_catalog


def search_viirs(
    aoi: Mapping[str, Any] | BaseGeometry,
    datetime_range: str | tuple[date | datetime, date | datetime],
    *,
    collection_id: str | None = None,
    cloud_cover_max: float | None = None,
    max_items: int = 100,
    catalog_url: str | None = None,
) -> STACSearchResult:
    return query_catalog(
        "viirs",
        aoi,
        datetime_range,
        collection_id=collection_id or settings.viirs_collection,
        cloud_cover_max=cloud_cover_max,
        max_items=max_items,
        catalog_url=catalog_url,
    )
