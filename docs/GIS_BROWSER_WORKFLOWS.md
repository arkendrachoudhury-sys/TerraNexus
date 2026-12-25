# Browser GIS Workflows

## GIS Visualizer

The 2D GIS Visualizer accepts local `.geojson` or `.json` files containing an
RFC 7946 GeoJSON `FeatureCollection`. Files are limited to 10 MB and 20,000
features. Coordinates must be finite WGS 84 longitude/latitude values; legacy
`crs` fields are rejected instead of being silently reprojected. Malformed
features and coordinates outside longitude/latitude bounds are reported to
the user.

Supported geometry types are Point, MultiPoint, LineString, MultiLineString,
Polygon, MultiPolygon and GeometryCollection. The visualizer can inspect
rendered feature properties, toggle the local vector layer and adjust its
opacity. Distance measurement uses a spherical great-circle calculation and
is an approximate visualization aid, not a surveying result.

The selected file is read in the browser and is not uploaded, retained as a
server dataset, or added to browser storage. The visualizer does not render
raster imagery, connect to a dataset catalogue, transform coordinate systems,
or run scientific processing. The basemap requires network access to its
configured public tile/style source and retains the source attribution.

## GIS Project Maker

Projects contain a name, optional description, creation timestamp and a
rectangular study-area extent in OGC:CRS84 (WGS 84 longitude/latitude order).
The project is stored in the browser's `localStorage`; it is not shared across
browsers or users and is not persisted by the API. Opening a project in the GIS
workspace fits the map to its bounding box. Projects do not yet include
datasets, team membership, server-side permissions, or processing workflows.
Bounding boxes must be ordered west-to-east and south-to-north; extents crossing
the antimeridian are not supported.

## Audit findings and explicit gaps

- The navigation entries for 3D, imagery/catalogue, environmental analysis,
  climate, hydrology, land cover, agriculture, urban intelligence and jobs
  remain explicitly reserved and are not represented as working features.
- The backend capabilities endpoint continues to report catalogue and
  processing services as planned. No ingestion API, project API, asynchronous
  analysis jobs, or remote-sensing integration is added by these browser-only
  tools.
- Sign-in/token issuance and production credential lifecycle remain
  unavailable as recorded in the project status and API-key management
  documentation.

These boundaries are intentional: local visualization and local project setup
are useful browser capabilities, but they do not satisfy the project's
server-backed M2 ingestion/catalogue acceptance criteria.
