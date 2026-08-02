# Local ECMWF SEAS5 maps

## What changed

The local forecast refresh now uses CDS's `seasonal-postprocessed-single-levels`
product for the latest available ECMWF SEAS5 initialization. It requests the
CONUS subset at the CDS 1° grid for all six monthly leads, both 2 m temperature
and precipitation-rate anomalies, and every available real-time member.

The downloaded NetCDF is retained under `data/raw/ecmwf-seas5/`. The normalized
Zarr store preserves the member dimension and converts precipitation anomaly
rates from m/s to mm/day. The site renders three views for each variable and
lead: the 51-member arithmetic-mean anomaly, the fraction of members above or
below the provider-native model climate, and the signed difference between those
fractions. The latter two maps are explicitly labelled as member probability and
agreement, rather than calibrated tercile probabilities.

## Verification

CDS credentials and licences were verified with a live request. The July 2026
SEAS5 run downloaded successfully, producing August 2026 through January 2027
CONUS maps: 36 ECMWF artifacts across two variables, six leads, and three
views. A visual inspection confirmed a correctly projected August temperature
anomaly map. Ruff, ty, and eight pytest tests pass.
