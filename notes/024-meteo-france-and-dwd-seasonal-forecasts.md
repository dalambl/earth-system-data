# Météo-France and DWD seasonal forecasts

## Result

The local forecast catalog now supports the C3S postprocessed monthly-anomaly
products for Météo-France System 9 and DWD GCFS System 22. Both use the same
member-resolved seasonal processing as ECMWF SEAS5 while retaining source-specific
raw files, request manifests, normalized Zarr stores, model-climate labels, and
map artifact identifiers.

The current July 2026 runs were retrieved from CDS for 15–60°N and 150–45°W.
Each source supplied six monthly leads of 2 m temperature, precipitation-rate,
and 10 m wind anomalies. The retrievals produced 48 artifacts per source:
temperature and precipitation mean-anomaly, member-probability,
member-agreement, and mean-anomaly-with-wind maps across six leads.

## Delivery configuration

The CDS catalogue constraints published on 2026-08-05 identify
`meteo_france` / system `9` and `dwd` / system `22` as the current systems for
the selected variables through July 2026. The adapter records the actual member
count from every response rather than hard-coding one; probability and agreement
remain member-derived signals relative to each provider's native model climate,
not calibrated tercile forecasts.

The C3S postprocessed seasonal-anomaly data are real-time products. Historical
or calibrated product work still requires retaining and matching the relevant
reforecast context before publishing a source ranking or calibrated probabilities.
