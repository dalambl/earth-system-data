# Historical anomaly archive

The raw monthly-member archive contains absolute forecast values only. It has
no matched model climate, so it cannot support anomaly, member-probability, or
agreement maps. `archive-seasonal-anomalies` adds the companion C3S
postprocessed monthly-member retrieval for each retained initialization.

It writes the provider anomaly members to the standard source raw and Zarr
paths, renders the existing anomaly, probability, agreement, and wind views,
and records a separate resumable archive-state chunk. The raw absolute-value
archive remains unchanged and powers the distinct mean-forecast dashboard
view.
