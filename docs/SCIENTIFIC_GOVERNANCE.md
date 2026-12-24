# Scientific Governance

All analytical outputs must be traceable and reproducible.

Minimum provenance:
- input dataset IDs and checksums where practical;
- provider/source and licence;
- acquisition dates;
- observation/measurement/estimate/model output/prediction classification;
- AOI and CRS;
- spatial resolution and extent;
- pixel size and resampling;
- nodata and masking policy;
- algorithm and software version;
- parameters and model configuration;
- dependency and execution environment versions;
- execution timestamp;
- output IDs and checksums;
- validation dataset and metrics;
- uncertainty and limitations.

For each workflow, document supported inputs, required and optional data,
algorithm assumptions, validation methodology, output types, limitations and
known failure modes. Preserve the lineage from source assets through
preprocessing and intermediate products to outputs. Record licensing and
attribution conditions for input and output data.

Before raster operations, validate CRS, units, nodata, pixel alignment,
spatial resolution, extent and resampling method. Never infer a missing CRS.
Before spatial or temporal model validation, choose holdouts that prevent
leakage across nearby pixels, sites or dates as appropriate to the scientific
question.

Distinguish:
- observed measurement;
- satellite-derived proxy;
- statistical estimate;
- susceptibility/suitability index;
- physically modelled result;
- future scenario or forecast.

Never label a susceptibility map as a forecast, or a spectral anomaly as measured elemental concentration.
Synthetic fixtures are test-only and must be clearly labelled wherever shown.
Predictions must include assumptions, scenarios, uncertainty and appropriate
validation evidence. If validation has not been performed, say so explicitly.
