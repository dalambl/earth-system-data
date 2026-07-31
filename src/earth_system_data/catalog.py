from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from earth_system_data.models import ForecastCatalog, MapArtifact
from earth_system_data.sources import source_profiles


def catalog_path(data_dir: Path) -> Path:
    return data_dir / "rendered" / "catalog.json"


def load_catalog(data_dir: Path) -> ForecastCatalog:
    path = catalog_path(data_dir)
    if not path.exists():
        return ForecastCatalog(
            generated_at=datetime.now(UTC), sources=source_profiles(), artifacts=[]
        )
    return ForecastCatalog.model_validate_json(path.read_text())


def write_catalog(data_dir: Path, artifacts: list[MapArtifact]) -> ForecastCatalog:
    catalog = ForecastCatalog(
        generated_at=datetime.now(UTC),
        sources=source_profiles(),
        artifacts=artifacts,
    )
    path = catalog_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(catalog.model_dump(mode="json"), indent=2) + "\n")
    return catalog
