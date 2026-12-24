from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import requests
from pystac import Asset, Item
from pystac_client import Client
from shapely.geometry import mapping, shape
from shapely.geometry.base import BaseGeometry

from remote_sensing.config.settings import settings

DEFAULT_COLLECTIONS: dict[str, str | None] = {
    "sentinel1": "sentinel-1-grd",
    "sentinel2": "sentinel-2-l2a",
    "landsat": "landsat-c2-l2",
    "modis": "modis-09A1-061",
    "viirs": None,
}


@dataclass(frozen=True)
class STACItemRecord:
    item_id: str
    collection_id: str | None
    catalog_url: str
    provider: str
    license: str | None
    acquired_at: str | None
    geometry: Mapping[str, Any] | None
    properties: Mapping[str, Any]
    assets: Mapping[str, Mapping[str, Any]]


@dataclass(frozen=True)
class STACSearchResult:
    product: str
    collection_id: str
    catalog_url: str
    collection_license: str | None
    items: tuple[Item, ...]


@dataclass(frozen=True)
class CachedAsset:
    path: Path
    size_bytes: int
    sha256: str


class AssetDownloadError(RuntimeError):
    """Raised when an explicitly requested STAC asset cannot be safely cached."""


def open_catalog(catalog_url: str | None = None) -> Client:
    url = (catalog_url or settings.stac_url).rstrip("/")
    parsed = urlsplit(url)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Put STAC authentication in a provider client, not the catalog URL.")
    if parsed.scheme != "https" and not (
        parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1"}
    ):
        raise ValueError("STAC catalog URLs must use HTTPS (HTTP is allowed only for localhost).")
    if not parsed.netloc:
        raise ValueError("A valid STAC catalog URL is required.")
    return Client.open(url)


def _iso_datetime(value: date | datetime) -> str:
    if isinstance(value, datetime):
        normalized = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
    else:
        normalized = datetime.combine(value, time.min, tzinfo=UTC)
    return normalized.isoformat()


def _date_range(value: str | tuple[date | datetime, date | datetime]) -> str:
    if isinstance(value, str):
        if "/" not in value:
            raise ValueError("A STAC datetime range must use 'start/end' format.")
        return value
    start, end = value
    start_text = _iso_datetime(start)
    end_text = _iso_datetime(end)
    if start_text > end_text:
        raise ValueError("The STAC search start date must not be after its end date.")
    return f"{start_text}/{end_text}"


def _aoi_geometry(aoi: Mapping[str, Any] | BaseGeometry) -> dict[str, Any]:
    geometry = mapping(aoi) if isinstance(aoi, BaseGeometry) else dict(aoi)
    parsed_geometry = shape(geometry)
    if parsed_geometry.is_empty or not parsed_geometry.is_valid:
        raise ValueError("AOI geometry must be non-empty and valid.")
    min_x, min_y, max_x, max_y = parsed_geometry.bounds
    if min_x < -180 or max_x > 180 or min_y < -90 or max_y > 90:
        raise ValueError("STAC AOI coordinates must be longitude/latitude in EPSG:4326.")
    return geometry


def query_catalog(
    product: str,
    aoi: Mapping[str, Any] | BaseGeometry,
    datetime_range: str | tuple[date | datetime, date | datetime],
    *,
    collection_id: str | None = None,
    catalog_url: str | None = None,
    cloud_cover_max: float | None = None,
    max_items: int = 100,
) -> STACSearchResult:
    if product not in DEFAULT_COLLECTIONS:
        raise ValueError(f"Unsupported satellite product key: {product}")
    selected_collection = collection_id or DEFAULT_COLLECTIONS[product]
    if not selected_collection:
        raise ValueError(
            "A provider-verified VIIRS collection ID is required; set "
            "REMOTE_SENSING_VIIRS_COLLECTION or pass collection_id."
        )
    if max_items < 1:
        raise ValueError("max_items must be at least one.")
    if cloud_cover_max is not None and not 0 <= cloud_cover_max <= 100:
        raise ValueError("cloud_cover_max must be between 0 and 100.")

    url = (catalog_url or settings.stac_url).rstrip("/")
    client = open_catalog(url)
    collection = client.get_collection(selected_collection)
    search = client.search(
        collections=[selected_collection],
        intersects=_aoi_geometry(aoi),
        datetime=_date_range(datetime_range),
        max_items=max_items,
    )
    found_items: list[Item] = []
    for item in search.items():
        if cloud_cover_max is not None:
            cloud_cover = item.properties.get("eo:cloud_cover")
            if isinstance(cloud_cover, (int, float)) and cloud_cover > cloud_cover_max:
                continue
        found_items.append(item)

    return STACSearchResult(
        product=product,
        collection_id=selected_collection,
        catalog_url=url,
        collection_license=collection.license,
        items=tuple(found_items),
    )


def _redacted_href(href: str) -> str:
    parsed = urlsplit(href)
    safe_netloc = parsed.netloc.rsplit("@", maxsplit=1)[-1]
    return urlunsplit((parsed.scheme, safe_netloc, parsed.path, "", ""))


def _safe_properties(properties: Mapping[str, Any]) -> dict[str, Any]:
    blocked = re.compile(r"(token|secret|password|credential|authorization)", re.IGNORECASE)
    return {key: value for key, value in properties.items() if not blocked.search(key)}


def summarize_item(item: Item, catalog_url: str | None = None) -> STACItemRecord:
    collection_id = item.collection_id
    collection = item.get_collection()
    item_license = item.properties.get("license")
    collection_license = collection.license if collection is not None else None
    source_url = (catalog_url or settings.stac_url).rstrip("/")
    host = urlsplit(source_url).hostname or source_url
    provider = (
        "Microsoft Planetary Computer" if host.endswith("planetarycomputer.microsoft.com") else host
    )
    acquired = item.datetime or item.properties.get("datetime")
    acquired_at = acquired.isoformat() if isinstance(acquired, datetime) else acquired

    assets = {
        key: {
            "href": _redacted_href(asset.href),
            "media_type": asset.media_type,
            "roles": list(asset.roles or []),
            "title": asset.title,
        }
        for key, asset in item.assets.items()
    }
    return STACItemRecord(
        item_id=item.id,
        collection_id=collection_id,
        catalog_url=source_url,
        provider=provider,
        license=item_license or collection_license,
        acquired_at=acquired_at,
        geometry=item.geometry,
        properties=_safe_properties(item.properties),
        assets=assets,
    )


def load_stac_item(path: str | Path) -> Item:
    item_data = json.loads(Path(path).read_text(encoding="utf-8"))
    return Item.from_dict(item_data)


def _safe_filename(value: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    if not normalized:
        raise ValueError("Asset identifiers must contain a safe filename character.")
    return normalized[:120]


def cache_asset(
    asset: Asset | str,
    *,
    cache_dir: str | Path,
    item_id: str,
    asset_key: str,
    max_bytes: int,
    timeout_seconds: float = 60,
) -> CachedAsset:
    if max_bytes <= 0:
        raise ValueError("max_bytes must be a positive caller-supplied limit.")
    href = asset.href if isinstance(asset, Asset) else asset
    parsed_href = urlsplit(href)
    if parsed_href.scheme != "https" or not parsed_href.netloc:
        raise ValueError("Only HTTPS STAC assets can be downloaded.")
    root = Path(cache_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    suffix = Path(parsed_href.path).suffix
    if suffix and not re.fullmatch(r"\.[A-Za-z0-9]{1,10}", suffix):
        suffix = ""
    filename = f"{_safe_filename(item_id)}_{_safe_filename(asset_key)}{suffix}"
    target = (root / filename).resolve()
    if target.parent != root:
        raise ValueError("Resolved asset cache path must remain inside cache_dir.")

    temporary_path: Path | None = None
    digest = hashlib.sha256()
    written = 0
    try:
        with requests.get(
            href,
            stream=True,
            timeout=timeout_seconds,
            allow_redirects=True,
        ) as response:
            response.raise_for_status()
            if urlsplit(response.url).scheme != "https":
                raise AssetDownloadError("The asset redirected to a non-HTTPS URL.")
            content_length = response.headers.get("Content-Length")
            if content_length is not None and int(content_length) > max_bytes:
                raise AssetDownloadError("The asset exceeds the caller-supplied download limit.")
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=root,
                prefix=".asset-",
                suffix=".part",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if not chunk:
                        continue
                    written += len(chunk)
                    if written > max_bytes:
                        raise AssetDownloadError(
                            "The streamed asset exceeds the caller-supplied download limit."
                        )
                    digest.update(chunk)
                    temporary.write(chunk)
        os.replace(temporary_path, target)
    except requests.RequestException:
        raise AssetDownloadError("The requested STAC asset download failed.") from None
    except (OSError, ValueError):
        raise
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    return CachedAsset(path=target, size_bytes=written, sha256=digest.hexdigest())
