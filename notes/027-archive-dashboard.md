# Archive dashboard

The dashboard now exposes a month selector backed by retained Zarr runs. The
`render-archive-forecasts` command reads every archived January 2026 onward
C3S run for ECMWF SEAS5, Météo-France System 9, and DWD GCFS System 22,
calculates the monthly member mean, and renders it as an absolute forecast
map. Temperature is shown in °C and precipitation in mm/day; these maps are
explicitly separate from model-climate-relative anomaly maps.

The regular forecast refresh runs the same archive renderer, while the catalog
preserves prior artifact paths so an incoming release does not remove previous
month selections. CFSv2 remains available only for its retained anomaly and
probability products because the configured CPC data do not provide matching
historical absolute-member fields.
