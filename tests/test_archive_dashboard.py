from datetime import datetime
from pathlib import Path

import numpy as np
import pytest
import xarray as xr

from climate_outlook.archive_dashboard import _forecast_values, _region
from climate_outlook.models import ForecastRegion, ForecastVariable


def test_archive_forecast_values_are_member_means_with_display_units() -> None:
    dataset = xr.Dataset(
        {
            "t2m": (
                ("number", "forecast_reference_time", "forecastMonth", "latitude", "longitude"),
                np.array([[[[[273.15]]]], [[[[275.15]]]]]),
            ),
            "tprate": (
                ("number", "forecast_reference_time", "forecastMonth", "latitude", "longitude"),
                np.array([[[[[1e-6]]]], [[[[3e-6]]]]]),
            ),
        },
        coords={
            "number": [0, 1],
            "forecast_reference_time": [datetime(2026, 1, 1)],
            "forecastMonth": [1],
            "latitude": [40],
            "longitude": [-100],
        },
        attrs={"initialization": "2026-01-01"},
    )

    temperature = _forecast_values(dataset, ForecastVariable.TEMPERATURE)
    precipitation = _forecast_values(dataset, ForecastVariable.PRECIPITATION)

    assert temperature.valid_month.dt.strftime("%Y-%m").item() == "2026-02"
    assert temperature.values.item() == 1.0
    assert temperature.attrs["units"] == "degC"
    assert precipitation.values.item() == pytest.approx(172.8)
    assert precipitation.attrs["units"] == "mm/day"


def test_archive_forecast_values_support_glosea_indexing_time() -> None:
    dataset = xr.Dataset(
        {
            "t2m": (
                ("number", "indexing_time", "forecastMonth", "latitude", "longitude"),
                np.array([[[[[273.15]]]], [[[[275.15]]]]]),
            ),
        },
        coords={
            "number": [0, 1],
            "indexing_time": [datetime(2026, 7, 1)],
            "forecastMonth": [1],
            "latitude": [40],
            "longitude": [-100],
        },
        attrs={"initialization": "2026-07-01"},
    )

    temperature = _forecast_values(dataset, ForecastVariable.TEMPERATURE)

    assert temperature.valid_month.dt.strftime("%Y-%m").item() == "2026-08"
    assert temperature.values.item() == 1.0


def test_archive_forecast_region_comes_from_the_retained_run_name() -> None:
    assert _region(Path("ecmwf-seas5-202608-system51.zarr")) is ForecastRegion.NORTH_AMERICA
    assert _region(Path("ecmwf-seas5-202608-system51-europe.zarr")) is ForecastRegion.EUROPE
