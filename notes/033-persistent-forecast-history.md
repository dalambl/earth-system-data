# Persistent forecast history

## Result

The publication workflow now restores and saves the forecast data cache between
runs. It archives January 2026 onward C3S absolute-member and postprocessed
anomaly-member Zarrs before rendering and publishing, so each completed issue
remains selectable in the dashboard rather than being replaced by the latest
workflow run.

The monthly-member archive now covers North America and Europe independently.
Its region-scoped Zarrs render Mean forecast maps for ECMWF SEAS5,
Météo-France System 9, and DWD GCFS System 22. July and August 2026 were
verified locally for both regions; the catalog contains both issue months and
all three providers' mean forecasts.

## CFSv2

CFSv2 now retains the latest published rolling E3 and next-month probability
products, instead of dropping them whenever their initialization is between
the historical month-boundary retention points. This keeps its current maps in
each fresh publication run.
