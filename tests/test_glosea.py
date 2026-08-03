from datetime import UTC, datetime

import pandas as pd

from climate_outlook.glosea import (
    _chunk,
    initializations,
    latest_available_initialization,
    system_for,
)


def test_glosea_systems_follow_the_documented_history() -> None:
    assert system_for(pd.Timestamp("2020-01-01")) == "14"
    assert system_for(pd.Timestamp("2020-05-01")) == "15"
    assert system_for(pd.Timestamp("2021-03-01")) == "600"
    assert system_for(pd.Timestamp("2026-03-01")) == "605"
    assert system_for(pd.Timestamp("2026-04-01")) == "610"


def test_glosea_history_respects_the_monthly_release_day() -> None:
    before_release = datetime(2026, 8, 2, tzinfo=UTC)
    after_release = datetime(2026, 8, 10, tzinfo=UTC)

    assert latest_available_initialization(before_release) == pd.Timestamp("2026-07-01")
    assert latest_available_initialization(after_release) == pd.Timestamp("2026-08-01")
    assert initializations("2020-01", "2020-03") == [
        pd.Timestamp("2020-01-01"),
        pd.Timestamp("2020-02-01"),
        pd.Timestamp("2020-03-01"),
    ]
    assert (
        _chunk(pd.Timestamp("2020-01-01")).key == "realtime:2020-01-01:monthly-members:all-members"
    )
