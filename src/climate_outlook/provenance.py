from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def write_run_manifest(
    run_dir: Path,
    *,
    source_id: str,
    run_id: str,
    initialization: str,
    climatology: str,
    request: dict[str, Any],
) -> None:
    files = [
        {
            "path": path.relative_to(run_dir).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": _sha256(path),
        }
        for path in sorted(run_dir.rglob("*"))
        if path.is_file() and path.name != "manifest.json"
    ]
    manifest = {
        "source_id": source_id,
        "run_id": run_id,
        "initialization": initialization,
        "climatology": climatology,
        "retrieved_at": datetime.now(UTC).isoformat(),
        "request": request,
        "files": files,
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
