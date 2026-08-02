import argparse
from dataclasses import dataclass
from pathlib import Path

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
import xarray as xr
from matplotlib.colors import BoundaryNorm, ListedColormap

EXTENT = (-170, -50, 20, 75)


@dataclass(frozen=True)
class PlotConfig:
    title: str
    unit: str
    bounds: list[float]
    colors: list[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("temperature", type=Path)
    parser.add_argument("precipitation", type=Path)
    parser.add_argument("output", type=Path)
    return parser.parse_args()


def plot_months(
    dataset_path: Path,
    output_path: Path,
    config: PlotConfig,
) -> None:
    dataset = xr.open_dataset(dataset_path)
    anomaly = dataset.anom.isel(ens=0, lev=0).sel(lon=slice(190, 310), lat=slice(20, 75))
    projection = ccrs.LambertConformal(central_longitude=-100, central_latitude=45)
    figure, axes = plt.subplots(
        2,
        3,
        figsize=(15, 8),
        layout="constrained",
        subplot_kw={"projection": projection},
    )
    cmap = ListedColormap(config.colors)
    norm = BoundaryNorm(config.bounds, cmap.N, extend="both")
    mesh = None

    for axis, (_, month_values) in zip(axes.flat, anomaly.groupby("time"), strict=True):
        month = month_values.time.dt.strftime("%B %Y").item()
        values = month_values.squeeze(drop=True)
        axis.set_extent(EXTENT, crs=ccrs.PlateCarree())
        axis.add_feature(cfeature.LAND.with_scale("50m"), facecolor="#f5f2ec")
        axis.add_feature(cfeature.OCEAN.with_scale("50m"), facecolor="#d8e5eb")
        axis.add_feature(cfeature.BORDERS.with_scale("50m"), linewidth=0.5)
        axis.add_feature(cfeature.STATES.with_scale("50m"), linewidth=0.25, edgecolor="#6e6e6e")
        axis.coastlines("50m", linewidth=0.5)
        axis.gridlines(draw_labels=False, linewidth=0.25, color="#7c7c7c", alpha=0.5)
        mesh = axis.pcolormesh(
            values.lon - 360,
            values.lat,
            values,
            cmap=cmap,
            norm=norm,
            shading="auto",
            transform=ccrs.PlateCarree(),
            alpha=0.92,
        )
        axis.set_title(month, fontsize=12, weight="bold")

    assert mesh is not None
    initial_time = dataset.anom.attrs["initial_time"].replace(" - ", "–")
    climatology = dataset.anom.attrs["climatoloy_period"]
    figure.suptitle(
        f"CFSv2 ensemble-mean monthly {config.title} anomaly\n"
        f"Initial conditions: {initial_time}; anomaly relative to {climatology}",
        fontsize=15,
        weight="bold",
        y=1.04,
    )
    colorbar = figure.colorbar(mesh, ax=axes, shrink=0.8, pad=0.03, extend="both")
    colorbar.set_label(config.unit)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def main() -> None:
    args = parse_args()
    plot_months(
        args.temperature,
        args.output / "cfsv2-t2m-anomaly-20260721-30.png",
        PlotConfig(
            "2 m temperature",
            "°C",
            [-8, -4, -2, -1, -0.5, 0.5, 1, 2, 4, 8],
            [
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
    )
    plot_months(
        args.precipitation,
        args.output / "cfsv2-precipitation-anomaly-20260721-30.png",
        PlotConfig(
            "precipitation",
            "mm/day",
            [-8, -4, -2, -1, -0.5, 0.5, 1, 2, 4, 8],
            [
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
    )


if __name__ == "__main__":
    main()
