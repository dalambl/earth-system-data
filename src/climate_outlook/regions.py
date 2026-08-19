from __future__ import annotations

from dataclasses import dataclass

from climate_outlook.models import ForecastRegion


@dataclass(frozen=True)
class Region:
    id: ForecastRegion
    name: str
    extent: tuple[float, float, float, float]
    central_longitude: float
    central_latitude: float

    @property
    def cds_area(self) -> list[float]:
        west, east, south, north = self.extent
        return [north, west, south, east]


NORTH_AMERICA = Region(
    id=ForecastRegion.NORTH_AMERICA,
    name="North America",
    extent=(-150, -45, 15, 60),
    central_longitude=-98,
    central_latitude=38,
)
EUROPE = Region(
    id=ForecastRegion.EUROPE,
    name="Europe",
    extent=(-30, 60, 30, 72),
    central_longitude=20,
    central_latitude=52,
)

REGIONS = {region.id: region for region in [NORTH_AMERICA, EUROPE]}


def region_for(region: ForecastRegion) -> Region:
    return REGIONS[region]
