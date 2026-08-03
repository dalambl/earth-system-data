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

DATASET = "seasonal-monthly-single-levels"
SOURCE_ID = "met-office-glosea6"
AREA = [60, -150, 15, -45]
VARIABLES = [
    "2m_temperature",
    "total_precipitation",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
]
SYSTEMS = [
    ("2020-01", "2020-04", "14"),
    ("2020-05", "2021-02", "15"),
    ("2021-03", "2022-02", "600"),
    ("2022-03", "2023-02", "601"),
    ("2023-03", "2024-02", "602"),
    ("2024-03", "2025-02", "603"),
    ("2025-03", "2026-02", "604"),
    ("2026-03", "2026-03", "605"),
    ("2026-04", None, "610"),
]


def system_for(initialization: pd.Timestamp) -> str:
    month = initialization.strftime("%Y-%m")
    for start, end, system in SYSTEMS:
        if start <= month and (end is None or month <= end):
            return system
    raise ValueError(f"No UK Met Office seasonal system is configured for {month}")


def latest_available_initialization(now: datetime | None = None) -> pd.Timestamp:
    current = pd.Timestamp(now or datetime.now(UTC)).tz_convert("UTC")
    year, month = int(current.year), int(current.month)
    if current.day < 10:
        year, month = (year - 1, 12) if month == 1 else (year, month - 1)
    return cast(pd.Timestamp, pd.Timestamp(year=year, month=month, day=1))


def initializations(start: str, end: str | None = None) -> list[pd.Timestamp]:
    first = pd.Timestamp(start).replace(day=1)
    last = pd.Timestamp(end).replace(day=1) if end else latest_available_initialization()
    return list(pd.date_range(first, last, freq="MS"))


def _run_id(initialization: pd.Timestamp) -> str:
    return f"{SOURCE_ID}-{initialization:%Y%m}-system{system_for(initialization)}"


def _request(initialization: pd.Timestamp) -> dict[str, object]:
    return {
        "originating_centre": "ukmo",
        "system": system_for(initialization),
        "variable": VARIABLES,
        "product_type": ["monthly_mean"],
        "year": [f"{initialization:%Y}"],
        "month": [f"{initialization:%m}"],
        "leadtime_month": ["1", "2", "3", "4", "5", "6"],
        "area": AREA,
        "data_format": "netcdf",
    }


def _raw_run_dir(data_dir: Path, initialization: pd.Timestamp) -> Path:
    run_dir = data_dir / "raw" / SOURCE_ID / _run_id(initialization)
    output = run_dir / "monthly-members.nc"
    request = _request(initialization)
    request_path = run_dir / "request.json"
    previous_request = json.loads(request_path.read_text()) if request_path.exists() else None
    run_dir.mkdir(parents=True, exist_ok=True)
    request_path.write_text(json.dumps(request, indent=2) + "\n")
    if previous_request != request and output.exists():
        output.unlink()
    if not output.exists():
        cdsapi.Client(progress=False).retrieve(DATASET, request, output)
    return run_dir


def _normalize(run_dir: Path, data_dir: Path, initialization: pd.Timestamp) -> Path:
    with xr.open_dataset(run_dir / "monthly-members.nc") as source:
        dataset = source.load()
    dataset = dataset.sortby("latitude").sortby("longitude")
    dataset.attrs = {
        **dataset.attrs,
        "source": "UK Met Office seasonal forecast",
        "run_id": run_dir.name,
        "initialization": f"{initialization:%Y-%m-%d}",
        "system": system_for(initialization),
        "retrieved_at": datetime.now(UTC).isoformat(),
    }
    output = data_dir / "normalized" / SOURCE_ID / f"{run_dir.name}.zarr"
    output.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_zarr(output, mode="w")
    return output


def archive_initialization(data_dir: Path, initialization: pd.Timestamp) -> tuple[Path, Path]:
    run_dir = _raw_run_dir(data_dir, initialization)
    normalized = _normalize(run_dir, data_dir, initialization)
    write_run_manifest(
        run_dir,
        source_id=SOURCE_ID,
        run_id=run_dir.name,
        initialization=f"{initialization:%Y-%m-%d}",
        climatology="Not derived: source-native monthly forecast fields",
        request=_request(initialization),
    )
    complete_chunk(
        data_dir,
        ArchiveChunk(
            source_id=SOURCE_ID,
            kind="realtime",
            initialization=f"{initialization:%Y-%m-%d}",
            variable="monthly-members",
        ),
        [run_dir / "manifest.json", normalized / "zarr.json"],
    )
    return run_dir, normalized


def _chunk(initialization: pd.Timestamp) -> ArchiveChunk:
    return ArchiveChunk(
        source_id=SOURCE_ID,
        kind="realtime",
        initialization=f"{initialization:%Y-%m-%d}",
        variable="monthly-members",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Archive UK Met Office seasonal monthly-member history from CDS."
    )
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--start", default="2020-01")
    parser.add_argument("--end")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    months = initializations(args.start, args.end)
    assert months, "No initializations selected"
    archive_state = load_archive_state(args.data_dir, SOURCE_ID)
    pending = [month for month in months if _chunk(month).key not in archive_state.completed]
    known_sizes = (
        [
            path.stat().st_size
            for path in (args.data_dir / "raw" / SOURCE_ID).glob("*/monthly-members.nc")
        ]
        if (args.data_dir / "raw" / SOURCE_ID).exists()
        else []
    )
    average_bytes = sum(known_sizes) // len(known_sizes) if known_sizes else 0
    estimate = estimate_download([average_bytes] * len(pending))
    print(
        f"Selected {len(months)} monthly UK Met Office runs from {months[0]:%Y-%m} "
        f"through {months[-1]:%Y-%m}; {len(pending)} pending; estimated raw download: "
        f"{estimate.bytes} bytes from {len(known_sizes)} local sample(s)"
    )
    if args.dry_run:
        return
    for index, initialization in enumerate(pending, start=1):
        run_dir, normalized = archive_initialization(args.data_dir, initialization)
        print(f"[{index}/{len(pending)}] Archived {run_dir.name} -> {normalized}", flush=True)
