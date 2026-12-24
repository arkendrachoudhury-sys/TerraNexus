from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from shapely.geometry.base import BaseGeometry

from remote_sensing.ingestion.stac_client import STACSearchResult, query_catalog


def search_sentinel2(
    aoi: Mapping[str, Any] | BaseGeometry,
    datetime_range: str | tuple[date | datetime, date | datetime],
    *,
    cloud_cover_max: float | None = None,
    max_items: int = 100,
    catalog_url: str | None = None,
) -> STACSearchResult:
    return query_catalog(
        "sentinel2",
        aoi,
        datetime_range,
        cloud_cover_max=cloud_cover_max,
        max_items=max_items,
        catalog_url=catalog_url,
    )
