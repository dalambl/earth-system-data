# CFSv2 August refresh

## Result

The missing CFSv2 August mean-anomaly maps were a refresh gap, not an upstream
availability problem. On 20 August, CPC published the E3 monthly anomaly
NetCDFs initialized 10–19 August for September 2026 through February 2027.
The CFSv2-only refresh renders all 24 August anomaly maps across North America
and Europe, plus the four next-month probability maps.

The public deployment workflow now restores the retained catalogue, refreshes
CFSv2, saves the changed raw, normalized, rendered, and catalogue artifacts to
the private archive, then builds and deploys the public bundle. This prevents a
fresh CPC issue from being hidden until a full local C3S refresh occurs.

## Mean forecast

CPC's configured E3 NetCDF products are anomalies, not absolute mean forecast
fields. The dashboard therefore omits CFSv2 from the Mean forecast grid rather
than rendering an unavailable placeholder card.

All views now apply that same rule: a source card is rendered only when the
selected region, issue, variable, valid month, and view have a map artifact.
