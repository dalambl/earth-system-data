from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from climate_outlook.models import ForecastCatalog, MapArtifact
from climate_outlook.sources import source_profiles


def catalog_path(data_dir: Path) -> Path:
    return data_dir / "rendered" / "catalog.json"


def load_catalog(data_dir: Path) -> ForecastCatalog:
    path = catalog_path(data_dir)
    if not path.exists():
        return ForecastCatalog(
            generated_at=datetime.now(UTC), sources=source_profiles(), artifacts=[]
        )
    try:
        return ForecastCatalog.model_validate_json(path.read_text())
    except ValidationError:
        return ForecastCatalog(
            generated_at=datetime.now(UTC), sources=source_profiles(), artifacts=[]
        )


def write_catalog(data_dir: Path, artifacts: list[MapArtifact]) -> ForecastCatalog:
    existing = load_catalog(data_dir).artifacts
    by_path = {artifact.path: artifact for artifact in [*existing, *artifacts]}
    catalog = ForecastCatalog(
        generated_at=datetime.now(UTC),
        sources=source_profiles(),
        artifacts=list(by_path.values()),
    )
    path = catalog_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(catalog.model_dump(mode="json"), indent=2) + "\n")
    return catalog
