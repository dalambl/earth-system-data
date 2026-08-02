from __future__ import annotations

from earth_system_data.models import SourceProfile

CFSV2_PROFILE = SourceProfile(
    id="cfsv2-e3",
    name="NOAA CFSv2 E3",
    provider="NOAA Climate Prediction Center",
    description=(
        "CFSv2 is NOAA's coupled global seasonal prediction model. This local catalog "
        "uses CPC's E3 product, the latest 10-day ensemble window, for monthly anomaly maps."
    ),
    source_url="https://www.cpc.ncep.noaa.gov/products/CFSv2/CFSv2_body.html",
    documentation_url="https://www.ncei.noaa.gov/products/weather-climate-models/climate-forecast-system",
    native_resolution="0.9375° published monthly grid",
    delivery_resolution="0.9375°",
    cadence="Daily source update; E3 is the latest 10-day window",
    horizon="Approximately nine months",
    ensemble="40 members in E3",
    aggregation="CPC-published monthly E3 ensemble mean",
    climatology="CFSv2 1991–2020 hindcast climatology",
    available_variables=[
        "2 m temperature anomaly",
        "precipitation-rate anomaly",
        "below/near/above-normal probability for the next calendar month",
    ],
    status="Ready for local refresh",
    member_treatment=(
        "E3 fields are provider-published ensemble means. CPC also publishes below/near/above "
        "probability fields for the next calendar month. Agreement maps require member-resolved "
        "input and are otherwise unavailable."
    ),
)

SEAS5_PROFILE = SourceProfile(
    id="ecmwf-seas5",
    name="ECMWF SEAS5",
    provider="ECMWF / Copernicus Climate Data Store",
    description=(
        "SEAS5 is ECMWF's coupled global seasonal ensemble system. This catalog uses "
        "the latest CDS monthly initialization and its postprocessed, model-climate-relative "
        "anomalies."
    ),
    source_url="https://cds.climate.copernicus.eu/datasets/seasonal-postprocessed-single-levels",
    documentation_url="https://confluence.ecmwf.int/display/FUG/Section%2B8.3%2BSeasonal%2BOutput",
    native_resolution="Approximately 36 km",
    delivery_resolution="1° regular CDS grid for the initial local product",
    cadence="Monthly",
    horizon="Six monthly leads in the current CDS postprocessed product",
    ensemble="51 members through month 7; 15 members for quarterly extension",
    aggregation="Monthly member anomalies, then arithmetic ensemble mean",
    climatology="Lead- and location-matched SEAS5 seasonal model climate",
    available_variables=[
        "2 m temperature anomaly",
        "precipitation-rate anomaly",
        "member probability and agreement above versus below model climatology",
    ],
    status="Ready for local refresh with CDS API credentials",
    member_treatment=(
        "Maps use the 51 member monthly anomalies supplied by CDS. Probability is the fraction "
        "of members above or below the provider-native model climate, not a calibrated tercile "
        "forecast. Agreement is the signed difference between those fractions."
    ),
)


def source_profiles() -> list[SourceProfile]:
    return [CFSV2_PROFILE, SEAS5_PROFILE]
