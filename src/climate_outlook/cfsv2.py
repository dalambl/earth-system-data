from __future__ import annotations

import argparse
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path

import httpx
import xarray as xr

from climate_outlook.catalog import load_catalog, write_catalog
from climate_outlook.composite import build_mean_anomaly_composites
from climate_outlook.models import ForecastRegion, ForecastVariable, ForecastView, MapArtifact
from climate_outlook.provenance import write_run_manifest
from climate_outlook.regions import EUROPE, NORTH_AMERICA, Region
from climate_outlook.render import RenderMetadata, render_anomaly, render_probability
from climate_outlook.site import build_site

CFSV2_URLS = {
    ForecastVariable.TEMPERATURE: "https://www.cpc.ncep.noaa.gov/products/CFSv2/dataInd3/glbT2mMon.nc",
    ForecastVariable.PRECIPITATION: "https://www.cpc.ncep.noaa.gov/products/CFSv2/dataInd3/glbPrecMon.nc",
}

MONTHLY_PAGE_URL = "https://www.cpc.ncep.noaa.gov/products/CFSv2/monthly/"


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


def _issue_month(initialization: str) -> str:
    dates = re.findall(r"\d{8}", initialization)
    latest_initialization = dates[-1] if dates else _run_id(initialization).rsplit("-", 1)[-1]
    return f"{latest_initialization[:4]}-{latest_initialization[4:6]}"


def _is_month_start(initialization: str) -> bool:
    dates = re.findall(r"\d{8}", initialization)
    latest_initialization = dates[-1] if dates else _run_id(initialization).rsplit("-", 1)[-1]
    return latest_initialization.endswith("01")


def _download(url: str, output: Path) -> None:
    response = httpx.get(url, follow_redirects=True, timeout=60)
    response.raise_for_status()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(response.content)


def _raw_run_dir(data_dir: Path) -> Path | None:
    staging = data_dir / "raw" / "cfsv2" / ".staging"
    temperature = staging / "glbT2mMon.nc"
    _download(CFSV2_URLS[ForecastVariable.TEMPERATURE], temperature)
    with xr.open_dataset(temperature) as dataset:
        initialization = dataset.anom.attrs["initial_time"]
        run_id = _run_id(initialization)
    run_dir = data_dir / "raw" / "cfsv2" / run_id
    if not run_dir.exists():
        run_dir.mkdir(parents=True)
        shutil.move(temperature, run_dir / temperature.name)
        _download(CFSV2_URLS[ForecastVariable.PRECIPITATION], run_dir / "glbPrecMon.nc")
    shutil.rmtree(staging)
    return run_dir


def _latest_probability_urls() -> tuple[str, str]:
    page = httpx.get(MONTHLY_PAGE_URL, follow_redirects=True, timeout=60)
    page.raise_for_status()
    temperature = re.search(r"data/(CFSv2\.NaT2mProb\.\d{8}\.\d{6}\.nc)", page.text)
    precipitation = re.search(r"data/(CFSv2\.NaPrecProb\.\d{8}\.\d{6}\.nc)", page.text)
    assert temperature and precipitation, "Could not find CPC CFSv2 monthly probability files"
    return (
        f"{MONTHLY_PAGE_URL}data/{temperature.group(1)}",
        f"{MONTHLY_PAGE_URL}data/{precipitation.group(1)}",
    )


def _probability_run_dir(data_dir: Path) -> Path | None:
    temperature_url, precipitation_url = _latest_probability_urls()
    staging = data_dir / "raw" / "cfsv2" / ".staging-probability"
    temperature = staging / "temperature-probability.nc"
    _download(temperature_url, temperature)
    with xr.open_dataset(temperature) as dataset:
        initial_time = dataset.proba.attrs["initial_time"]
        valid_month = dataset.proba.time.dt.strftime("%Y%m").item()
    run_dir = data_dir / "raw" / "cfsv2" / f"cfsv2-monthly-{initial_time}-{valid_month}"
    if not run_dir.exists():
        run_dir.mkdir(parents=True)
        shutil.move(temperature, run_dir / temperature.name)
        _download(precipitation_url, run_dir / "precipitation-probability.nc")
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


def _probability(path: Path, variable: ForecastVariable) -> tuple[xr.DataArray, str, str]:
    with xr.open_dataset(path) as dataset:
        above = dataset.proba.isel(ens=0, lev=0, drop=True).load()
        below = dataset.probb.isel(ens=0, lev=0, drop=True).load()
        near = dataset.probn.isel(ens=0, lev=0, drop=True).load()
        initial_time = above.attrs["initial_time"]
        climatology = above.attrs["climatoloy_period"]
    dominant = xr.where(
        (above >= below) & (above >= near),
        above,
        xr.where((below >= above) & (below >= near), -below, 0),
    )
    dominant = dominant.rename({"time": "valid_month", "lat": "latitude", "lon": "longitude"})
    dominant = dominant.assign_coords(longitude=((dominant.longitude + 180) % 360) - 180).sortby(
        "longitude"
    )
    dominant.name = f"{variable.value}_probability"
    dominant.attrs = {"units": "%"}
    return dominant, initial_time, climatology


def _map_path(
    region: Region,
    variable: ForecastVariable,
    view: ForecastView,
    issue_month: str,
    valid_month: str,
) -> Path:
    return (
        Path("maps")
        / (Path() if region.id is ForecastRegion.NORTH_AMERICA else Path(region.id.value))
        / variable.value
        / view.value
        / issue_month
        / valid_month
        / "cfsv2-e3.png"
    )


def _refresh_anomalies(data_dir: Path, region: Region) -> list[MapArtifact]:
    run_dir = _raw_run_dir(data_dir)
    if run_dir is None:
        return []
    temperature, initialization, climatology = _anomaly(
        run_dir / "glbT2mMon.nc", ForecastVariable.TEMPERATURE
    )
    precipitation, _, _ = _anomaly(run_dir / "glbPrecMon.nc", ForecastVariable.PRECIPITATION)
    run_id = run_dir.name
    issue_month = _issue_month(initialization)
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
    write_run_manifest(
        run_dir,
        source_id="cfsv2-e3",
        run_id=run_id,
        initialization=initialization,
        climatology=climatology,
        request={"urls": {variable.value: url for variable, url in CFSV2_URLS.items()}},
    )

    artifacts: list[MapArtifact] = []
    for variable, values in [
        (ForecastVariable.TEMPERATURE, temperature),
        (ForecastVariable.PRECIPITATION, precipitation),
    ]:
        for month in values.valid_month:
            month_values = values.sel(valid_month=month)
            valid_month = month_values.valid_month.dt.strftime("%Y-%m").item()
            relative_path = _map_path(
                region, variable, ForecastView.ANOMALY, issue_month, valid_month
            )
            render_anomaly(
                month_values,
                variable,
                data_dir / "rendered" / relative_path,
                RenderMetadata(
                    source_name="NOAA CFSv2 E3",
                    initialization=initialization,
                    climatology=climatology,
                    region=region.id,
                ),
            )
            artifacts.append(
                MapArtifact(
                    source_id="cfsv2-e3",
                    region=region.id,
                    variable=variable,
                    view=ForecastView.ANOMALY,
                    issue_month=issue_month,
                    valid_month=valid_month,
                    path=relative_path.as_posix(),
                    run_id=run_id,
                    initialization=initialization,
                    climatology=climatology,
                    member_treatment="CPC-published 40-member E3 ensemble mean",
                )
            )
    return artifacts


def _refresh_probability(data_dir: Path, region: Region) -> list[MapArtifact]:
    run_dir = _probability_run_dir(data_dir)
    if run_dir is None:
        return []
    temperature, initialization, climatology = _probability(
        run_dir / "temperature-probability.nc", ForecastVariable.TEMPERATURE
    )
    precipitation, _, _ = _probability(
        run_dir / "precipitation-probability.nc", ForecastVariable.PRECIPITATION
    )
    run_id = run_dir.name
    issue_month = _issue_month(initialization)
    normalized = xr.Dataset({temperature.name: temperature, precipitation.name: precipitation})
    normalized.attrs = {
        "source": "NOAA CFSv2 monthly probability",
        "run_id": run_id,
        "initialization": initialization,
        "climatology": climatology,
        "retrieved_at": datetime.now(UTC).isoformat(),
    }
    normalized_path = data_dir / "normalized" / "cfsv2" / f"{run_id}.zarr"
    normalized_path.parent.mkdir(parents=True, exist_ok=True)
    normalized.to_zarr(normalized_path, mode="w")
    write_run_manifest(
        run_dir,
        source_id="cfsv2-e3",
        run_id=run_id,
        initialization=initialization,
        climatology=climatology,
        request={
            "product": "CPC monthly probability",
            "valid_month": temperature.valid_month.dt.strftime("%Y-%m").item(),
        },
    )

    artifacts: list[MapArtifact] = []
    for variable, values in [
        (ForecastVariable.TEMPERATURE, temperature),
        (ForecastVariable.PRECIPITATION, precipitation),
    ]:
        month_values = values.isel(valid_month=0)
        valid_month = month_values.valid_month.dt.strftime("%Y-%m").item()
        relative_path = _map_path(
            region, variable, ForecastView.PROBABILITY, issue_month, valid_month
        )
        render_probability(
            month_values,
            data_dir / "rendered" / relative_path,
            RenderMetadata(
                source_name="NOAA CFSv2",
                initialization=initialization,
                climatology=climatology,
                region=region.id,
            ),
        )
        artifacts.append(
            MapArtifact(
                source_id="cfsv2-e3",
                region=region.id,
                variable=variable,
                view=ForecastView.PROBABILITY,
                issue_month=issue_month,
                valid_month=valid_month,
                path=relative_path.as_posix(),
                run_id=run_id,
                initialization=initialization,
                climatology=climatology,
                member_treatment=(
                    "CPC-published below/near/above-normal probability; colours show the "
                    "most likely category"
                ),
            )
        )
    return artifacts


def refresh(data_dir: Path, region: Region = NORTH_AMERICA) -> list[MapArtifact]:
    return [*_refresh_anomalies(data_dir, region), *_refresh_probability(data_dir, region)]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Refresh current CFSv2 forecast artifacts.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    existing = load_catalog(args.data_dir)
    artifacts = refresh(args.data_dir, NORTH_AMERICA)
    artifacts.extend(refresh(args.data_dir, EUROPE))
    current_issues = {artifact.issue_month for artifact in artifacts}
    composite_inputs = [
        artifact
        for artifact in existing.artifacts
        if artifact.source_id == "ecmwf-seas5"
        and artifact.issue_month in current_issues
        and (args.data_dir / "normalized" / "ecmwf-seas5" / f"{artifact.run_id}.zarr").exists()
    ]
    artifacts.extend(build_mean_anomaly_composites(args.data_dir, [*composite_inputs, *artifacts]))
    catalog = write_catalog(args.data_dir, artifacts)
    build_site(args.data_dir)
    print(
        f"Refreshed {len(artifacts)} CFSv2 maps; catalog now contains {len(catalog.artifacts)} maps"
    )
