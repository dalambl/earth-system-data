from __future__ import annotations

import argparse
from pathlib import Path

from climate_outlook.archive import ArchiveChunk, complete_chunk
from climate_outlook.catalog import write_catalog
from climate_outlook.cfsv2 import refresh as refresh_cfsv2
from climate_outlook.composite import build_mean_anomaly_composites
from climate_outlook.models import MapArtifact
from climate_outlook.seas5 import (
    DWD_SOURCE,
    METEO_FRANCE_SOURCE,
)
from climate_outlook.seas5 import (
    refresh as refresh_seas5,
)
from climate_outlook.site import build_site


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Refresh local forecast artifacts.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    return parser.parse_args()


def _archive_realtime_runs(data_dir: Path, artifacts: list[MapArtifact]) -> None:
    directories = {
        "cfsv2-e3": "cfsv2",
        "ecmwf-seas5": "ecmwf-seas5",
        "meteo-france-system9": "meteo-france-system9",
        "dwd-gcfs-system22": "dwd-gcfs-system22",
    }
    seen: set[tuple[str, str, str]] = set()
    for artifact in artifacts:
        if artifact.source_id not in directories:
            continue
        key = (artifact.source_id, artifact.run_id, artifact.variable.value)
        if key in seen:
            continue
        seen.add(key)
        directory = directories[artifact.source_id]
        complete_chunk(
            data_dir,
            ArchiveChunk(
                source_id=artifact.source_id,
                kind="realtime",
                initialization=artifact.initialization,
                variable=artifact.variable.value,
            ),
            [
                data_dir / "raw" / directory / artifact.run_id / "manifest.json",
                data_dir / "normalized" / directory / f"{artifact.run_id}.zarr" / "zarr.json",
            ],
        )


def main() -> None:
    args = parse_args()
    artifacts = [
        *refresh_cfsv2(args.data_dir),
        *refresh_seas5(args.data_dir),
        *refresh_seas5(args.data_dir, METEO_FRANCE_SOURCE),
        *refresh_seas5(args.data_dir, DWD_SOURCE),
    ]
    _archive_realtime_runs(args.data_dir, artifacts)
    artifacts.extend(build_mean_anomaly_composites(args.data_dir, artifacts))
    catalog = write_catalog(args.data_dir, artifacts)
    build_site(args.data_dir)
    print(f"Refreshed {len(catalog.artifacts)} local forecast maps in {args.data_dir / 'rendered'}")
