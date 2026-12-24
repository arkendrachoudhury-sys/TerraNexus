from __future__ import annotations

from matplotlib import colormaps
from matplotlib.colors import Normalize


def continuous_legend(
    minimum: float,
    maximum: float,
    *,
    colormap: str = "viridis",
    steps: int = 5,
) -> list[dict[str, float | str]]:
    if minimum >= maximum:
        raise ValueError("Legend minimum must be lower than maximum.")
    if steps < 2:
        raise ValueError("A continuous legend needs at least two labeled steps.")
    color_map = colormaps[colormap]
    normalizer = Normalize(vmin=minimum, vmax=maximum)
    entries = []
    for value in (minimum + (maximum - minimum) * i / (steps - 1) for i in range(steps)):
        red, green, blue, _ = color_map(normalizer(value))
        entries.append(
            {
                "value": float(value),
                "label": f"{value:.4g}",
                "color": f"#{round(red * 255):02x}{round(green * 255):02x}{round(blue * 255):02x}",
            }
        )
    return entries
