from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ForecastRun(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(min_length=1)
    model: str = Field(min_length=1)
    run_time: datetime
    cycle: str | None = None
