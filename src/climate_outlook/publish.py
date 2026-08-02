from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from climate_outlook.catalog import load_catalog
from climate_outlook.site import build_site

HEADERS = """/catalog.json
  Cache-Control: no-cache

/maps/*
  Cache-Control: public, max-age=31536000, immutable
"""


def _relative_artifact_path(path: str) -> Path:
    artifact_path = Path(path)
    if artifact_path.is_absolute() or ".." in artifact_path.parts:
        raise ValueError(f"Catalog artifact path must be relative: {path}")
    return artifact_path


def validate_public_site(site_dir: Path) -> None:
    catalog = load_catalog(site_dir.parent)
    artifact_paths = [_relative_artifact_path(artifact.path) for artifact in catalog.artifacts]
    if len(artifact_paths) != len(set(artifact_paths)):
        raise ValueError("Catalog contains duplicate public artifact paths")
    expected = {
        Path("index.html"),
        Path("app.js"),
        Path("style.css"),
        Path("catalog.json"),
        Path("_headers"),
        *artifact_paths,
    }
    actual = {path.relative_to(site_dir) for path in site_dir.rglob("*") if path.is_file()}
    if actual != expected:
        raise ValueError("Public site does not exactly match its catalog")


def prepare_public_site(data_dir: Path, output_dir: Path) -> Path:
    rendered = build_site(data_dir)
    catalog = load_catalog(data_dir)
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in ["index.html", "app.js", "style.css", "catalog.json"]:
        shutil.copy2(rendered / name, output_dir / name)
    for artifact in catalog.artifacts:
        artifact_path = _relative_artifact_path(artifact.path)
        source = rendered / artifact_path
        destination = output_dir / artifact_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    (output_dir / "_headers").write_text(HEADERS)
    validate_public_site(output_dir)
    return output_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Prepare generated forecast maps for publication.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/public"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output = prepare_public_site(args.data_dir, args.output_dir)
    print(f"Prepared public site in {output}")
