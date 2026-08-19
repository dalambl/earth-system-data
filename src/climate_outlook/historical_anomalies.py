from __future__ import annotations

import argparse
from pathlib import Path

from climate_outlook.archive import ArchiveChunk, complete_chunk, load_archive_state
from climate_outlook.catalog import load_catalog, write_catalog
from climate_outlook.regions import EUROPE, NORTH_AMERICA, Region
from climate_outlook.seas5 import (
    refresh_initialization,
)
from climate_outlook.seasonal_history import (
    SOURCES,
    initializations,
    latest_available_initialization,
)


def _chunk(source_id: str, initialization: str, region: Region) -> ArchiveChunk:
    return ArchiveChunk(
        source_id=source_id,
        kind="realtime",
        initialization=f"{initialization}-01",
        variable=(
            "anomaly-members" if region is NORTH_AMERICA else f"{region.id.value}-anomaly-members"
        ),
    )


def archive_anomalies(data_dir: Path, start: str, end: str, source_ids: list[str]):
    artifacts = []
    for source_id in source_ids:
        source = SOURCES[source_id]
        state = load_archive_state(data_dir, source_id)
        for region in [NORTH_AMERICA, EUROPE]:
            for initialization in initializations(start, end):
                chunk = _chunk(source_id, initialization.strftime("%Y-%m"), region)
                if chunk.key in state.completed:
                    continue
                artifacts.extend(refresh_initialization(data_dir, initialization, source, region))
                suffix = "" if region is NORTH_AMERICA else f"-{region.id.value}"
                run_id = f"{source.id}-{initialization:%Y%m}{suffix}"
                complete_chunk(
                    data_dir,
                    chunk,
                    [
                        data_dir / "raw" / source.id / run_id / "manifest.json",
                        data_dir / "normalized" / source.id / f"{run_id}.zarr" / "zarr.json",
                    ],
                )
    return artifacts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Archive C3S postprocessed anomaly members for historical dashboard views."
    )
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--start", default="2026-01")
    parser.add_argument("--end", default=latest_available_initialization().strftime("%Y-%m"))
    parser.add_argument("--sources", nargs="+", choices=sorted(SOURCES), default=sorted(SOURCES))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    artifacts = archive_anomalies(args.data_dir, args.start, args.end, args.sources)
    catalog = load_catalog(args.data_dir)
    write_catalog(args.data_dir, [*catalog.artifacts, *artifacts])
    print(f"Archived {len(artifacts)} historical anomaly-map artifacts")
