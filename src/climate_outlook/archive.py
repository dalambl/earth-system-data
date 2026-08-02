from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ArchiveChunk(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_id: str = Field(min_length=1)
    kind: Literal["realtime", "reforecast"]
    initialization: str = Field(min_length=1)
    variable: str = Field(min_length=1)
    member: str | None = None

    @property
    def key(self) -> str:
        return ":".join(
            [self.kind, self.initialization, self.variable, self.member or "all-members"]
        )


class ArchiveEstimate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    objects: int = Field(ge=0)
    bytes: int = Field(ge=0)


class ArchiveState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(min_length=1)
    in_progress: dict[str, ArchiveChunk] = Field(default_factory=dict)
    completed: dict[str, str] = Field(default_factory=dict)


def estimate_download(sizes: list[int]) -> ArchiveEstimate:
    assert all(size >= 0 for size in sizes), "Download sizes must be non-negative"
    return ArchiveEstimate(objects=len(sizes), bytes=sum(sizes))


def _state_path(data_dir: Path, source_id: str) -> Path:
    return data_dir / "state" / "archives" / f"{source_id}.json"


def load_archive_state(data_dir: Path, source_id: str) -> ArchiveState:
    path = _state_path(data_dir, source_id)
    if not path.exists():
        return ArchiveState(source_id=source_id)
    return ArchiveState.model_validate_json(path.read_text())


def _write_archive_state(data_dir: Path, state: ArchiveState) -> None:
    path = _state_path(data_dir, state.source_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(state.model_dump(mode="json"), indent=2) + "\n")
    temporary.replace(path)


def reserve_chunk(data_dir: Path, chunk: ArchiveChunk) -> ArchiveState:
    state = load_archive_state(data_dir, chunk.source_id)
    if chunk.key not in state.completed:
        state.in_progress[chunk.key] = chunk
        _write_archive_state(data_dir, state)
    return state


def complete_chunk(data_dir: Path, chunk: ArchiveChunk, required_paths: list[Path]) -> ArchiveState:
    assert all(path.exists() for path in required_paths), "A complete archive chunk needs all files"
    state = reserve_chunk(data_dir, chunk)
    state.in_progress.pop(chunk.key, None)
    state.completed[chunk.key] = datetime.now(UTC).isoformat()
    _write_archive_state(data_dir, state)
    return state
