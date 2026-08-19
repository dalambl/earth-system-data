from __future__ import annotations

from climate_outlook.models import SourceProfile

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
    mean_anomaly=(
        "A CPC-published mean of the latest 10-day, 40-member E3 window; it is not "
        "recomputed by this application."
    ),
    probability=(
        "CPC's next-month below/near/above-normal product is provider-published. Colours "
        "identify the most likely category and its probability."
    ),
    agreement=(
        "Unavailable: the published E3 fields are means, not member-resolved inputs. The "
        "catalog will not infer agreement from them."
    ),
    wind="Unavailable: the configured CPC E3 inputs do not include member-resolved wind.",
    climatology="CFSv2 1991–2020 hindcast climatology",
    climatology_definition=(
        "The provider's CFSv2 hindcast reference, recorded from each downloaded product's "
        "metadata. It is model climate, not an observed weather normal."
    ),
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
    delivery_resolution="1° regular CDS grid over North America through 60°N",
    cadence="Monthly",
    horizon="Six monthly leads in the current CDS postprocessed product",
    ensemble="51 members through month 7; 15 members for quarterly extension",
    aggregation="Monthly member anomalies, then arithmetic ensemble mean",
    mean_anomaly=(
        "The arithmetic mean of retained monthly member anomalies supplied by CDS, in the "
        "provider's model-climate reference frame."
    ),
    probability=(
        "The fraction of members above or below the provider-native model climate. This is "
        "not a calibrated tercile probability."
    ),
    agreement=(
        "The uncalibrated signed difference between members above and below model climate. "
        "Positive values favour above-climate members; negative values favour below-climate."
    ),
    wind=(
        "A 10 m member-mean u/v anomaly overlay is available on SEAS5 anomaly maps. Arrows "
        "point toward the direction of flow and are not 850-hPa winds."
    ),
    climatology="Lead- and location-matched SEAS5 seasonal model climate",
    climatology_definition=(
        "CDS postprocessed anomalies use the matching SEAS5 model/reforecast climate for "
        "the initialization, lead, calendar month, location, variable, and system."
    ),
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

METEO_FRANCE_PROFILE = SourceProfile(
    id="meteo-france-system9",
    name="Météo-France System 9",
    provider="Météo-France / Copernicus Climate Data Store",
    description=(
        "Météo-France's System 9 is a global seasonal ensemble distributed through the C3S "
        "multi-system archive. This catalog uses its latest postprocessed monthly anomalies."
    ),
    source_url="https://cds.climate.copernicus.eu/datasets/seasonal-postprocessed-single-levels",
    documentation_url="https://cds.climate.copernicus.eu/datasets/seasonal-postprocessed-single-levels?tab=documentation",
    native_resolution="Provider-native global seasonal grid",
    delivery_resolution="CDS NetCDF delivery over North America through 60°N",
    cadence="Monthly",
    horizon="Six monthly leads in the current CDS postprocessed product",
    ensemble="Member count recorded from each CDS response",
    aggregation="Monthly member anomalies, then arithmetic ensemble mean",
    mean_anomaly=(
        "The arithmetic mean of the retained monthly member anomalies supplied by CDS, in "
        "Météo-France's model-climate reference frame."
    ),
    probability=(
        "The fraction of members above or below the provider-native model climate. This is "
        "not a calibrated tercile probability."
    ),
    agreement=(
        "The uncalibrated signed difference between members above and below model climate. "
        "Positive values favour above-climate members; negative values favour below-climate."
    ),
    wind="A 10 m member-mean u/v anomaly overlay is available on anomaly maps.",
    climatology="Lead- and location-matched Météo-France System 9 model climate",
    climatology_definition=(
        "CDS postprocessed anomalies use the matching Météo-France System 9 model/reforecast "
        "climate for the initialization, lead, calendar month, location, and system."
    ),
    available_variables=[
        "2 m temperature anomaly",
        "precipitation-rate anomaly",
        "member probability and agreement above versus below model climatology",
    ],
    status="Ready for local refresh with CDS API credentials",
    member_treatment=(
        "Maps retain the member anomalies supplied by CDS. Probability is the fraction above "
        "or below the provider-native model climate, not a calibrated tercile forecast."
    ),
)

DWD_PROFILE = SourceProfile(
    id="dwd-gcfs-system22",
    name="DWD GCFS System 22",
    provider="DWD / Copernicus Climate Data Store",
    description=(
        "DWD's System 22 is a global seasonal ensemble distributed through the C3S "
        "multi-system archive. This catalog uses its latest postprocessed monthly anomalies."
    ),
    source_url="https://cds.climate.copernicus.eu/datasets/seasonal-postprocessed-single-levels",
    documentation_url="https://cds.climate.copernicus.eu/datasets/seasonal-postprocessed-single-levels?tab=documentation",
    native_resolution="Provider-native global seasonal grid",
    delivery_resolution="CDS NetCDF delivery over North America through 60°N",
    cadence="Monthly",
    horizon="Six monthly leads in the current CDS postprocessed product",
    ensemble="Member count recorded from each CDS response",
    aggregation="Monthly member anomalies, then arithmetic ensemble mean",
    mean_anomaly=(
        "The arithmetic mean of the retained monthly member anomalies supplied by CDS, in "
        "DWD's model-climate reference frame."
    ),
    probability=(
        "The fraction of members above or below the provider-native model climate. This is "
        "not a calibrated tercile probability."
    ),
    agreement=(
        "The uncalibrated signed difference between members above and below model climate. "
        "Positive values favour above-climate members; negative values favour below-climate."
    ),
    wind="A 10 m member-mean u/v anomaly overlay is available on anomaly maps.",
    climatology="Lead- and location-matched DWD System 22 model climate",
    climatology_definition=(
        "CDS postprocessed anomalies use the matching DWD System 22 model/reforecast climate "
        "for the initialization, lead, calendar month, location, and system."
    ),
    available_variables=[
        "2 m temperature anomaly",
        "precipitation-rate anomaly",
        "member probability and agreement above versus below model climatology",
    ],
    status="Ready for local refresh with CDS API credentials",
    member_treatment=(
        "Maps retain the member anomalies supplied by CDS. Probability is the fraction above "
        "or below the provider-native model climate, not a calibrated tercile forecast."
    ),
)

GLOSEA6_PROFILE = SourceProfile(
    id="met-office-glosea6",
    name="Met Office GloSea6",
    provider="UK Met Office",
    description=(
        "GloSea6 is the Met Office's coupled global seasonal ensemble system, providing "
        "an independent six-month seasonal signal alongside CFSv2 and SEAS5."
    ),
    source_url="https://www.metoffice.gov.uk/research/climate/seasonal-to-decadal/gpc-outlooks/user-guide/global-seasonal-forecasting-system-glosea6",
    documentation_url="https://www.metoffice.gov.uk/research/climate/seasonal-to-decadal/operational-systems",
    native_resolution="0.8° latitude × 0.5° longitude atmosphere; 0.25° ocean",
    delivery_resolution="1° CDS NetCDF delivery over North America through 60°N",
    cadence="Weekly seasonal product from a three-week lagged-member window",
    horizon="Six months",
    ensemble=(
        "60 retained monthly members in the latest CDS archive; the Met Office operational "
        "weekly product is a 42-member lagged ensemble"
    ),
    aggregation="Arithmetic mean of the latest retained monthly members for absolute forecast maps",
    mean_anomaly=("Not installed: anomalies require the matched GloSea6 hindcast/model climate."),
    probability=(
        "Unavailable until the selected delivery path provides real-time members and matched "
        "hindcast thresholds."
    ),
    agreement=(
        "Unavailable until member-resolved values are retained. Any future agreement product "
        "will remain distinct from calibrated/provider probability."
    ),
    wind="Not installed: the retained archive has 10 m wind, while the planned product is 850 hPa.",
    climatology="Matching GloSea6 hindcast/model climate",
    climatology_definition=(
        "GloSea6 uses a forecast and hindcast ensemble for calibration and skill assessment. "
        "Record its model configuration, reference years, issue date, lead, and calendar month "
        "from the retained delivery metadata before deriving anomalies."
    ),
    available_variables=[
        "2 m temperature mean forecast",
        "precipitation-rate mean forecast",
        "retained 10 m u/v wind members (not rendered)",
    ],
    status="Latest retained July 2026 monthly forecast is available for North America",
    member_treatment=(
        "Forecast maps are arithmetic means of retained monthly members. Anomaly, probability, "
        "agreement, and wind products remain unavailable until matched hindcast data are used."
    ),
)

COMPOSITE_PROFILE = SourceProfile(
    id="multi-source-experimental",
    name="Experimental multi-source blend",
    provider="Climate Outlook",
    description=(
        "An experimental comparison product that combines only compatible locally retained "
        "inputs and publishes a receipt of the contributing source runs and weights."
    ),
    source_url="https://github.com/dalambl/climate-outlook",
    documentation_url="https://github.com/dalambl/climate-outlook/blob/main/notes/020-forecast-expansion-and-publication-plan.md",
    native_resolution="No native grid; rendered on the first eligible source grid",
    delivery_resolution="The grid and source list are recorded in each composite receipt",
    cadence="Only when at least two compatible source runs share an issue and valid month",
    horizon="Limited to compatible locally retained inputs",
    ensemble="No combined ensemble is assumed",
    aggregation="Experimental equal-weight mean of source-native anomalies",
    mean_anomaly=(
        "Available only when at least two eligible anomaly fields share an issue and valid "
        "month. Current equal weights are experimental, not skill-based."
    ),
    probability=(
        "Unavailable until compatible calibrated or member-derived tercile probabilities and "
        "verification-based weights are installed."
    ),
    agreement=(
        "Unavailable until multiple sources provide compatible member-resolved agreement inputs."
    ),
    wind="Unavailable: no multi-source wind blend is defined.",
    climatology="Retains each contributing source's native model climate",
    climatology_definition=(
        "This product does not claim a new common observed normal. Its receipt identifies the "
        "climatology used by every contributing source."
    ),
    available_variables=[
        "Experimental: 2 m temperature anomaly",
        "Experimental: precipitation anomaly",
    ],
    status="Experimental; no probability or member-agreement composite is installed",
    member_treatment=(
        "Inputs are source-level anomaly means. The product does not pool individual ensemble "
        "members or reinterpret member agreement as probability."
    ),
)


def source_profiles() -> list[SourceProfile]:
    return [
        CFSV2_PROFILE,
        SEAS5_PROFILE,
        METEO_FRANCE_PROFILE,
        DWD_PROFILE,
        GLOSEA6_PROFILE,
        COMPOSITE_PROFILE,
    ]
