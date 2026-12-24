# Scientific analysis packages

Keep scientific algorithms independent of FastAPI and frontend code.

Each analysis package must include:
- method description and references;
- input schema and units;
- CRS, resolution and nodata requirements;
- algorithm implementation;
- unit tests with small licensed or synthetic fixtures;
- validation methodology;
- output metadata and provenance;
- uncertainty and limitations.

Do not add fake implementations. A module that is not ready should be documented as planned.

The initial remote-sensing library lives in [`remote_sensing`](./remote_sensing/README.md).
It is a standalone scientific package and does not import FastAPI or frontend code.
