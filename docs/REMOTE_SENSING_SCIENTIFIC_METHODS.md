# Remote-Sensing Scientific Methods

## Optical spectral indices

Bands must be mapped from product metadata and converted to the product's
documented surface-reflectance scale before calculation. The functions accept
aligned 2D reflectance arrays, propagate masked and explicit nodata pixels, and
mask zero denominators. They do not perform atmospheric correction, cloud
correction, band resampling, or reflectance scaling.

| Index | Formula | Required inputs |
| --- | --- | --- |
| NDVI | `(NIR - Red) / (NIR + Red)` | NIR, Red |
| EVI | `2.5 * (NIR - Red) / (NIR + 6 Red - 7.5 Blue + 1)` | NIR, Red, Blue |
| SAVI | `(1 + L) * (NIR - Red) / (NIR + Red + L)` | NIR, Red, explicit `L` (default 0.5) |
| NDWI (McFeeters) | `(Green - NIR) / (Green + NIR)` | Green, NIR |
| MNDWI | `(Green - SWIR1) / (Green + SWIR1)` | Green, SWIR1 |
| NDBI | `(SWIR1 - NIR) / (SWIR1 + NIR)` | SWIR1, NIR |
| NBR | `(NIR - SWIR2) / (NIR + SWIR2)` | NIR, SWIR2 |
| dNBR | `pre-fire NBR - post-fire NBR` | temporally comparable NBR rasters |

Index values are spectral proxies, not direct field measurements. Interpret
thresholds and change classes only for the sensor, season, masking, scaling and
validation context in use.

## Thermal data

`landsat_c2_surface_temperature()` applies the documented Landsat Collection 2
Level-2 ST_B10 scale factor `0.00341802` and Kelvin offset `149.0`, optionally
converting Kelvin to Celsius. Its input must already be the calibrated Level-2
surface-temperature product with correct nodata handling. This helper does not
derive temperature from raw digital numbers or radiance, and does not perform
atmospheric correction. Other sensors require their own calibration,
emissivity, atmospheric assumptions and validation before any LST method is
implemented.

## SAR and optical distinction

Sentinel-1 GRD is radar backscatter data. Speckle filtering, orbit correction,
terrain correction, radiometric calibration and polarization-specific methods
are not implemented here. Optical spectral-index functions must not be used on
Sentinel-1 values.

## Change and classification

Raster differencing is `later - earlier` and requires aligned array dimensions;
callers must align grids, CRS, units, nodata and acquisition conditions before
comparison. Land-cover transitions count valid class pairs and do not infer
future scenarios.

Random Forest and K-means are baselines. Accuracy assessment requires
independent reference labels. Overall accuracy, confusion matrix, precision,
recall and F1 are computed only from caller-provided reference/predicted labels.
Use spatial and temporal holdouts to reduce leakage; never report training-set
metrics as independent validation.

## Uncertainty and provenance

Difference uncertainty uses
`sqrt(sigma_before^2 + sigma_after^2 - 2 * correlation * sigma_before * sigma_after)`.
The correlation is an explicit assumption, not estimated by the helper. Record
that assumption, product IDs, acquisition time, band mapping, scale factors,
CRS, resolution, nodata policy, cloud mask, resampling, algorithm version,
software versions, validation source, uncertainty and limitations.
