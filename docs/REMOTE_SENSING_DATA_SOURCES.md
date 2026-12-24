# Remote-Sensing Data Sources

## STAC catalogue access

The package uses the public Microsoft Planetary Computer STAC API by default:
`https://planetarycomputer.microsoft.com/api/stac/v1`. The catalogue endpoint
and VIIRS collection are configurable. The following collection identifiers
were confirmed against that endpoint during setup:

| Product | Collection | Product notes |
| --- | --- | --- |
| Sentinel-1 | `sentinel-1-grd` | Level-1 GRD SAR; not optical reflectance |
| Sentinel-2 | `sentinel-2-l2a` | Level-2A surface reflectance product |
| Landsat | `landsat-c2-l2` | Collection 2 Level-2 products; select bands/product metadata explicitly |
| MODIS | `modis-09A1-061` | MODIS Surface Reflectance 8-Day, 500 m |
| VIIRS | Provider-configured | A collection ID is required; no unverified ID is hardcoded |

These are catalogue identifiers, not a guarantee of item availability, free
asset access, or unrestricted reuse. Check the current collection metadata,
licence, attribution, authentication, rate limits, and provider terms before
each operational use. The STAC result includes available item and collection
licence metadata, but callers remain responsible for retaining it.

## Search and downloads

Search inputs include a valid GeoJSON/Shapely AOI in EPSG:4326, a date range,
collection, optional cloud-cover threshold, and a bounded maximum item count.
The cloud threshold filters items with an `eo:cloud_cover` property; missing
cloud metadata is not interpreted as zero cloud.

Sentinel-1 is not filtered by optical cloud cover. A VIIRS source must be
selected by configuring a provider-verified collection ID. Do not assume every
STAC asset is anonymously downloadable: Planetary Computer assets can require
SAS signing, while other providers may require Earthdata or other credentials.

Search does not fetch raster bytes. Explicit asset caching requires HTTPS and a
positive per-call maximum byte count and returns a checksum. The default cache
layout under the repository is ignored by Git; production and research users
should set `REMOTE_SENSING_DATA_DIR` to storage outside the checkout.

## Licensing and attribution

Store source/catalog URL, collection and item IDs, acquisition timestamps,
licence, provider attribution, processing parameters, CRS/resolution and
software versions with each derived product. Do not strip provider attribution
or redistribute data unless the licence permits it. The STAC summary removes
signed query strings; retain authorized URLs only in memory for the immediate
download and never in logs or source control.
