from __future__ import annotations

import argparse
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from earth_system_data.catalog import catalog_path, write_catalog


def build_site(data_dir: Path) -> Path:
    rendered = data_dir / "rendered"
    rendered.mkdir(parents=True, exist_ok=True)
    if not catalog_path(data_dir).exists():
        write_catalog(data_dir, [])
    assets = Path(__file__).with_name("static")
    for name in ["index.html", "app.js", "style.css"]:
        shutil.copy2(assets / name, rendered / name)
    return rendered


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve the local forecast catalog.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--port", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    directory = build_site(args.data_dir)
    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    port = server.server_address[1]
    print(f"Forecast site available at http://127.0.0.1:{port}", flush=True)
    server.serve_forever()
