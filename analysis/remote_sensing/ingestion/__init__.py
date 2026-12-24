"""STAC discovery and asset access for supported satellite products."""

from remote_sensing.ingestion.stac_client import (
    STACItemRecord,
    STACSearchResult,
    cache_asset,
    load_stac_item,
    query_catalog,
    summarize_item,
)

__all__ = [
    "STACItemRecord",
    "STACSearchResult",
    "cache_asset",
    "load_stac_item",
    "query_catalog",
    "summarize_item",
]
