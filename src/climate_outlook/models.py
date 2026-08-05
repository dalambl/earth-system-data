from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ForecastRun(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(min_length=1)
    model: str = Field(min_length=1)
    run_time: datetime
    cycle: str | None = None


class ForecastVariable(StrEnum):
    TEMPERATURE = "temperature"
    PRECIPITATION = "precipitation"


class ForecastView(StrEnum):
    FORECAST = "forecast"
    ANOMALY = "anomaly"
    PROBABILITY = "probability"
    AGREEMENT = "agreement"
    WIND = "wind"


class ForecastRegion(StrEnum):
    NORTH_AMERICA = "north-america"
    EUROPE = "europe"


class SourceProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    provider: str = Field(min_length=1)
    description: str = Field(min_length=1)
    source_url: str = Field(min_length=1)
    documentation_url: str = Field(min_length=1)
    native_resolution: str = Field(min_length=1)
    delivery_resolution: str = Field(min_length=1)
    cadence: str = Field(min_length=1)
    horizon: str = Field(min_length=1)
    ensemble: str = Field(min_length=1)
    aggregation: str = Field(min_length=1)
    mean_anomaly: str = Field(min_length=1)
    probability: str = Field(min_length=1)
    agreement: str = Field(min_length=1)
    wind: str = Field(min_length=1)
    climatology: str = Field(min_length=1)
    climatology_definition: str = Field(min_length=1)
    available_variables: list[str]
    status: str = Field(min_length=1)
    member_treatment: str = Field(min_length=1)


class MapArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(min_length=1)
    region: ForecastRegion = ForecastRegion.NORTH_AMERICA
    variable: ForecastVariable
    view: ForecastView
    issue_month: str = Field(pattern=r"^\d{4}-\d{2}$")
    valid_month: str = Field(pattern=r"^\d{4}-\d{2}$")
    path: str = Field(min_length=1)
    run_id: str = Field(min_length=1)
    initialization: str = Field(min_length=1)
    climatology: str = Field(min_length=1)
    member_treatment: str = Field(min_length=1)


class ForecastCatalog(BaseModel):
    model_config = ConfigDict(extra="forbid")

    generated_at: datetime
    sources: list[SourceProfile]
    artifacts: list[MapArtifact]
