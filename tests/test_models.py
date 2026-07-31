from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from earth_system_data.models import ForecastRun


def test_forecast_run_accepts_model_metadata() -> None:
    run = ForecastRun(
        source="NOAA",
        model="GFS",
        run_time=datetime(2026, 7, 31, 12, tzinfo=UTC),
        cycle="12Z",
    )

    assert run.model == "GFS"
    assert run.run_time.tzinfo is UTC


def test_forecast_run_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        ForecastRun(
            source="NOAA",
            model="GFS",
            run_time=datetime(2026, 7, 31, 12, tzinfo=UTC),
            unexpected="value",
        )
