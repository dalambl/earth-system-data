from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import cdsapi
import pandas as pd
import xarray as xr

from climate_outlook.models import ForecastVariable, ForecastView, MapArtifact
from climate_outlook.provenance import write_run_manifest
from climate_outlook.render import (
    RenderMetadata,
    WindOverlay,
    render_agreement,
    render_anomaly,
    render_member_probability,
)

DATASET = "seasonal-postprocessed-single-levels"
SOURCE_ID = "ecmwf-seas5"
AREA = [60, -150, 15, -45]
VARIABLES = {
    ForecastVariable.TEMPERATURE: "t2a",
    ForecastVariable.PRECIPITATION: "tpara",
}
WIND_VARIABLES = {
    "u": "10m_u_component_of_wind_anomaly",
    "v": "10m_v_component_of_wind_anomaly",
}
WIND_DATA_VARIABLES = {"u": ["ua10", "u10a", "10u"], "v": ["va10", "v10a", "10v"]}
CLIMATOLOGY = "ECMWF SEAS5 model climate (CDS postprocessed anomaly)"


@dataclass(frozen=True)
class SourceRun:
    id: str
    initialization: str


def _latest_initialization(now: datetime | None = None) -> datetime:
    current = (now or datetime.now(UTC)).astimezone(UTC)
    if current.day >= 6:
        return current.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    previous = current.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return previous - pd.DateOffset(months=1)


def _run_id(initialization: datetime) -> str:
    return f"{SOURCE_ID}-{initialization:%Y%m}"


def _issue_month(initialization: str) -> str:
    return pd.Timestamp(initialization).strftime("%Y-%m")


def _raw_run_dir(data_dir: Path, initialization: datetime) -> Path:
    run_dir = data_dir / "raw" / SOURCE_ID / _run_id(initialization)
    output = run_dir / "anomaly-members.nc"
    request = {
        "originating_centre": "ecmwf",
        "system": "51",
        "variable": [
            "2m_temperature_anomaly",
            "total_precipitation_anomalous_rate_of_accumulation",
            *WIND_VARIABLES.values(),
        ],
        "product_type": ["monthly_mean"],
        "year": [f"{initialization:%Y}"],
        "month": [f"{initialization:%m}"],
        "leadtime_month": ["1", "2", "3", "4", "5", "6"],
        "area": AREA,
        "data_format": "netcdf",
    }
    request_path = run_dir / "request.json"
    previous_request = json.loads(request_path.read_text()) if request_path.exists() else None
    run_dir.mkdir(parents=True, exist_ok=True)
    request_path.write_text(json.dumps(request, indent=2) + "\n")
    if previous_request != request and output.exists():
        output.unlink()
    if not output.exists():
        cdsapi.Client(progress=False).retrieve(DATASET, request, output)
    return run_dir


def _member_anomalies(path: Path) -> tuple[dict[ForecastVariable, xr.DataArray], str]:
    with xr.open_dataset(path) as dataset:
        initialization = pd.Timestamp(str(dataset.forecast_reference_time.values[0]))
        valid_months = [
            initialization + pd.DateOffset(months=int(lead))
            for lead in dataset.forecastMonth.values
        ]
        variables: dict[ForecastVariable, xr.DataArray] = {}
        for variable, source_name in VARIABLES.items():
            values = dataset[source_name].isel(forecast_reference_time=0, drop=True).load()
            values = values.assign_coords(forecastMonth=valid_months).rename(
                {"forecastMonth": "valid_month"}
            )
            values = values.sortby("latitude").sortby("longitude")
            if variable is ForecastVariable.PRECIPITATION:
                values = values * 86_400_000
                units = "mm/day"
            else:
                units = "degC"
            values.name = f"{variable.value}_anomaly_members"
            values.attrs = {"units": units}
            variables[variable] = values
    return variables, f"{initialization:%Y-%m-%d}"


def _wind_members(path: Path) -> tuple[xr.DataArray, xr.DataArray]:
    with xr.open_dataset(path) as dataset:
        initialization = pd.Timestamp(str(dataset.forecast_reference_time.values[0]))
        valid_months = [
            initialization + pd.DateOffset(months=int(lead))
            for lead in dataset.forecastMonth.values
        ]
        values = []
        for component in ["u", "v"]:
            source_name = next(name for name in WIND_DATA_VARIABLES[component] if name in dataset)
            member_values = dataset[source_name].isel(forecast_reference_time=0, drop=True).load()
            member_values = member_values.assign_coords(forecastMonth=valid_months).rename(
                {"forecastMonth": "valid_month"}
            )
            member_values = member_values.sortby("latitude").sortby("longitude")
            member_values.name = f"10m_{component}_wind_anomaly_members"
            member_values.attrs = {"units": "m/s"}
            values.append(member_values)
    return values[0], values[1]


def _dominant_member_probability(values: xr.DataArray) -> xr.DataArray:
    above = (values > 0).mean("number") * 100
    below = (values < 0).mean("number") * 100
    result = xr.where(above >= below, above, -below)
    result.name = f"{values.name}_probability"
    result.attrs = {"units": "%"}
    return result


def _member_agreement(values: xr.DataArray) -> xr.DataArray:
    result = ((values > 0).mean("number") - (values < 0).mean("number")) * 100
    result.name = f"{values.name}_agreement"
    result.attrs = {"units": "percentage points"}
    return result


def _artifacts_for_variable(
    data_dir: Path,
    run: SourceRun,
    variable: ForecastVariable,
    members: xr.DataArray,
    wind_members: tuple[xr.DataArray, xr.DataArray],
) -> list[MapArtifact]:
    metadata = RenderMetadata(
        source_name="ECMWF SEAS5",
        initialization=run.initialization,
        climatology=CLIMATOLOGY,
    )
    mean = members.mean("number")
    probability = _dominant_member_probability(members)
    agreement = _member_agreement(members)
    wind = tuple(component.mean("number") for component in wind_members)
    treatments = {
        ForecastView.ANOMALY: "Arithmetic mean of 51 member anomalies",
        ForecastView.PROBABILITY: (
            "51-member probability above versus below the provider-native model climate; "
            "not a tercile forecast"
        ),
        ForecastView.AGREEMENT: (
            "Signed 51-member agreement above versus below the provider-native model climate"
        ),
        ForecastView.WIND: "Mean anomaly with a 10 m member-mean u/v wind overlay",
    }
    artifacts: list[MapArtifact] = []
    issue_month = _issue_month(run.initialization)
    for view, values in [
        (ForecastView.ANOMALY, mean),
        (ForecastView.PROBABILITY, probability),
        (ForecastView.AGREEMENT, agreement),
        (ForecastView.WIND, mean),
    ]:
        for month in values.valid_month:
            month_values = values.sel(valid_month=month)
            valid_month = pd.Timestamp(month_values.valid_month.item()).strftime("%Y-%m")
            relative_path = (
                Path("maps")
                / variable.value
                / view.value
                / issue_month
                / valid_month
                / f"{SOURCE_ID}.png"
            )
            output = data_dir / "rendered" / relative_path
            if view is ForecastView.ANOMALY:
                render_anomaly(month_values, variable, output, metadata)
            elif view is ForecastView.PROBABILITY:
                render_member_probability(month_values, output, metadata)
            elif view is ForecastView.AGREEMENT:
                render_agreement(month_values, output, metadata)
            else:
                render_anomaly(
                    month_values,
                    variable,
                    output,
                    metadata,
                    WindOverlay(
                        wind[0].sel(valid_month=month).squeeze(),
                        wind[1].sel(valid_month=month).squeeze(),
                    ),
                )
            artifacts.append(
                MapArtifact(
                    source_id=SOURCE_ID,
                    variable=variable,
                    view=view,
                    issue_month=issue_month,
                    valid_month=valid_month,
                    path=relative_path.as_posix(),
                    run_id=run.id,
                    initialization=run.initialization,
                    climatology=CLIMATOLOGY,
                    member_treatment=treatments[view],
                )
            )
    return artifacts


def refresh(data_dir: Path) -> list[MapArtifact]:
    initialization = _latest_initialization()
    run_dir = _raw_run_dir(data_dir, initialization)
    variables, initialization_text = _member_anomalies(run_dir / "anomaly-members.nc")
    wind_members = _wind_members(run_dir / "anomaly-members.nc")
    normalized = xr.Dataset(
        {
            **{variable.value: values for variable, values in variables.items()},
            wind_members[0].name: wind_members[0],
            wind_members[1].name: wind_members[1],
        }
    )
    normalized.attrs = {
        "source": "ECMWF SEAS5",
        "run_id": run_dir.name,
        "initialization": initialization_text,
        "climatology": CLIMATOLOGY,
        "retrieved_at": datetime.now(UTC).isoformat(),
    }
    normalized_path = data_dir / "normalized" / SOURCE_ID / f"{run_dir.name}.zarr"
    normalized_path.parent.mkdir(parents=True, exist_ok=True)
    normalized.to_zarr(normalized_path, mode="w")
    write_run_manifest(
        run_dir,
        source_id=SOURCE_ID,
        run_id=run_dir.name,
        initialization=initialization_text,
        climatology=CLIMATOLOGY,
        request=json.loads((run_dir / "request.json").read_text()),
    )
    return [
        artifact
        for variable, members in variables.items()
        for artifact in _artifacts_for_variable(
            data_dir,
            SourceRun(id=run_dir.name, initialization=initialization_text),
            variable,
            members,
            wind_members,
        )
    ]
