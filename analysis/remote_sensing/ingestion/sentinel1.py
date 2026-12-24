from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from shapely.geometry.base import BaseGeometry

from remote_sensing.ingestion.stac_client import STACSearchResult, query_catalog


def search_sentinel1(
    aoi: Mapping[str, Any] | BaseGeometry,
    datetime_range: str | tuple[date | datetime, date | datetime],
    *,
    max_items: int = 100,
    catalog_url: str | None = None,
) -> STACSearchResult:
    return query_catalog(
        "sentinel1",
        aoi,
        datetime_range,
        max_items=max_items,
        catalog_url=catalog_url,
    )
