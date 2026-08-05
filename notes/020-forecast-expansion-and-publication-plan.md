# Forecast expansion and publication plan

## Status

Implementation is in progress. The checklist below is the source of truth: a
checked item is implemented and verified; an unchecked item remains planned or
requires source access, historical data, or deployment configuration.

## Implementation checklist

### Product foundation

- [x] Render North American maps through 60°N, including Canadian provinces.
- [x] Preserve forecast issue month in the catalog, map path, card, and URL;
  restrict valid-period choices to the selected issue.
- [x] Retain CFSv2 and SEAS5 raw responses, exact requests/URLs, checksums,
  metadata manifests, normalized Zarr stores, and rendered artifacts locally.
- [x] Refresh the current CFSv2 and 60°N SEAS5 products locally without
  committing data or credentials.
- [x] Explain mean anomaly, probability, member agreement, and climatology
  separately in the Sources tab.

### Viewer usability

- [x] Display one full-width source profile per row and use two large forecast
  map columns on wide screens, falling back to one column before the maps
  become hard to read.

### Source expansion and historical archive

- [x] Add transparent source profiles for ECMWF ENS extended range and Met
  Office GloSea6, including their access and climatology requirements.
- [x] Review official historical/reforecast availability and define the
  source-by-source archive and append approach below.
- [x] Implement durable archive cursors, download-size estimates, and atomic
  complete-run markers for current and future backfill chunks.
- [ ] Obtain and record the required access/terms for ECMWF extended range and
  the selected GloSea6 delivery route.
- [ ] Implement and test real-time plus historical adapters for both sources.
- [ ] Backfill the approved historical scope using resumable chunks and append
  each new source issue thereafter.
- [x] Add C3S postprocessed seasonal adapters for Météo-France System 9 and DWD
  GCFS System 22, retaining member-resolved current runs and rendering their
  provider-native anomaly views.
- [x] Archive January 2026 onward monthly member forecasts for the active C3S
  seasonal sources as resumable, source-specific Zarr runs.

### Derived products and publication

- [x] Render an explicitly experimental equal-weight mean-anomaly composite
  when CFSv2 and SEAS5 share an issue and valid month; write a source/weight
  receipt beside each map.
- [ ] Build verified, weighted anomaly composites from held-out hindcasts.
- [ ] Add compatible probability and member-agreement composites; do not
  substitute either for the other.
- [x] Implement and verify a SEAS5 10 m member-mean wind overlay; label its
  level and member treatment separately from the initially considered 850-hPa
  cross-source layer.
- [x] Prepare a deployable static site and add a manual Cloudflare Workers
  Static Assets
  publication workflow that consumes deployment secrets only at runtime; reject
  stale or non-catalogued files from the public bundle before deployment.
- [ ] Configure the Cloudflare project, protected secrets, preview/production
  environments, R2 policy if required by asset volume, domain, and monitoring.

## Objective

Evolve the local forecast viewer into a provenance-first North American and European forecast catalogue, retain the complete inputs needed to reproduce its maps, make each map type intelligible, add high-value forecast systems, and publish only generated public artefacts through Cloudflare.

## Product decisions

### Map domain

Make the rendering extent configurable rather than encoding CONUS. North America spans 15–60°N and 150–45°W, so southern and central Canada are visible; Europe spans 30–72°N and 15°W–60°E, covering western and eastern Europe. Keep full native/global grids in local normalized storage; crop only while rendering. Borders, coastlines, and the latitude/longitude extent must make the selected domain explicit.

### Forecast issue and valid-period selection

Make the forecast issue month/year the first selector. It defaults to the
newest locally available issue, but lets a visitor inspect previous forecast
runs rather than overwriting their context with the latest one. After selecting
an issue, the valid-period selector lists only the months (or extended-range
weeks) following that issue that exist for the selected source and variable.

The page title, map card, URL, and generated catalogue must carry both values:
for example, “issued July 2026; valid September 2026.” Do not silently compare
different issue times. A multi-source view may show a source as unavailable for
the chosen issue/valid period; it must identify the source's actual issue date
if an explicit latest-available comparison mode is later added.

### Local data archive

“All data locally” means all available variables, leads, ensemble members, and matching climatology/reforecast inputs for each selected real-time run. It does not mean backfilling every historical run or mirroring an entire provider archive. The refresh command must record the selected scope and report disk use before large downloads.

For every source/run, retain the immutable provider response, request or URL, checksums, provider metadata, and a normalized per-run Zarr store. The Zarr store retains native grid coordinates plus issue, lead, valid time, member, variable, units, processing, and climatology identifiers. Derived fields and rendered PNGs stay separate. `data/` remains ignored by Git and no credentials or downloaded forecasts are published.

### Historical archive and incremental append

Historical data is required for source-specific skill checks and eventually for
verified composite weights. Backfill only after the source-specific access and
volume probe succeeds; then append each new operational issue without changing
previous immutable runs. Store historical data under the same raw, normalized,
and manifest contract as real-time data, but add `kind: reforecast` and the
historical initialization date to each manifest.

| Source | Confirmed historical dataset | Backfill plan | Incremental append |
|---|---|---|---|
| NOAA CFSv2 | The CFSv2 reforecast configuration covers 1982–2010. | First identify and test the current NOAA/NCEI bulk endpoint and a one-issue slice. Backfill the selected temperature, precipitation, and wind variables by initialization date and lead; resume from a manifest-backed `(issue, member, variable)` cursor. | Archive each new operational CFSv2 issue after its source files stabilize; keep it separate from the fixed reforecast archive. |
| ECMWF SEAS5 / C3S seasonal | C3S documents common reforecasts for at least 1993–2016. The postprocessed anomaly product is real-time only. | Retrieve original or monthly-statistics reforecast fields plus matching model climate, then calculate anomalies and tercile thresholds locally. Process one initialization month at a time and validate member/lead coverage before advancing. | Retrieve the monthly real-time run and its matching reforecast context when the provider publishes it; preserve CDS request JSON and dataset metadata. |
| ECMWF ENS extended range | ECMWF runs an approximately 20-year, 11-member reforecast context for extended-range calibration; access requires the appropriate service agreement. | After access is granted, request weekly 2 m temperature, precipitation, and optional 850-hPa wind in a small North American test window. Backfill by Monday/Thursday reference date in bounded batches, recording model cycle and reference-date window. | On each enabled forecast/reforecast cycle, append the new weekly run and the matching rolling reforecast window; never overwrite a prior model cycle. |
| Met Office GloSea6 | GloSea6 documents 1993–2016 hindcasts; its documented setup has four monthly start dates, 24 years, and seven members per year/start date. | Confirm whether C3S S2S or the Met Office delivery is the authorized route, then backfill one start-date/month combination at a time with raw members and matching hindcasts. Keep model-version boundaries separate. | Append the provider's weekly lagged-ensemble product and any newly released hindcast/model-version material after validating terms, issue time, members, and variables. |

For every backfill, the refresh command must first estimate file count and disk
use, write a durable cursor before downloading, verify checksums and expected
coordinates after normalization, and atomically mark a chunk complete only when
its raw files, Zarr store, and manifest all exist. Failed or partial chunks must
remain distinguishable from complete runs and be safe to resume.

### Map vocabulary and source explanations

Every map and Sources profile must define these terms in plain language before showing a value:

| View | Definition | Required label |
|---|---|---|
| Mean anomaly | The arithmetic mean of member anomalies, or a provider-published ensemble-mean anomaly. | State whether it is provider-published or member-derived, the units, and the anomaly reference. |
| Probability | The fraction of members in a named category against location-, calendar-, and lead-matched thresholds, or a provider-published calibrated category probability. | Name the categories/thresholds and say whether the value is calibrated/provider-published or member-derived. |
| Member agreement | A descriptive, uncalibrated concentration signal, normally `(members above climatology − members below climatology) / member count`. | Never call it probability; state member count and the zero/climatology threshold. |

The profile for each source must also explain the precise climatology in use: provider, model version, reference/hindcast years, initialization and lead matching, calendar-month matching, variables/units, and whether it is a model climate or observed normal. Read these details from retained provider metadata where possible; otherwise cite the provider documentation and mark the value as configured. Do not present anomalies from different model climatologies as identical observed-normal departures.

Initial source-specific treatment:

| Source | Mean anomaly | Probability / agreement | Climatology requirement |
|---|---|---|---|
| NOAA CFSv2 E3 | Provider-published latest-window, 40-member monthly mean anomaly. | CPC next-month categories are provider-published probabilities; other leads require raw members before any derived category or agreement view. | Preserve the CFSv2 hindcast climatology identifier and period supplied by the product; verify the currently configured 1991–2020 reference in source metadata. |
| ECMWF SEAS5 | Arithmetic mean of retained 51 member anomalies. | Show member fractions only against retained matched tercile thresholds; otherwise show signed member agreement. | Retain matching SEAS5 model/reforecast climate by initialization, lead, calendar month, variable, and model version. |

## Additional sources

Add these in this provisional priority order. This is a product-quality and coverage ranking, not a claim of universal skill: confirm it with common-hindcast verification over the project domain before displaying a ranking.

1. **ECMWF ENS extended range** — first priority for the high-skill subseasonal bridge between short-range guidance and seasonal products; target weekly products through day 46. Confirm automated-access terms, real-time and reforecast availability, variables, members, and model-climate definitions before building the adapter.
2. **Met Office GloSea6** — second priority as an independent, highly regarded coupled seasonal system. Use the Copernicus C3S multi-system distribution if it provides required real-time members and matched hindcasts; do not duplicate SEAS5 fields simply because the delivery path is shared.

For each adapter, complete a source-intake record before implementation: access and licence, update cadence, native grid, horizon, variables, member count, hindcast years, calibration status, climatology/tercile construction, data volume, and whether North American coverage is usable. Add it only after its data can support the three map definitions without misleading labels.

## Wind overlay

SEAS5 now renders an optional 10 m member-mean wind overlay alongside its
anomaly maps. It averages the zonal and meridional anomaly components across
the retained members and draws a thinned arrow field. An arrow points toward
the direction the air is moving. The map caption states the 10 m level, valid
period, member treatment, and direction convention.

An 850-hPa cross-source layer remains a separate research decision. Add it only
if every participating source provides a compatible level, initialization and
valid-time treatment, and member coverage. Omit wind for sources or leads that
cannot meet that contract rather than inferring it.

## Multi-source maps

Do not average raw source anomalies. First create a source-eligibility manifest for every variable, month, and view. It records source run, processing, climatology, grid, members, and reason for any exclusion. Regrid eligible products to one documented display grid only after calculating each source-native anomaly/probability.

Create three separate composite products:

1. **Mean anomaly:** a skill-weighted blend of compatible, standardized source-native anomalies, transformed into a clearly named common anomaly reference for display.
2. **Probability:** a weighted blend of calibrated/provider probabilities or member-derived tercile probabilities that use compatible, matched thresholds. Renormalize category probabilities and report contributing sources.
3. **Member agreement:** a weighted descriptive agreement index, never a probability. Do not mix it with probability inputs.

Derive weights from held-out, region-, variable-, calendar-month-, and lead-dependent hindcast verification. Until enough common history exists, use equal weights only as an explicitly experimental comparison view. Each composite map must list sources actually used, their weights, valid-time coverage, and exclusions in both map caption and catalogue manifest.

In practical terms, this research asks: when CFSv2, SEAS5, and later sources
disagree, which has historically been more accurate for this location, variable,
calendar month, and lead time? Build a table of past forecasts and matching
observations, reserve some dates solely for evaluation (“held out”), and use
those results to calculate transparent source weights. The eligibility manifest
is the map's receipt: it says which forecasts were eligible, which were used,
and why any source was excluded. No combined operational forecast is published
until this evaluation exists; beforehand, an equal-weight composite can only be
shown as an explicitly experimental comparison.

## Cloudflare publication plan

Keep forecast acquisition and processing outside the Cloudflare Worker. Workers
Static Assets is for the static browser application; it must never fetch CDS data or hold
provider credentials. A scheduled, credentialed refresh worker (initially a
CI/container job) validates a completed run, uploads only public generated
artefacts to Cloudflare R2, and then deploys the Static Assets Worker.

```text
Provider APIs → scheduled refresh/validation → private local or worker archive
                                         └→ public catalog + PNG/WebP → R2
GitHub Actions → Cloudflare Static Assets Worker → static application → Worker/R2 assets
```

The deployment design needs these stages:

1. Inventory public assets, expected sizes, retention, cache headers, and
   whether the Worker bundle alone remains practical.
2. Create separate production and preview R2 buckets/prefixes for rendered maps
   and `catalog.json`; raw provider downloads and Zarr inputs remain private and
   outside the public bucket.
3. Use least-privilege, environment-scoped secrets for CDS/API access and R2
   upload. Never store them in Git, browser-exposed Cloudflare variables, or
   generated metadata.
4. Make publication atomic: validate catalog schema, map availability,
   provenance fields, and checksums; the local publication builder already
   validates that its bundle contains exactly catalogued public files. Upload a
   versioned run prefix, then update a small current-manifest pointer and
   deploy the Worker.
5. Configure Worker previews for pull requests and production for `main`; bind a
   custom domain only after cache, rollback, availability, attribution/licensing,
   and monitoring checks pass.
6. Add a public data/provenance page and freshness status. A failed refresh
   keeps the previous validated forecast visible and displays its timestamp
   rather than serving partial data.

## Delivery sequence and acceptance criteria

1. **Domain and archive foundation:** configurable 60°N map domain; full selected-run archive with disk estimates, manifests, checksums, fixtures, and no tracked data.
2. **Interpretation contract:** structured source-profile schema plus on-map labels and Sources prose for all three views and climatologies; test that unavailable products cannot be labelled as probabilities.
3. **Source expansion:** intake research, adapter, archive, and profile for ECMWF extended range, then GloSea6; add common-hindcast verification before publishing their provisional rank.
4. **Wind expansion:** retain the verified SEAS5 10 m overlay; prototype and
   visually review a separate 850-hPa layer only if the intended source set
   supports a comparable product.
5. **Composite research:** compare past forecasts against observations, derive
   transparent source weights from periods held back for evaluation, and publish
   the three experimental composite maps with a receipt of sources, weights,
   and exclusions.
6. **Cloudflare release:** publish validated static artifacts through R2 and
   Workers Static Assets with preview, production, rollback, cache, and failure-status tests.

Completion means a visitor can identify geographic extent, forecast issue and
valid period, source run, climatology, member treatment, contributing sources,
and data freshness for every displayed map. Raw data and credentials remain
private, and each public artifact is reproducible from retained provenance.

## Todo

Tick each item as the work lands. Completed evidence is recorded in this
[implementation checklist](#implementation-checklist) and the corresponding
sections of this note.

### 1. Domain and archive foundation

- [x] Configurable regional rendering extents for North America and Europe
- [x] State, province, coastline, and explicit lat/lon extent on every map
- [x] Issue month/year selector, defaulting to the newest local issue
- [x] Valid-period selector limited to periods present for the source/variable
- [x] Issue and valid period carried in page title, map card, URL, and catalogue
- [ ] Full selected-run archive: all variables, leads, members, and climatology inputs
- [x] Retained provider response, request/URL, checksums, and provider metadata per run
- [ ] Refresh command reports selected scope and disk use before large downloads
- [ ] Test fixtures for the archive layout, with no forecast data tracked in Git

### 2. Interpretation contract

- [x] Structured source-profile schema covering climatology provenance
- [x] Mean anomaly labels state provider-published vs member-derived, units, reference
- [x] Probability labels state categories, thresholds, and calibration status
- [x] Member agreement labelled descriptively, with member count and threshold
- [ ] Test that a source without calibrated probabilities cannot be labelled as one

### 3. Source expansion

- [x] ECMWF ENS extended range: source-intake record
- [ ] ECMWF ENS extended range: adapter, archive, and profile
- [x] Met Office GloSea6: source-intake record
- [ ] Met Office GloSea6: adapter, archive, and profile
- [ ] Common-hindcast verification over the domain before showing any source ranking

### 4. Optional wind overlay

- [ ] Confirm 850-hPa vector wind availability across the intended source set
- [x] Prototype a thinned SEAS5 10 m member-mean arrow field with a flow-toward legend
- [x] Ship the SEAS5 10 m layer after visual review; retain the 850-hPa decision separately

### 5. Composite research

- [ ] Source-eligibility manifest per variable, month, and view
- [ ] Documented common display grid and regridding step
- [ ] Held-out hindcast verification table of past forecasts vs observations
- [ ] Region/variable/month/lead-dependent source weights
- [ ] Three composite products published with sources, weights, and exclusions
- [x] Equal-weight composite shown only as an explicitly experimental view

### 6. Cloudflare release

- [ ] Public asset inventory with sizes, retention, and cache headers
- [ ] Production and preview R2 buckets/prefixes, raw inputs excluded
- [ ] Least-privilege, environment-scoped CDS and R2 secrets
- [ ] Atomic publication: validate, upload versioned prefix, flip current manifest
- [ ] Worker previews for pull requests, production for `main`
- [ ] Public data/provenance page and freshness status
- [ ] Failed refresh keeps the previous validated forecast visible
- [ ] Custom domain bound only after cache, rollback, and monitoring checks pass
