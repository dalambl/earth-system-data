# Project overview

Climate Outlook is an experimental application for ingesting NOAA, ECMWF,
and other numerical weather prediction products, aggregating forecasts to
target regions, and producing signals for hydrology and energy-demand work.

## Current status

**2026-08-21** — The public August catalogue includes the Met Office GloSea6
North America mean forecasts and the experimental CFSv2/ECMWF mean-anomaly
blend for both regions. Publication now retrieves GloSea6 and current ECMWF
anomaly members before composing maps; map-only archive restoration no longer
blocks or falsely advertises a missing composite.

**2026-08-20** — CPC's August CFSv2 E3 monthly anomalies are available and
render correctly for both regions. The deployment workflow now refreshes and
archives the public CFSv2 feed before packaging maps; CFSv2 Mean forecast is
omitted because the configured CPC fields are anomalies rather than absolute
forecasts.

**2026-08-20** — The private R2 archive is seeded and has completed its first
map-only restore/deploy. It replaces GitHub Actions cache for raw forecast
files, normalized Zarrs, archive state, and rendered retained-map inputs.
Local refreshes update that archive; GitHub Actions only restores rendered
maps, validates/packages them, and deploys the public bundle. The browser and
public Worker bundle remain strictly limited to generated maps and metadata.

**2026-08-19** — The local forecast archive contains January 2026 onward C3S
Zarrs for North America and Europe and renders their absolute member means as
Mean forecast maps. The dashboard has verified July and August issue choices
for all three active C3S sources, while CFSv2 retains its current rolling
products between prior month-boundary snapshots.

**2026-08-19** — Downloaded and rendered the August 2026 C3S member products
for ECMWF SEAS5, Météo-France System 9, and DWD GCFS System 22 across North
America and Europe. The local catalogue now contains 316 verified map artifacts
covering September 2026 through February 2027, including the newest retained
CFSv2 maps. A pre-issue-month catalogue is now safely discarded and rebuilt
during refresh rather than blocking it; CFSv2 falls back to its retained run
between monthly snapshots.

**2026-08-05** — The dashboard now renders the latest retained GloSea6
absolute member-mean forecasts for North America. Provider-matched hindcast
data is still required before publishing GloSea anomaly, probability, or
agreement maps.

**2026-08-05** — CFSv2 has retained August 2026 maps for North America and
Europe. The matching August C3S seasonal releases are not published in CDS
yet; unavailable cards now make that provider-side availability explicit, and
the publication workflow retains July C3S inputs until the common 10th-of-month
release boundary.

**2026-08-05** — NOAA's historical CFSv2 monthly-mean GRIB2 archive currently
ends at May 2026. June and July 2026 cannot yet be added as gridded
Xarray/Zarr runs; CPC's history for those issues is rendered-map only.

**2026-08-05** — The local forecast viewer has a clean, editorial design
system: restrained navigation, readable grouped controls, bordered map/source
cards, and responsive one-column mobile layouts. Browser checks now cover the
North America, Europe, and source views.

**2026-08-05** — The Cloudflare hosting plan now fixes the first public product
as rendered maps and catalogue metadata only, selects
`climateoutlook.lambl.net` for the app and
`assets.climateoutlook.lambl.net` for public maps, and retains raw provider
files and normalized Zarr stores indefinitely in a private R2 archive.

**2026-08-05** — The public site deployment now targets the
`climate-outlook` Cloudflare Workers Static Assets Worker. GitHub Actions
retains all forecast acquisition and Python rendering, then deploys only the
validated public bundle to Cloudflare.

**2026-08-05** — Historical C3S anomaly-member retrieval now complements the
raw member archive, enabling archived mean-anomaly, probability, agreement,
and wind maps with the provider-matched model climate.

**2026-08-05** — The dashboard can now select any retained C3S issue month.
It renders archived Zarr member fields as separate absolute mean-forecast maps
(°C and mm/day), preserving existing map artifacts across refreshes.

**2026-08-05** — A resumable January 2026 onward archive command now retains
monthly member forecasts and Zarr stores for the active C3S seasonal sources:
ECMWF SEAS5, Météo-France System 9, and DWD GCFS System 22. The CPC CFSv2
endpoint has no corresponding historical member-NetCDF archive for this period;
its live refresh remains append-only from the first retained run onward.

**2026-08-05** — CFSv2 retention is now monthly: only E3 windows ending on
the first of a month, and same-day CPC probability inputs, are retained. The
ten-day E3 window therefore covers the preceding ten days.

**2026-08-05** — The dashboard now has a Europe tab covering 30–72°N and
30°W–60°E, including Iceland. Current CFSv2, ECMWF SEAS5, Météo-France System 9, and DWD System
22 data are retained independently from North America; the Europe tab defaults
to their shared July 2026 seasonal issue.

**2026-08-05** — Météo-France System 9 and DWD GCFS System 22 current
postprocessed C3S seasonal forecasts are now retained and rendered locally.
Each uses provider-native model-climate anomalies and member-derived
probability/agreement views; the July 2026 runs supply six monthly leads.

**2026-08-05** — CFSv2 issue-month indexing now uses the latest initialization
in each E3 ten-day window. This keeps its current August anomaly maps and
next-month September probability maps in the same August issue while retaining
their distinct valid months. The dashboard now defines variable, issue month,
and valid month beside the corresponding controls.

**2026-08-02** — The forecast-expansion plan is now a living checklist. The
60°N/issue-aware local catalog, run manifests, source explanations, source
profiles, an experimental mean-anomaly composite, SEAS5 10 m member-mean wind
overlay, and a catalog-validated Cloudflare Pages publication foundation are
complete. The local viewer now presents one source profile per row and larger,
two-column forecast maps. Historical backfills, new-source adapters, verified composite
weights, compatible probability/agreement composites, optional cross-source
850-hPa wind, and deployment configuration remain open.

**2026-08-02** — The Cloudflare hosting and data-delivery plan recommends a
static public product: Pages serves the application and release catalogue while
R2 serves immutable, versioned rendered maps and small approved metadata. Raw
forecast data and Zarr stores remain private. It defines the release contract,
cache/rollback rules, access separation, and staged delivery work.

**2026-08-02** — ECMWF ENS sub-seasonal and Met Office GloSea6 setup
requirements are recorded in `022-ecmwf-ens-and-glosea6-source-setup.md`.
ECMWF needs the appropriate real-time and, for backfill, archive service
agreements. GloSea6 should use CDS only after its current member/hindcast
coverage is confirmed; otherwise it needs an authorized Met Office delivery.

**2026-08-02** — The UK Met Office C3S monthly-member archive has a verified
resumable downloader and Zarr normalization path. Its January 2020 sample is
complete; the January 2020–July 2026 backfill is pending/running separately and
does not yet enable GloSea forecast maps.

**2026-08-02** — Technical reconnaissance of the related
[dynamical.org](https://dynamical.org) platform has been recorded in
`016-dynamical-org-technical-report.md`. Its public site is a Cloudflare Pages
static build, backed by Cloudflare R2 metadata/assets and public AWS S3
Icechunk/Zarr weather stores.

**2026-08-02** — The local site now also refreshes ECMWF SEAS5's latest CDS
postprocessed 51-member anomaly product, rendering CONUS mean anomalies,
member probabilities, and member-agreement maps through six monthly leads.

**2026-08-02** — The repository, package, and local application are named
Climate Outlook (`climate-outlook` / `climate_outlook`).

**2026-08-02** — The public README now explains the local CFSv2/SEAS5 forecast
viewer, its data flow and forecast terminology, local setup, and current
research scope.

**2026-07-31** — The repository is a uv-managed Python 3.13 project with a
geospatial and numerical-weather stack installed. GitHub Actions now runs
locked dependency, formatting, lint, type, test, and import smoke checks on
pull requests and pushes to `main`. A first long-range source survey
identifies C3S seasonal forecasts as the common raw-data route, with NOAA
CFSv2 and ECMWF extended-range as priority complementary feeds. The latest
CFSv2 E3 ensemble has been rendered as monthly temperature and precipitation
anomaly maps for CONUS and Canada. The agreed first product is a localhost-only
two-tab CONUS CFSv2/SEAS5 forecast site, with one all-source map grid per
variable/month, provider-native anomalies, and explicit probability or
member-agreement treatment. The local implementation refreshes live CFSv2 E3
anomalies plus CPC native next-month probabilities, and ECMWF SEAS5's latest
postprocessed 51-member anomaly product. It writes per-run Zarr stores, renders
CONUS monthly maps, and serves the two-tab site.

## Plan

- Implement the staged forecast-expansion and Cloudflare-publication plan in
  [020](020-forecast-expansion-and-publication-plan.md), beginning with the
  configurable 60°N rendering extent and selected-run local archive.
- Collaboratively resolve the public retention, domain, R2 rollout, regional
  summary, and provenance-disclosure choices in
  [021](021-cloudflare-hosting-and-data-delivery-plan.md) before configuring
  Cloudflare resources.

## Notes index

| # | Topic | Summary |
|---|-------|---------|
| [009](009-weather-project-bootstrap.md) | Weather project bootstrap | Replaced the old investment-project metadata with a uv-managed weather-model package, baseline checks, and a small forecast-run contract. |
| [010](010-geospatial-stack.md) | Geospatial stack | Added vector, raster, NetCDF/GRIB, chunked-array, meteorological, regional-mask, and map-plotting dependencies, including the native ecCodes runtime for cfgrib. |
| [011](011-long-range-forecast-sources.md) | Long-range forecast sources | Compared NOAA, ECMWF, C3S, Met Office, DWD, JMA, and BoM products at one-month-plus horizons; identified data access, history, formats, variables, and initial adapter priorities. |
| [012](012-ci.md) | Continuous integration | Added a locked uv/GitHub Actions workflow for formatting, linting, type checking, tests, and geospatial/NWP import smoke tests. |
| [013](013-cfsv2-monthly-conus-canada-heatmaps.md) | CFSv2 monthly anomaly maps | Downloaded the latest CFSv2 E3 ensemble-mean fields and rendered separate monthly CONUS/Canada 2 m temperature and precipitation anomaly heatmaps. |
| [014](014-local-conus-forecast-website-plan.md) | Local CONUS forecast website plan | Defines extensible source adapters, all-source variable/month forecast pages, source profiles with member-treatment detail, and raw-plus-Zarr storage for all available source variables. |
| [015](015-local-cfsv2-site.md) | Local CFSv2 site | Added live CFSv2 E3 anomaly and CPC native probability refreshes, Zarr normalization, static CONUS map rendering, source-aware unavailable states, and a localhost Forecasts/Sources site. |
| [016](016-dynamical-org-technical-report.md) | dynamical.org technical report | Documents the public site's static Eleventy/Cloudflare architecture, its STAC/R2 metadata layer, AWS Icechunk/Zarr weather-data storage, and the separate Kubernetes reformatting pipeline. |
| [017](017-seas5-local-site.md) | Local ECMWF SEAS5 maps | Added a CDS-backed CONUS SEAS5 adapter using postprocessed 51-member anomalies, with mean-anomaly, member-probability, and agreement maps. |
| [018](018-climate-outlook-rename.md) | Climate Outlook rename | Renamed the repository, Python package, local application, and GitHub remote from Earth System Data to Climate Outlook. |
| [019](019-public-readme.md) | Public README | Reframed the README around the local forecast viewer, supported products, map interpretation, setup, and current scope. |
| [020](020-forecast-expansion-and-publication-plan.md) | Forecast expansion and publication plan | Living delivery checklist for the 60°N issue-aware archive, source semantics and climatologies, readable source/map layout, new-source intake, verified SEAS5 10 m wind maps, provenance-rich composites, and Cloudflare Worker/R2 publication. |
| [021](021-cloudflare-hosting-and-data-delivery-plan.md) | Cloudflare hosting and data delivery | Defines the Static Assets Worker/R2 static-map release architecture, the `climate-outlook` Worker deployment, custom app/map domains, and an indefinite private R2 archive for raw and normalized forecast inputs. |
| [022](022-ecmwf-ens-and-glosea6-source-setup.md) | ECMWF ENS and GloSea6 setup | Records the access agreements, requested fields, delivery-route decision, verification gate, credential boundary, and verified resumable C3S monthly-member/Zarr archive path. |
| [023](023-cfsv2-issue-indexing.md) | CFSv2 issue indexing | Indexes CFSv2 E3 products by their latest initialization and explains variable, issue month, and valid month in the forecast dashboard. |
| [024](024-meteo-france-and-dwd-seasonal-forecasts.md) | Météo-France and DWD seasonal forecasts | Added C3S System 9 and System 22 current seasonal anomaly adapters, retaining source-specific requests and member-resolved map products. |
| [025](025-active-seasonal-history.md) | Active seasonal history | Added a resumable January 2026 onward C3S member-forecast archive for ECMWF, Météo-France, and DWD, with raw NetCDF, manifests, and per-run Zarr stores; CFSv2 retains month-start snapshots and cannot yet backfill June/July 2026 from NOAA's archive. |
| [026](026-europe-forecast-dashboard.md) | Europe forecast dashboard | Added a Europe tab, region-scoped forecast artifacts and CDS retrievals, and validated the full western/eastern Europe map layout. |
| [027](027-archive-dashboard.md) | Archive dashboard | Added issue-month selection and direct rendering of retained C3S Zarr member fields as absolute mean forecasts. |
| [028](028-historical-anomaly-archive.md) | Historical anomaly archive | Added a resumable C3S postprocessed anomaly-member archive for historical anomaly, probability, agreement, and wind dashboard maps. |
| [029](029-website-design-refresh.md) | Website design refresh | Applied a clean editorial visual system to the local dashboard and verified desktop and mobile forecast/source views in a browser. |
| [030](030-august-source-availability.md) | August source availability | Verified CFSv2 August maps, confirmed the C3S August release is not yet published, made the dashboard distinguish provider publication lag from a missing local map, and aligned live refresh with the common 10th-of-month C3S boundary. |
| [031](031-glosea6-forecast-dashboard.md) | GloSea6 forecast dashboard | Registered the latest retained GloSea6 monthly members in the forecast renderer and exposed absolute North America mean forecasts. |
| [032](032-august-forecast-refresh.md) | August forecast refresh | Downloaded and verified August C3S maps across both regions, retained CFSv2 maps between snapshots, and rebuilt incompatible local catalogue caches. |
| [033](033-persistent-forecast-history.md) | Persistent forecast history | Preserves regional C3S Zarr histories across publications, renders all active sources' mean forecasts, and retains current CFSv2 rolling products. |
| [034](034-private-r2-forecast-archive.md) | Private R2 forecast archive | Adds a checksummed S3/R2 archive sync; local refreshes update raw/Zarr/state/rendered data, while Actions restores only rendered maps and deploys the public bundle. |
| [035](035-cfsv2-august-refresh.md) | CFSv2 August refresh | Verified August E3 anomalies upstream, added an archive-backed CFSv2 refresh to deployment, and omit unavailable map cards in every dashboard view. |
| [036](036-met-office-and-composite-publication.md) | Met Office and composite publication | Restored August GloSea6 forecast maps and current experimental CFSv2/ECMWF anomaly maps by retrieving the ECMWF normalized input during publication. |
