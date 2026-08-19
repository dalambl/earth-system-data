import pytest

from climate_outlook.archive import (
    ArchiveChunk,
    complete_chunk,
    estimate_download,
    load_archive_state,
    reserve_chunk,
)
from climate_outlook.models import ForecastVariable, ForecastView, MapArtifact
from climate_outlook.refresh import _archive_realtime_runs


def test_archive_estimate_counts_objects_and_bytes() -> None:
    assert estimate_download([4, 8, 15]).model_dump() == {"objects": 3, "bytes": 27}


def test_archive_chunk_is_resumable_and_only_completes_with_all_files(tmp_path) -> None:
    chunk = ArchiveChunk(
        source_id="example",
        kind="reforecast",
        initialization="1993-01-01",
        variable="temperature",
        member="001",
    )
    state = reserve_chunk(tmp_path, chunk)

    assert state.in_progress == {chunk.key: chunk}
    assert not state.completed
    with pytest.raises(AssertionError, match="needs all files"):
        complete_chunk(tmp_path, chunk, [tmp_path / "missing.nc"])

    raw = tmp_path / "raw.nc"
    raw.write_bytes(b"forecast")
    complete_chunk(tmp_path, chunk, [raw])
    saved = load_archive_state(tmp_path, "example")

    assert not saved.in_progress
    assert chunk.key in saved.completed


def test_refresh_marks_complete_local_realtime_runs(tmp_path) -> None:
    run_id = "cfsv2-e3-20260721-20260730"
    raw = tmp_path / "raw" / "cfsv2" / run_id
    normalized = tmp_path / "normalized" / "cfsv2" / f"{run_id}.zarr"
    raw.mkdir(parents=True)
    normalized.mkdir(parents=True)
    (raw / "manifest.json").write_text("{}")
    (normalized / "zarr.json").write_text("{}")
    artifact = MapArtifact(
        source_id="cfsv2-e3",
        variable=ForecastVariable.TEMPERATURE,
        view=ForecastView.ANOMALY,
        issue_month="2026-07",
        valid_month="2026-08",
        path="maps/temperature/anomaly/2026-07/2026-08/cfsv2-e3.png",
        run_id=run_id,
        initialization="Jul. 21-30 2026",
        climatology="1991-2020",
        member_treatment="CPC-published mean",
    )

    _archive_realtime_runs(tmp_path, [artifact])

    assert load_archive_state(tmp_path, "cfsv2-e3").completed
