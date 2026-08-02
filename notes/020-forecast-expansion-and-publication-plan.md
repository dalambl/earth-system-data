# Forecast expansion and publication plan

## Status

Plan only. No data retrieval, map changes, new source adapter, or deployment is part of this note.

## Objective

Evolve the local CONUS forecast viewer into a provenance-first North American forecast catalogue, retain the complete inputs needed to reproduce its maps, make each map type intelligible, add two high-value forecast systems, and publish only generated public artefacts through Cloudflare.

## Product decisions

### Map domain

Make the rendering extent configurable rather than encoding CONUS. The first expanded domain is North America from 15°N to 60°N and approximately 150°W to 45°W, so southern and central Canada are visible. Keep full native/global grids in local normalized storage; crop only while rendering. State and province boundaries, coastlines, and the latitude/longitude extent must make the selected domain explicit.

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

## Optional wind overlay

Treat wind as a separately approved enhancement after the source archive and map semantics are reliable. Prototype 850-hPa vector wind, subject to actual availability in every selected source. Average zonal and meridional components across members, then draw a thinned arrow field; an arrow points toward the direction the air is moving. The legend must state level, valid period, member treatment, and that arrows show flow *toward*, not the meteorological direction *from*. Omit the layer for sources or leads without compatible wind data rather than inferring it.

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

Keep forecast acquisition and processing outside Cloudflare Pages. Pages is for
the static browser application; its build must never fetch CDS data or hold
provider credentials. A scheduled, credentialed refresh worker (initially a
CI/container job) validates a completed run, uploads only public generated
artefacts to Cloudflare R2, and then triggers a Pages deployment.

```text
Provider APIs → scheduled refresh/validation → private local or worker archive
                                         └→ public catalog + PNG/WebP → R2
GitHub source → Cloudflare Pages build → static application → Pages/R2 assets
```

The deployment design needs these stages:

1. Inventory public assets, expected sizes, retention, cache headers, and
   whether Pages' bundle alone remains practical.
2. Create separate production and preview R2 buckets/prefixes for rendered maps
   and `catalog.json`; raw provider downloads and Zarr inputs remain private and
   outside the public bucket.
3. Use least-privilege, environment-scoped secrets for CDS/API access and R2
   upload. Never store them in Git, browser-exposed Pages variables, or
   generated metadata.
4. Make publication atomic: validate catalog schema, map availability,
   provenance fields, and checksums; upload a versioned run prefix; then update
   a small current-manifest pointer and trigger Pages.
5. Configure Pages previews for pull requests and production for `main`; bind a
   custom domain only after cache, rollback, availability, attribution/licensing,
   and monitoring checks pass.
6. Add a public data/provenance page and freshness status. A failed refresh
   keeps the previous validated forecast visible and displays its timestamp
   rather than serving partial data.

## Delivery sequence and acceptance criteria

1. **Domain and archive foundation:** configurable 60°N map domain; full selected-run archive with disk estimates, manifests, checksums, fixtures, and no tracked data.
2. **Interpretation contract:** structured source-profile schema plus on-map labels and Sources prose for all three views and climatologies; test that unavailable products cannot be labelled as probabilities.
3. **Source expansion:** intake research, adapter, archive, and profile for ECMWF extended range, then GloSea6; add common-hindcast verification before publishing their provisional rank.
4. **Optional wind decision:** prototype and visually review the 850-hPa layer; proceed only if the intended source set supports a comparable product.
5. **Composite research:** compare past forecasts against observations, derive
   transparent source weights from periods held back for evaluation, and publish
   the three experimental composite maps with a receipt of sources, weights,
   and exclusions.
6. **Cloudflare release:** publish validated static artifacts through R2 and
   Pages with preview, production, rollback, cache, and failure-status tests.

Completion means a visitor can identify geographic extent, forecast issue and
valid period, source run, climatology, member treatment, contributing sources,
and data freshness for every displayed map. Raw data and credentials remain
private, and each public artifact is reproducible from retained provenance.

## Todo

Tick each item as the work lands, and link the notes file that records it.

### 1. Domain and archive foundation

- [ ] Configurable rendering extent, defaulting to 15–60°N / 150–45°W
- [ ] State, province, coastline, and explicit lat/lon extent on every map
- [ ] Issue month/year selector, defaulting to the newest local issue
- [ ] Valid-period selector limited to periods present for the source/variable
- [ ] Issue and valid period carried in page title, map card, URL, and catalogue
- [ ] Full selected-run archive: all variables, leads, members, and climatology inputs
- [ ] Retained provider response, request/URL, checksums, and provider metadata per run
- [ ] Refresh command reports selected scope and disk use before large downloads
- [ ] Test fixtures for the archive layout, with no forecast data tracked in Git

### 2. Interpretation contract

- [ ] Structured source-profile schema covering climatology provenance
- [ ] Mean anomaly labels state provider-published vs member-derived, units, reference
- [ ] Probability labels state categories, thresholds, and calibration status
- [ ] Member agreement labelled descriptively, with member count and threshold
- [ ] Test that a source without calibrated probabilities cannot be labelled as one

### 3. Source expansion

- [ ] ECMWF ENS extended range: source-intake record
- [ ] ECMWF ENS extended range: adapter, archive, and profile
- [ ] Met Office GloSea6: source-intake record
- [ ] Met Office GloSea6: adapter, archive, and profile
- [ ] Common-hindcast verification over the domain before showing any source ranking

### 4. Optional wind overlay

- [ ] Confirm 850-hPa vector wind availability across the intended source set
- [ ] Prototype thinned member-mean arrow field with flow-toward legend
- [ ] Decide to ship or drop the layer after visual review

### 5. Composite research

- [ ] Source-eligibility manifest per variable, month, and view
- [ ] Documented common display grid and regridding step
- [ ] Held-out hindcast verification table of past forecasts vs observations
- [ ] Region/variable/month/lead-dependent source weights
- [ ] Three composite products published with sources, weights, and exclusions
- [ ] Equal-weight composite shown only as an explicitly experimental view

### 6. Cloudflare release

- [ ] Public asset inventory with sizes, retention, and cache headers
- [ ] Production and preview R2 buckets/prefixes, raw inputs excluded
- [ ] Least-privilege, environment-scoped CDS and R2 secrets
- [ ] Atomic publication: validate, upload versioned prefix, flip current manifest
- [ ] Pages previews for pull requests, production for `main`
- [ ] Public data/provenance page and freshness status
- [ ] Failed refresh keeps the previous validated forecast visible
- [ ] Custom domain bound only after cache, rollback, and monitoring checks pass
