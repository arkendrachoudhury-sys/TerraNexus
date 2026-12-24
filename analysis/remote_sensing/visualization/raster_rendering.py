from __future__ import annotations

from pathlib import Path

import matplotlib
import rasterio

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render_raster(
    raster_path: str | Path,
    output_path: str | Path,
    *,
    band: int = 1,
    colormap: str = "viridis",
    minimum: float | None = None,
    maximum: float | None = None,
    title: str | None = None,
) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(raster_path) as dataset:
        if band < 1 or band > dataset.count:
            raise ValueError(f"band must be between 1 and {dataset.count}.")
        values = dataset.read(band, masked=True)
        if values.count() == 0:
            raise ValueError("Cannot render a raster with no valid pixels.")
        figure, axis = plt.subplots()
        try:
            image = axis.imshow(
                values,
                cmap=colormap,
                vmin=minimum,
                vmax=maximum,
            )
            if title:
                axis.set_title(title)
            axis.set_axis_off()
            figure.colorbar(image, ax=axis, shrink=0.8)
            figure.savefig(output_path, bbox_inches="tight", dpi=150)
        finally:
            plt.close(figure)
    return output_path
