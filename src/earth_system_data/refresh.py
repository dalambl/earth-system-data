from __future__ import annotations

import argparse
from pathlib import Path

from earth_system_data.catalog import write_catalog
from earth_system_data.cfsv2 import refresh as refresh_cfsv2
from earth_system_data.seas5 import refresh as refresh_seas5
from earth_system_data.site import build_site


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Refresh local forecast artifacts.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    artifacts = [*refresh_cfsv2(args.data_dir), *refresh_seas5(args.data_dir)]
    catalog = write_catalog(args.data_dir, artifacts)
    build_site(args.data_dir)
    print(f"Refreshed {len(catalog.artifacts)} local forecast maps in {args.data_dir / 'rendered'}")
