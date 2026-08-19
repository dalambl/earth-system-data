# GloSea6 forecast dashboard

## Result

The forecast dashboard now renders the latest retained UK Met Office GloSea6
monthly forecast for North America. The current retained run is initialized in
July 2026 (system 610) and contains 60 members for six monthly leads. Its 2 m
temperature and precipitation member means are rendered as absolute forecast
maps alongside the other sources' mean-forecast view.

## Boundaries

The retained GloSea6 archive contains source-native absolute fields. It does
not yet include the matched hindcast/model climate needed to derive anomaly,
probability, or agreement maps, so those views remain unavailable. The
available 10 m wind fields are retained but not rendered because the planned
wind product is 850 hPa.

## Dashboard registration

The archived-forecast renderer now accepts both the C3S
`forecast_reference_time` coordinate and GloSea6's `indexing_time` coordinate.
It includes only the latest GloSea6 Zarr store, avoiding an unnecessary render
of the full historical archive whenever the local site refreshes.
