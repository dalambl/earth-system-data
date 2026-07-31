# Local CONUS seasonal forecast website plan

## Goal

Build a localhost-only browser site for comparing the latest available CFSv2
and ECMWF SEAS5 forecasts over CONUS. These are the first two source adapters,
not a fixed source list: the data model, routes, and layout must accommodate
additional providers without redesign. Forecasts are organized into separate
temperature and precipitation pages, one page for each valid calendar month.
Each page shows the same variable from every available source. Temperature is
shown as an anomaly in °C and precipitation as an anomaly in mm/day.

The Sources tab uses the detailed, plain-language product-profile approach of
the [Dynamical catalog](https://dynamical.org/catalog/noaa-gfs-analysis/), with
additional explanation of how ensemble members are turned into each map.

The site will not be deployed, published, or fed by scheduled CI jobs in this
phase.

## User experience

### Forecasts tab

* The Forecasts tab has Temperature and Precipitation navigation, then a
  chronological list of valid-month links formed from the union across source
  runs. There is no arbitrary horizon cutoff: all available months appear.
* A route such as `/forecasts/temperature/2026-08` or
  `/forecasts/precipitation/2026-08` is one month page. It has a grid with one
  static map per available source, so like-for-like source comparison happens
  on one page. Each map identifies source, model/system version,
  initialization, valid month, and refresh time.
* A page-level view switch selects either **mean anomaly** or
  **probability/member agreement**. It applies to every source map in the grid,
  preventing a comparison of unlike visual products.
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
and data endpoint. It is not only a technical table. Each profile also names
the source's available variables and dimensions, then explains the map's
**member treatment**: whether the provider supplied a mean or probability
field, whether this project computed a mean across members, and whether the
colours are a calibrated probability, a derived tercile probability, or an
uncalibrated member-agreement signal.

Initial source descriptions:

* **NOAA CFSv2 E3** — NOAA's coupled Climate Forecast System version 2 is a
  global seasonal prediction model. This site uses CPC's latest-window E3
  product: the published mean of the forty members initialized during the most
  recent ten days. The displayed fields are monthly 2 m temperature and
  precipitation-rate anomalies, not CPC's official probabilistic outlook. For
  current-month products where CPC provides native probability fields, label
  and show those as provider-published probabilities. For other leads, derive
  a member-based product only when the raw member data is available; never
  mislabel the E3 mean as a probability.
* **ECMWF SEAS5** — ECMWF's coupled seasonal forecast system produces a global
  ensemble each month to describe broad climate conditions over coming months.
  This site calculates a monthly mean of its individual forecast-member
  anomalies against the matching SEAS5 seasonal model climate. It is a model
  signal, not a calibrated probability or impact forecast. SEAS5 members and
  its reforecast climate make probability-style maps possible: calculate
  below/near/above-normal member fractions against lead- and location-matched
  model-climate terciles when those thresholds are retrieved. If that complete
  reference distribution is unavailable for a field, show the signed fraction
  of members above minus below the provider climatology instead. Label this
  fallback **member agreement**, not probability.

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
    cfsv2/<run-id>/              # exact provider files and member inputs
    seas5/<run-id>/              # CDS request JSON and exact GRIB/NetCDF response
  normalized/
    cfsv2/<run-id>.zarr
    seas5/<run-id>.zarr
  rendered/
    catalog.json
    maps/<variable>/<view>/<valid-month>/<source>.png
```

Raw files are immutable provenance records. Store every variable offered by the
selected source dataset, rather than retaining only temperature and
precipitation. Preserve issue time, lead time, valid time, member identifier,
variable, grid, units, model/system version, request URL or CDS request,
retrieval time, checksums, climatology identifier, and member count with each
run. The first website renders only temperature and precipitation; the full
archive makes later variables and products possible without changing the
provenance design.

Zarr is the canonical working format because xarray opens it lazily, fields can
be chunked by issue, lead, member, and spatial tile, and every source variable
can coexist with derived mean, anomaly, tercile-probability, and
member-agreement variables. It is not a replacement for the raw GRIB/NetCDF
archive. Keep one Zarr dataset per source/run rather than forcing differing
native grids into a single cube.

`catalog.json` is a small generated manifest for the browser. It points to
pre-rendered images and contains no gridded data. This keeps the first site
simple and makes it fast to inspect locally without JavaScript map rendering.

## Processing rules

1. Refresh source data explicitly with a local command; do not download from
   the browser request path.
2. Every source adapter discovers and records its available variables, issue
   times, lead times, grids, and ensemble members. It retrieves all available
   source variables into the raw and normalized stores, while only temperature
   and precipitation are rendered in this phase.
3. CFSv2 refreshes the published latest E3 monthly anomaly NetCDF fields and,
   where available, CPC's native probability fields. It also records the raw
   member inputs needed for multi-lead derived products; the published E3 mean
   alone is insufficient for probability or agreement maps.
4. SEAS5 refreshes the newest available monthly initialization through CDS. It
   retrieves all available variables and member identifiers, plus the matching
   provider model-climate/reforecast fields needed to calculate provider-native
   anomalies and tercile thresholds. CDS credentials remain outside the
   repository.
5. Normalize variable names, longitude convention, issue/lead/valid-month
   coordinates, units, and metadata without regridding. Convert temperature
   differences to °C and precipitation anomaly to a monthly mean rate in
   mm/day.
6. For member-resolved inputs, calculate each member's provider-native monthly
   anomaly before calculating the arithmetic mean. Derive below/near/above
   tercile fractions when provider-climate thresholds are available. Otherwise
   calculate signed member agreement as `(members above climatology − members
   below climatology) / member count` and label it as uncalibrated.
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

1. Define extensible source-run, variable, issue, lead, member, climatology,
   grid, aggregation, and rendered-artifact metadata models plus the JSON
   manifest contract.
2. Move the existing CFSv2 E3 download/render logic into a reproducible source
   adapter that writes raw, normalized Zarr, and rendered artifacts.
3. Add a CDS-backed SEAS5 adapter and provider-climate calculation, guarded by
   local CDS credentials and test fixtures rather than live CI downloads.
4. Implement common normalization, aggregation, probability/agreement, and
   static CONUS map rendering.
5. Build the two-tab localhost site from `catalog.json`, with variable/month
   routes and all-source map grids.
6. Add fixture-based tests for unit conversion, valid-month grouping, ensemble
   aggregation, manifest generation, and the two-tab page structure.

## Acceptance criteria

* A local refresh records all available variables, issue times, lead times, and
  members for the latest CFSv2 and SEAS5 runs, then produces temperature and
  precipitation maps for every available month.
* The site opens locally, has Forecasts and Sources tabs, and makes no remote
  request after its artifacts have been generated.
* Each month/variable page displays every available source in one grid, with a
  clearly selected anomaly or probability/agreement view.
* Every displayed map identifies source run, month, units, the provider
  climatology used for its anomaly, and the member-treatment method.
* Sources metadata states CFSv2's published 40-member E3 mean and SEAS5's
  per-run ensemble aggregation rather than implying equal treatment.
* Every source has a human-readable product description, construction and
  member-treatment note, available-variable catalogue, and links to provider
  documentation and data endpoints.
* Raw downloads are reproducible and no source data, CDS credential, or
  generated map is committed or published.
