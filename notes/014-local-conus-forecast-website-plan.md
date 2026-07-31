# Local CONUS seasonal forecast website plan

## Goal

Build a localhost-only browser site for comparing the latest available CFSv2
and ECMWF SEAS5 forecasts over CONUS. The Forecasts tab will show every valid
calendar month supplied by the latest run of either source. Each source card
will contain non-interactive maps for 2 m temperature anomaly and precipitation
anomaly in mm/day. The Sources tab will explain provenance and processing.

The site will not be deployed, published, or fed by scheduled CI jobs in this
phase.

## User experience

### Forecasts tab

* The page header identifies the local refresh time and each source's run time.
* Month sections are chronological and are formed from the union of valid
  months across the latest successful source runs. There is no arbitrary
  horizon cutoff: all available months appear.
* Each month contains one card per available source. A card shows its source,
  model/system version, initialization, valid month, and two fixed map panels:
  temperature anomaly in °C and precipitation anomaly in mm/day.
* All maps crop to CONUS only. They have coastlines, state outlines, labelled
  colour bars, and fixed diverging colour scales shared across sources so that
  visual differences remain comparable.
* A source that does not cover a month is absent from that month, rather than
  displaying a misleading interpolated or extrapolated forecast.

### Sources tab

The tab is generated from the same metadata manifest used by the Forecasts
tab. For every source it presents the data URL/dataset, native model and
delivered-grid resolution, initialization cadence, available horizon, real-time
ensemble count, monthly and ensemble aggregation, anomaly climatology, units,
and the last local refresh.

Each source also has a concise product profile, following the useful structure
of the reference catalog's individual dataset pages: a plain-language summary
of the forecast system, what the displayed fields represent, how this project
constructed the monthly maps, and direct links to the provider documentation
and data endpoint. It is not only a technical table.

Initial source descriptions:

* **NOAA CFSv2 E3** — NOAA's coupled Climate Forecast System version 2 is a
  global seasonal prediction model. This site uses CPC's latest-window E3
  product: the published mean of the forty members initialized during the most
  recent ten days. The displayed fields are monthly 2 m temperature and
  precipitation-rate anomalies, not CPC's official probabilistic outlook.
* **ECMWF SEAS5** — ECMWF's coupled seasonal forecast system produces a global
  ensemble each month to describe broad climate conditions over coming months.
  This site calculates a monthly mean of its individual forecast-member
  anomalies against the matching SEAS5 seasonal model climate. It is a model
  signal, not a calibrated probability or impact forecast.

Initial entries:

| Source | Resolution / horizon | Ensemble and aggregation | Anomaly reference |
|---|---|---|---|
| NOAA CFSv2 E3 | Published monthly 0.9375° grid; roughly nine months | E3 is the latest 10-day, 40-member ensemble; CPC publishes the monthly ensemble-mean anomaly fields used by the site | CFSv2 1991–2020 hindcast climatology |
| ECMWF SEAS5 | 36 km native model; initially request a 1° regular CDS delivery grid; seven monthly leads, with the quarterly 13-month extension when available | 51 members through month 7; quarterly extension has 15 members. Store members, then calculate a monthly ensemble mean for the map | Matching SEAS5 seasonal model climate from the provider's reforecast/archive product |

The source metadata must be recorded per run rather than inferred only from
these defaults, so future model upgrades and unusual runs are visible.

## Storage and data model

Use a two-tier local store. `data/` remains Git-ignored.

```text
data/
  raw/
    cfsv2/<run-id>/              # exact published NetCDF downloads
    seas5/<run-id>/              # CDS request JSON and exact GRIB/NetCDF response
  normalized/
    cfsv2/<run-id>.zarr
    seas5/<run-id>.zarr
  rendered/
    catalog.json
    maps/<source>/<run-id>/<valid-month>-temperature.png
    maps/<source>/<run-id>/<valid-month>-precipitation.png
```

Raw files are immutable provenance records. The request URL or CDS request,
retrieval time, checksums, model/system version, run time, grid, units,
climatology identifier, and member count accompany each raw download.

Zarr is the canonical working format because xarray opens it lazily, fields can
be chunked by valid month and spatial tile, and derived mean/anomaly variables
can coexist with source coordinates and metadata. It is not a replacement for
the raw GRIB/NetCDF archive. Keep one Zarr dataset per source/run rather than
forcing differing native grids into a single cube.

`catalog.json` is a small generated manifest for the browser. It points to
pre-rendered images and contains no gridded data. This keeps the first site
simple and makes it fast to inspect locally without JavaScript map rendering.

## Processing rules

1. Refresh source data explicitly with a local command; do not download from
   the browser request path.
2. CFSv2 refreshes the published latest E3 monthly anomaly NetCDF fields and
   rebuilds the existing CONUS rendering on each refresh.
3. SEAS5 refreshes the newest available monthly initialization through CDS.
   It retrieves temperature, total precipitation, member identifiers, and the
   matching provider model-climate/reforecast fields needed to calculate
   provider-native anomalies. CDS credentials remain outside the repository.
4. Normalize variable names, longitude convention, valid-month coordinates,
   units, and metadata without regridding. Convert temperature differences to
   °C and precipitation anomaly to a monthly mean rate in mm/day.
5. For SEAS5, calculate each member's provider-native monthly anomaly first,
   then take the arithmetic mean across available members. Preserve member
   fields in the run Zarr for later probability/spread products.
6. For CFSv2, preserve the published E3 mean field and record that individual
   member fields are not present in this product; do not manufacture spread.
7. Crop only during rendering, preserving global source fields in normalized
   storage for future regional products.

## Local application shape

Add a small Python server that binds only to `127.0.0.1` and serves static HTML,
CSS, JavaScript, `catalog.json`, and rendered maps. The browser has two tabs;
no frontend build tool, JavaScript framework, map tiles, or external runtime
calls are needed. The application will expose two local commands:

```bash
uv run refresh-forecasts
uv run forecast-site
```

The first command updates local source data and render artifacts. The second
opens the local site at a documented localhost URL. Adding FastAPI for this
thin local server is appropriate when implementation begins.

## Implementation sequence

1. Define source-run, variable, climatology, grid, and rendered-artifact
   metadata models plus the JSON manifest contract.
2. Move the existing CFSv2 E3 download/render logic into a reproducible source
   adapter that writes raw, normalized Zarr, and rendered artifacts.
3. Add a CDS-backed SEAS5 adapter and provider-climate calculation, guarded by
   local CDS credentials and test fixtures rather than live CI downloads.
4. Implement common normalization, aggregation, and static CONUS map rendering.
5. Build the two-tab localhost site from `catalog.json`.
6. Add fixture-based tests for unit conversion, valid-month grouping, ensemble
   aggregation, manifest generation, and the two-tab page structure.

## Acceptance criteria

* A local refresh produces one manifest and map pairs for every available month
  from the latest CFSv2 E3 and SEAS5 runs.
* The site opens locally, has Forecasts and Sources tabs, and makes no remote
  request after its artifacts have been generated.
* Every displayed map identifies source run, month, units, and the provider
  climatology used for its anomaly.
* Sources metadata states CFSv2's published 40-member E3 mean and SEAS5's
  per-run ensemble aggregation rather than implying equal treatment.
* Every source has a human-readable product description, construction note,
  and links to its provider documentation and data endpoint.
* Raw downloads are reproducible and no source data, CDS credential, or
  generated map is committed or published.
