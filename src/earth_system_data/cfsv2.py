from __future__ import annotations

import re
import shutil
from datetime import UTC, datetime
from pathlib import Path

import httpx
import xarray as xr

from earth_system_data.models import ForecastVariable, ForecastView, MapArtifact
from earth_system_data.render import RenderMetadata, render_anomaly

CFSV2_URLS = {
    ForecastVariable.TEMPERATURE: "https://www.cpc.ncep.noaa.gov/products/CFSv2/dataInd3/glbT2mMon.nc",
    ForecastVariable.PRECIPITATION: "https://www.cpc.ncep.noaa.gov/products/CFSv2/dataInd3/glbPrecMon.nc",
}


def _run_id(initial_time: str) -> str:
    compact_match = re.search(r"(\d{8})\s*-\s*(\d{8})", initial_time)
    if compact_match:
        start, end = compact_match.groups()
        return f"cfsv2-e3-{start}-{end}"
    match = re.search(r"([A-Za-z]{3})\.?\s+(\d+)-(\d+)\s+(\d{4})", initial_time)
    assert match, f"Could not parse CFSv2 initial_time: {initial_time!r}"
    month, start, end, year = match.groups()
    first = datetime.strptime(f"{month} {start} {year}", "%b %d %Y")
    last = datetime.strptime(f"{month} {end} {year}", "%b %d %Y")
    return f"cfsv2-e3-{first:%Y%m%d}-{last:%Y%m%d}"


def _download(url: str, output: Path) -> None:
    response = httpx.get(url, follow_redirects=True, timeout=60)
    response.raise_for_status()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(response.content)


def _raw_run_dir(data_dir: Path) -> Path:
    staging = data_dir / "raw" / "cfsv2" / ".staging"
    temperature = staging / "glbT2mMon.nc"
    _download(CFSV2_URLS[ForecastVariable.TEMPERATURE], temperature)
    with xr.open_dataset(temperature) as dataset:
        run_id = _run_id(dataset.anom.attrs["initial_time"])
    run_dir = data_dir / "raw" / "cfsv2" / run_id
    if not run_dir.exists():
        run_dir.mkdir(parents=True)
        shutil.move(temperature, run_dir / temperature.name)
        _download(CFSV2_URLS[ForecastVariable.PRECIPITATION], run_dir / "glbPrecMon.nc")
    shutil.rmtree(staging)
    return run_dir


def _anomaly(path: Path, variable: ForecastVariable) -> tuple[xr.DataArray, str, str]:
    with xr.open_dataset(path) as dataset:
        initial_time = dataset.anom.attrs["initial_time"]
        climatology = dataset.anom.attrs["climatoloy_period"]
        values = dataset.anom.isel(ens=0, lev=0, drop=True).load()
    values = values.rename({"time": "valid_month", "lat": "latitude", "lon": "longitude"})
    values = values.assign_coords(longitude=((values.longitude + 180) % 360) - 180).sortby(
        "longitude"
    )
    values.name = f"{variable.value}_anomaly"
    values.attrs = {"units": "degC" if variable is ForecastVariable.TEMPERATURE else "mm/day"}
    return values, initial_time, climatology


def refresh(data_dir: Path) -> list[MapArtifact]:
    run_dir = _raw_run_dir(data_dir)
    temperature, initialization, climatology = _anomaly(
        run_dir / "glbT2mMon.nc", ForecastVariable.TEMPERATURE
    )
    precipitation, _, _ = _anomaly(run_dir / "glbPrecMon.nc", ForecastVariable.PRECIPITATION)
    run_id = run_dir.name
    normalized = xr.Dataset({temperature.name: temperature, precipitation.name: precipitation})
    normalized.attrs = {
        "source": "NOAA CFSv2 E3",
        "run_id": run_id,
        "initialization": initialization,
        "climatology": climatology,
        "retrieved_at": datetime.now(UTC).isoformat(),
    }
    normalized_path = data_dir / "normalized" / "cfsv2" / f"{run_id}.zarr"
    normalized_path.parent.mkdir(parents=True, exist_ok=True)
    normalized.to_zarr(normalized_path, mode="w")

    artifacts: list[MapArtifact] = []
    for variable, values in [
        (ForecastVariable.TEMPERATURE, temperature),
        (ForecastVariable.PRECIPITATION, precipitation),
    ]:
        for month in values.valid_month:
            month_values = values.sel(valid_month=month)
            valid_month = month_values.valid_month.dt.strftime("%Y-%m").item()
            relative_path = Path("maps") / variable.value / "anomaly" / valid_month / "cfsv2-e3.png"
            render_anomaly(
                month_values,
                variable,
                data_dir / "rendered" / relative_path,
                RenderMetadata(
                    source_name="NOAA CFSv2 E3",
                    initialization=initialization,
                    climatology=climatology,
                ),
            )
            artifacts.append(
                MapArtifact(
                    source_id="cfsv2-e3",
                    variable=variable,
                    view=ForecastView.ANOMALY,
                    valid_month=valid_month,
                    path=relative_path.as_posix(),
                    run_id=run_id,
                    initialization=initialization,
                    climatology=climatology,
                    member_treatment="CPC-published 40-member E3 ensemble mean",
                )
            )
    return artifacts
