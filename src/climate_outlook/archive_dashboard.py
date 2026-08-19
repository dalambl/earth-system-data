from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import xarray as xr

from climate_outlook.catalog import load_catalog, write_catalog
from climate_outlook.models import ForecastRegion, ForecastVariable, ForecastView, MapArtifact
from climate_outlook.render import RenderMetadata, render_forecast
from climate_outlook.seas5 import DWD_SOURCE, METEO_FRANCE_SOURCE, SEAS5_SOURCE


@dataclass(frozen=True)
class ArchivedSource:
    id: str
    name: str
    path_pattern: str
    latest_only: bool = False


SOURCES = [
    ArchivedSource(source.id, source.name, f"{source.id}-*-system{source.system}*.zarr")
    for source in [SEAS5_SOURCE, METEO_FRANCE_SOURCE, DWD_SOURCE]
]
SOURCES.append(
    ArchivedSource(
        "met-office-glosea6",
        "Met Office GloSea6",
        "met-office-glosea6-*.zarr",
        latest_only=True,
    )
)
DATA_VARIABLES = {
    ForecastVariable.TEMPERATURE: "t2m",
    ForecastVariable.PRECIPITATION: "tprate",
}


def _forecast_values(dataset: xr.Dataset, variable: ForecastVariable) -> xr.DataArray:
    time_dimension = (
        "forecast_reference_time" if "forecast_reference_time" in dataset.dims else "indexing_time"
    )
    values = dataset[DATA_VARIABLES[variable]].mean("number").isel({time_dimension: 0}, drop=True)
    initialization = pd.Timestamp(dataset.attrs["initialization"])
    valid_months = [
        initialization + pd.DateOffset(months=int(lead)) for lead in values.forecastMonth.values
    ]
    values = values.assign_coords(forecastMonth=valid_months).rename(
        {"forecastMonth": "valid_month"}
    )
    values = values.sortby("latitude").sortby("longitude")
    if variable is ForecastVariable.TEMPERATURE:
        values = values - 273.15
        units = "degC"
    else:
        values = values * 86_400_000
        units = "mm/day"
    values.attrs = {"units": units}
    return values


def _region(path: Path) -> ForecastRegion:
    return ForecastRegion.EUROPE if path.stem.endswith("-europe") else ForecastRegion.NORTH_AMERICA


def archive_artifacts(data_dir: Path) -> list[MapArtifact]:
    artifacts: list[MapArtifact] = []
    for source in SOURCES:
        normalized_dir = data_dir / "normalized" / source.id
        paths = sorted(normalized_dir.glob(source.path_pattern))
        if source.latest_only:
            paths = paths[-1:]
        for path in paths:
            region = _region(path)
            with xr.open_zarr(path) as dataset:
                initialization = dataset.attrs["initialization"]
                issue_month = pd.Timestamp(initialization).strftime("%Y-%m")
                for variable in ForecastVariable:
                    values = _forecast_values(dataset, variable)
                    for month in values.valid_month:
                        month_values = values.sel(valid_month=month).load()
                        valid_month = pd.Timestamp(month_values.valid_month.item()).strftime(
                            "%Y-%m"
                        )
                        relative_path = (
                            Path("maps")
                            / (
                                Path()
                                if region is ForecastRegion.NORTH_AMERICA
                                else Path(region.value)
                            )
                            / variable.value
                            / ForecastView.FORECAST.value
                            / issue_month
                            / valid_month
                            / f"{source.id}.png"
                        )
                        render_forecast(
                            month_values,
                            variable,
                            data_dir / "rendered" / relative_path,
                            RenderMetadata(
                                source_name=source.name,
                                initialization=initialization,
                                climatology="Not applicable: absolute forecast values",
                                region=region,
                            ),
                        )
                        artifacts.append(
                            MapArtifact(
                                source_id=source.id,
                                region=region,
                                variable=variable,
                                view=ForecastView.FORECAST,
                                issue_month=issue_month,
                                valid_month=valid_month,
                                path=relative_path.as_posix(),
                                run_id=path.stem,
                                initialization=initialization,
                                climatology="Not applicable: absolute forecast values",
                                member_treatment=(
                                    f"Arithmetic mean of {dataset.sizes['number']} archived monthly members"
                                ),
                            )
                        )
    return artifacts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render archived C3S monthly forecasts from Zarr.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    catalog = load_catalog(args.data_dir)
    artifacts = [*catalog.artifacts, *archive_artifacts(args.data_dir)]
    write_catalog(args.data_dir, artifacts)
    print(f"Rendered {len(artifacts)} forecast artifacts from retained Zarr data")
