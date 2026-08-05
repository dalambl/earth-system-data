from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from textwrap import wrap
from typing import cast

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import xarray as xr
from cartopy.mpl.geoaxes import GeoAxes
from matplotlib.colors import BoundaryNorm, ListedColormap

from climate_outlook.models import ForecastRegion, ForecastVariable
from climate_outlook.regions import region_for


@dataclass(frozen=True)
class RenderStyle:
    title: str
    unit: str
    bounds: list[float]
    colors: list[str]


@dataclass(frozen=True)
class RenderMetadata:
    source_name: str
    initialization: str
    climatology: str
    region: ForecastRegion = ForecastRegion.NORTH_AMERICA


@dataclass(frozen=True)
class WindOverlay:
    u: xr.DataArray
    v: xr.DataArray
    description: str = "10 m member-mean wind; arrows point toward the direction of flow"


STYLES = {
    ForecastVariable.TEMPERATURE: RenderStyle(
        title="2 m temperature anomaly",
        unit="°C",
        bounds=[-8, -4, -2, -1, -0.5, 0.5, 1, 2, 4, 8],
        colors=[
            "#1a2c75",
            "#3b4cc0",
            "#6c8ff1",
            "#a9c6fd",
            "#d9e8fb",
            "#f7f7f7",
            "#f9d2c4",
            "#ef9a7f",
            "#d8524c",
            "#a50026",
            "#67001f",
        ],
    ),
    ForecastVariable.PRECIPITATION: RenderStyle(
        title="Precipitation anomaly",
        unit="mm/day",
        bounds=[-8, -4, -2, -1, -0.5, 0.5, 1, 2, 4, 8],
        colors=[
            "#543005",
            "#8c510a",
            "#bf812d",
            "#dfc27d",
            "#f6e8c3",
            "#f7f7f7",
            "#c7eae5",
            "#80cdc1",
            "#35978f",
            "#01665e",
            "#003c30",
        ],
    ),
}

FORECAST_STYLES = {
    ForecastVariable.TEMPERATURE: RenderStyle(
        title="2 m temperature forecast",
        unit="°C",
        bounds=[-30, -20, -10, 0, 10, 15, 20, 25, 30, 35, 40],
        colors=[
            "#542788",
            "#8073ac",
            "#b2abd2",
            "#d8daeb",
            "#f7f7f7",
            "#fee0b6",
            "#fdb863",
            "#e08214",
            "#b35806",
            "#7f3b08",
            "#4d2100",
            "#2b1200",
        ],
    ),
    ForecastVariable.PRECIPITATION: RenderStyle(
        title="Precipitation forecast",
        unit="mm/day",
        bounds=[0, 0.5, 1, 2, 3, 5, 8, 12, 16, 24, 32],
        colors=[
            "#f7fbff",
            "#deebf7",
            "#c6dbef",
            "#9ecae1",
            "#6baed6",
            "#4292c6",
            "#2171b5",
            "#08519c",
            "#08306b",
            "#4a1486",
            "#2a0a4a",
            "#12031f",
        ],
    ),
}

PROBABILITY_STYLE = RenderStyle(
    title="Most likely category probability",
    unit="%",
    bounds=[-100, -80, -60, -40, -33.34, 33.34, 40, 60, 80, 100],
    colors=[
        "#08306b",
        "#08519c",
        "#2171b5",
        "#6baed6",
        "#c6dbef",
        "#f2f2f2",
        "#fcbba1",
        "#fb6a4a",
        "#de2d26",
        "#a50f15",
        "#67000d",
    ],
)

MEMBER_PROBABILITY_STYLE = RenderStyle(
    title="Member probability above or below model climatology",
    unit="%",
    bounds=PROBABILITY_STYLE.bounds,
    colors=PROBABILITY_STYLE.colors,
)

AGREEMENT_STYLE = RenderStyle(
    title="Signed member agreement relative to model climatology",
    unit="percentage points",
    bounds=PROBABILITY_STYLE.bounds,
    colors=PROBABILITY_STYLE.colors,
)


def render_anomaly(
    values: xr.DataArray,
    variable: ForecastVariable,
    output: Path,
    metadata: RenderMetadata,
    wind: WindOverlay | None = None,
) -> None:
    render_map(values, STYLES[variable], output, metadata, wind)


def render_forecast(
    values: xr.DataArray,
    variable: ForecastVariable,
    output: Path,
    metadata: RenderMetadata,
) -> None:
    render_map(values, FORECAST_STYLES[variable], output, metadata)


def render_probability(values: xr.DataArray, output: Path, metadata: RenderMetadata) -> None:
    render_map(values, PROBABILITY_STYLE, output, metadata)


def render_member_probability(values: xr.DataArray, output: Path, metadata: RenderMetadata) -> None:
    render_map(values, MEMBER_PROBABILITY_STYLE, output, metadata)


def render_agreement(values: xr.DataArray, output: Path, metadata: RenderMetadata) -> None:
    render_map(values, AGREEMENT_STYLE, output, metadata)


def render_map(
    values: xr.DataArray,
    style: RenderStyle,
    output: Path,
    metadata: RenderMetadata,
    wind: WindOverlay | None = None,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    region = region_for(metadata.region)
    projection = ccrs.LambertConformal(
        central_longitude=region.central_longitude, central_latitude=region.central_latitude
    )
    figure, raw_axis = plt.subplots(
        figsize=(8.5, 5.25),
        subplot_kw={"projection": projection},
    )
    figure.subplots_adjust(bottom=0.16, left=0.06, right=0.9, top=0.9)
    axis = cast(GeoAxes, raw_axis)
    cmap = ListedColormap(style.colors)
    norm = BoundaryNorm(style.bounds, cmap.N, extend="both")
    axis.set_extent(region.extent, crs=ccrs.PlateCarree())
    axis.add_feature(cfeature.LAND.with_scale("50m"), facecolor="#f5f2ec")
    axis.add_feature(cfeature.OCEAN.with_scale("50m"), facecolor="#d8e5eb")
    axis.add_feature(cfeature.BORDERS.with_scale("50m"), linewidth=0.5)
    axis.add_feature(cfeature.STATES.with_scale("50m"), linewidth=0.25, edgecolor="#6e6e6e")
    axis.coastlines("50m", linewidth=0.5)
    mesh = axis.pcolormesh(
        values.longitude,
        values.latitude,
        values,
        cmap=cmap,
        norm=norm,
        shading="auto",
        transform=ccrs.PlateCarree(),
    )
    if wind:
        step = max(1, max(wind.u.sizes["latitude"], wind.u.sizes["longitude"]) // 20)
        u = wind.u.isel(latitude=slice(None, None, step), longitude=slice(None, None, step))
        v = wind.v.isel(latitude=slice(None, None, step), longitude=slice(None, None, step))
        axis.quiver(
            u.longitude.values,
            u.latitude.values,
            u.values,
            v.values,
            color="#202020",
            scale=180,
            width=0.002,
            transform=ccrs.PlateCarree(),
        )
    month = values.valid_month.dt.strftime("%B %Y").item()
    axis.set_title(f"{metadata.source_name} · {region.name} · {month}", fontsize=13, weight="bold")
    figure.colorbar(mesh, ax=axis, shrink=0.82, pad=0.03, extend="both", label=style.unit)
    reference = (
        "absolute forecast values"
        if metadata.climatology.startswith("Not applicable")
        else f"relative to {metadata.climatology}"
    )
    caption = "\n".join(
        line
        for part in [
            f"{style.title}; initialized {metadata.initialization}; {reference}",
            wind.description if wind else None,
        ]
        if part
        for line in wrap(part, width=110)
    )
    figure.text(
        0.5,
        0.01,
        caption,
        ha="center",
        fontsize=8,
    )
    figure.savefig(output, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(figure)
