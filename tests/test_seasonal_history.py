import json
from datetime import UTC, datetime

import xarray as xr

from climate_outlook.archive import load_archive_state
from climate_outlook.seas5 import DWD_SOURCE
from climate_outlook.seasonal_history import (
    _request,
    archive_initialization,
    initializations,
    latest_available_initialization,
)


def test_active_seasonal_history_uses_monthly_member_requests() -> None:
    request = _request(DWD_SOURCE, initializations("2026-01", "2026-01")[0])

    assert request["originating_centre"] == "dwd"
    assert request["system"] == "22"
    assert request["product_type"] == ["monthly_mean"]
    assert request["variable"] == [
        "2m_temperature",
        "total_precipitation",
        "10m_u_component_of_wind",
        "10m_v_component_of_wind",
    ]


def test_history_uses_the_previous_month_before_the_common_release_day() -> None:
    assert (
        latest_available_initialization(datetime(2026, 8, 5, tzinfo=UTC)).strftime("%Y-%m")
        == "2026-07"
    )
    assert (
        latest_available_initialization(datetime(2026, 8, 10, tzinfo=UTC)).strftime("%Y-%m")
        == "2026-08"
    )


def test_archive_initialization_writes_zarr_manifest_and_complete_marker(tmp_path) -> None:
    initialization = initializations("2026-01", "2026-01")[0]
    run_dir = tmp_path / "raw" / DWD_SOURCE.id / "dwd-gcfs-system22-202601-system22"
    run_dir.mkdir(parents=True)
    (run_dir / "request.json").write_text(json.dumps(_request(DWD_SOURCE, initialization)) + "\n")
    xr.Dataset(
        {"t2m": (("latitude", "longitude"), [[1.0]])},
        coords={"latitude": [40], "longitude": [-100]},
    ).to_netcdf(run_dir / "monthly-members.nc")

    _, normalized = archive_initialization(tmp_path, DWD_SOURCE, initialization)

    assert (normalized / "zarr.json").exists()
    manifest = json.loads((run_dir / "manifest.json").read_text())
    assert manifest["initialization"] == "2026-01-01"
    assert load_archive_state(tmp_path, DWD_SOURCE.id).completed
