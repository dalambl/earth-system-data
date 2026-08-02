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


def prepare_public_site(data_dir: Path, output_dir: Path) -> Path:
    rendered = build_site(data_dir)
    catalog = load_catalog(data_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in ["index.html", "app.js", "style.css", "catalog.json"]:
        shutil.copy2(rendered / name, output_dir / name)
    for artifact in catalog.artifacts:
        source = rendered / artifact.path
        destination = output_dir / artifact.path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    (output_dir / "_headers").write_text(HEADERS)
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
