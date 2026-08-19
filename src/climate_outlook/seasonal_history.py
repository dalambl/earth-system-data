from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import cdsapi
import pandas as pd
import xarray as xr

from climate_outlook.archive import (
    ArchiveChunk,
    complete_chunk,
    estimate_download,
    load_archive_state,
)
from climate_outlook.provenance import write_run_manifest
from climate_outlook.regions import EUROPE, NORTH_AMERICA, Region
from climate_outlook.seas5 import DWD_SOURCE, METEO_FRANCE_SOURCE, SEAS5_SOURCE, SeasonalSource

DATASET = "seasonal-monthly-single-levels"
VARIABLES = [
    "2m_temperature",
    "total_precipitation",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
]
SOURCES = {source.id: source for source in [SEAS5_SOURCE, METEO_FRANCE_SOURCE, DWD_SOURCE]}


def latest_available_initialization(now: datetime | None = None) -> pd.Timestamp:
    current = cast(pd.Timestamp, pd.Timestamp(now or datetime.now(UTC)).tz_convert("UTC"))
    if current.day < 10:
        current = current - pd.DateOffset(months=1)
    return current.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def initializations(start: str, end: str) -> list[pd.Timestamp]:
    first = pd.Timestamp(start).replace(day=1)
    last = pd.Timestamp(end).replace(day=1)
    assert first <= last, "The archive start must not be after its end"
    return list(pd.date_range(first, last, freq="MS"))


def _run_id(
    source: SeasonalSource, initialization: pd.Timestamp, region: Region = NORTH_AMERICA
) -> str:
    suffix = "" if region is NORTH_AMERICA else f"-{region.id.value}"
    return f"{source.id}-{initialization:%Y%m}-system{source.system}{suffix}"


def _request(
    source: SeasonalSource, initialization: pd.Timestamp, region: Region = NORTH_AMERICA
) -> dict[str, object]:
    return {
        "originating_centre": source.originating_centre,
        "system": source.system,
        "variable": VARIABLES,
        "product_type": ["monthly_mean"],
        "year": [f"{initialization:%Y}"],
        "month": [f"{initialization:%m}"],
        "leadtime_month": ["1", "2", "3", "4", "5", "6"],
        "area": region.cds_area,
        "data_format": "netcdf",
    }


def _chunk(
    source: SeasonalSource, initialization: pd.Timestamp, region: Region = NORTH_AMERICA
) -> ArchiveChunk:
    return ArchiveChunk(
        source_id=source.id,
        kind="realtime",
        initialization=f"{initialization:%Y-%m-%d}",
        variable=(
            "monthly-members" if region is NORTH_AMERICA else f"{region.id.value}-monthly-members"
        ),
    )


def _raw_run_dir(
    data_dir: Path, source: SeasonalSource, initialization: pd.Timestamp, region: Region
) -> Path:
    run_dir = data_dir / "raw" / source.id / _run_id(source, initialization, region)
    output = run_dir / "monthly-members.nc"
    request = _request(source, initialization, region)
    request_path = run_dir / "request.json"
    previous_request = json.loads(request_path.read_text()) if request_path.exists() else None
    run_dir.mkdir(parents=True, exist_ok=True)
    request_path.write_text(json.dumps(request, indent=2) + "\n")
    if previous_request != request and output.exists():
        output.unlink()
    if not output.exists():
        cdsapi.Client(progress=False).retrieve(DATASET, request, output)
    return run_dir


def _normalize(
    data_dir: Path,
    source: SeasonalSource,
    initialization: pd.Timestamp,
    run_dir: Path,
    region: Region,
) -> Path:
    with xr.open_dataset(run_dir / "monthly-members.nc") as raw:
        dataset = raw.load()
    if "latitude" in dataset.coords:
        dataset = dataset.sortby("latitude")
    if "longitude" in dataset.coords:
        dataset = dataset.sortby("longitude")
    dataset.attrs = {
        **dataset.attrs,
        "source": source.name,
        "run_id": run_dir.name,
        "initialization": f"{initialization:%Y-%m-%d}",
        "region": region.id.value,
        "system": source.system,
        "retrieved_at": datetime.now(UTC).isoformat(),
    }
    output = data_dir / "normalized" / source.id / f"{run_dir.name}.zarr"
    output.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_zarr(output, mode="w")
    return output


def archive_initialization(
    data_dir: Path,
    source: SeasonalSource,
    initialization: pd.Timestamp,
    region: Region = NORTH_AMERICA,
) -> tuple[Path, Path]:
    run_dir = _raw_run_dir(data_dir, source, initialization, region)
    normalized = _normalize(data_dir, source, initialization, run_dir, region)
    write_run_manifest(
        run_dir,
        source_id=source.id,
        run_id=run_dir.name,
        initialization=f"{initialization:%Y-%m-%d}",
        climatology="Not derived: source-native monthly forecast fields",
        request=_request(source, initialization, region),
    )
    complete_chunk(
        data_dir,
        _chunk(source, initialization, region),
        [run_dir / "manifest.json", normalized / "zarr.json"],
    )
    return run_dir, normalized


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Archive monthly member forecasts for the active C3S seasonal sources."
    )
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--start", default="2026-01")
    parser.add_argument("--end", default=latest_available_initialization().strftime("%Y-%m"))
    parser.add_argument("--sources", nargs="+", choices=sorted(SOURCES), default=sorted(SOURCES))
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    months = initializations(args.start, args.end)
    for source_id in args.sources:
        source = SOURCES[source_id]
        state = load_archive_state(args.data_dir, source.id)
        pending = [
            (month, region)
            for region in [NORTH_AMERICA, EUROPE]
            for month in months
            if _chunk(source, month, region).key not in state.completed
        ]
        raw_directory = args.data_dir / "raw" / source.id
        known_sizes = [
            path.stat().st_size
            for filename in ["monthly-members.nc", "anomaly-members.nc"]
            for path in raw_directory.glob(f"*/{filename}")
        ]
        average_bytes = sum(known_sizes) // len(known_sizes) if known_sizes else 0
        estimate = estimate_download([average_bytes] * len(pending))
        print(
            f"{source.name}: selected {len(months)} monthly runs in two regions; {len(pending)} pending; "
            f"estimated raw download {estimate.bytes} bytes from {len(known_sizes)} local sample(s)"
        )
        if not args.dry_run:
            for index, (initialization, region) in enumerate(pending, start=1):
                run_dir, normalized = archive_initialization(
                    args.data_dir, source, initialization, region
                )
                print(
                    f"[{index}/{len(pending)}] Archived {run_dir.name} -> {normalized}", flush=True
                )
