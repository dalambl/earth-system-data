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
fields. The dashboard therefore continues not to render a CFSv2 Mean forecast;
its unavailable card now gives that precise reason instead of implying that a
map was accidentally omitted.
