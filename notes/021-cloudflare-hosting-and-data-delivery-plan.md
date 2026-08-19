# Cloudflare hosting and forecast-data delivery plan

**Status:** collaborative plan; initial product and archive decisions recorded
**Decision date:** 2026-08-02; updated 2026-08-05

## Current deployment decision

The initial app is deployed as the `climate-outlook` **Workers Static Assets**
Worker. GitHub Actions remains responsible for downloading forecasts and
running the Python renderer; it deploys the validated `data/public` directory
with `wrangler deploy --assets`. The Worker serves that completed static bundle
at Cloudflare's edge and does not run scientific processing or hold CDS
credentials. This replaces the previously planned Pages direct-upload project.

## Confirmed decisions

- The production app host is `climateoutlook.lambl.net`; the map-asset host
  will be `assets.climateoutlook.lambl.net` when the public R2 release is
  enabled.
- The first public product is the static app, rendered maps, a catalogue, and
  public source/provenance metadata. No raw forecast grids, Zarr stores, or
  member data will be public.
- A private Cloudflare R2 archive will retain every raw provider response and
  normalized Zarr store indefinitely. These scientific inputs must have no
  lifecycle expiration rule.

Private archive objects will use immutable per-source/run/region prefixes. A
small manifest and checksum accompany every raw response and Zarr store, so a
future refresh cannot silently replace an archived input. Lifecycle deletion is
restricted to transient prefixes such as incomplete uploads and staging files;
the exact cleanup age and whether older retained inputs move from Standard to
Infrequent Access storage remain open cost/operational decisions.

## Recommendation

Publish **pre-rendered, versioned map images plus a small JSON catalogue**. Do
not put raw provider downloads, normalized Zarr stores, ensemble members, or an
on-demand map-rendering service on the public path.

```text
Provider APIs ──> scheduled GitHub Actions refresh ──> private reproducibility archive
                         │
                         ├─ validate ──> R2: immutable public map release
                         │                  assets.<domain>/releases/<release-id>/...
                         │
                         └─ deploy ──> Workers Static Assets: static app + release catalogue
                                            <domain>
Browser ──> Worker app/catalogue ──> versioned R2 PNG/WebP maps
```

Use a Cloudflare Static Assets Worker for the static browser application and R2 for
the public map archive. This fits the current app: the browser selects a map by
catalogue metadata and displays one image; it does not inspect grids or
calculate a forecast. It preserves the local-first contract: raw files, Zarr
data, request receipts, and credentials remain private and reproducible outside
the website.

The current Worker can host the small initial output, but it is the wrong
long-term map archive. R2 has
unlimited objects and bucket storage, is public only by explicit configuration,
and supports objects up to 5 TiB. Historical, issue-aware map products will
eventually stress a static deployment's file-count budget, while R2 is designed
for this object-delivery job. [Workers Static Assets](https://developers.cloudflare.com/workers/static-assets/)
[R2 limits](https://developers.cloudflare.com/r2/platform/limits/)

## Public/private boundary

| Class | Contents | Location | Visibility |
|---|---|---|---|
| App shell | HTML, JavaScript, CSS, release configuration | Workers Static Assets | Public |
| Catalogue | Map metadata, source profiles, freshness, public provenance summary | Worker release, optionally also R2 | Public |
| Rendered maps | PNG first; optional reviewed WebP derivative; safe map receipts | R2 immutable release prefix | Public read-only |
| Future summaries | Small region/lead/variable JSON or columnar summaries | R2 release prefix | Public read-only |
| Reproducibility archive | Raw GRIB/NetCDF, Zarr, members, reforecasts, complete manifests | Local/private archive; private R2 only if separately designed | Private |
| Secrets | CDS and Cloudflare/R2 credentials | GitHub environment secrets / secret store | Never public |

No browser route may expose a provider credential, private bucket URL,
uncropped native grid, or raw member/Zarr URL. Public provenance is a redacted
summary: source, run, method, climatology, inputs, and checksum, without
turning the website into an unreviewed provider-data mirror.

## Data-product decision

### First public product: rendered maps and JSON

Each map is a stable scientific statement with a source, issue, valid period,
variable, view, climatology, member treatment, and rendering version. The
existing `MapArtifact` already carries most of this. Raster assets avoid moving
large data and geospatial computation into browsers, and the JSON catalogue
makes them selectable without a backend.

- It is exactly what the UI needs: a selected card resolves to one static
  asset.
- Workers Static Assets serves the completed browser bundle at the edge; R2 is
  suitable for public unstructured assets and does not charge internet egress.
  [Workers Static Assets](https://developers.cloudflare.com/workers/static-assets/)
  [R2 pricing](https://developers.cloudflare.com/r2/pricing/)
- A full release is validated before a visitor sees it. A failed refresh cannot
  expose a half-computed map.
- Immutable URLs make CDN caching and rollback safe.
- It makes attribution, licence review, visual QA, and provenance clear.

Keep PNG as the first launch format because it is already rendered and
lossless. Generate WebP only as a deployment derivative after side-by-side
checks show that text, coastlines, colour ramps, and wind arrows stay legible.
The catalogue should name the preferred display variant and retain the PNG as a
verifiable release artifact.

### Not yet: public raw forecast grids

Direct browser access to Zarr, NetCDF, GRIB, Cloud-Optimized GeoTIFF, or tiles
is only justified by requirements such as pixel inspection, arbitrary spatial
queries, pan/zoom rendering, or user-defined regional aggregation. It would
increase object count, range-request behaviour, browser memory/CPU, licensing
work, and product complexity. R2 storage is not a client data model or tile
service. Do not design around this until a specific interaction demands it.

### Not yet: on-demand rendering on Workers

Workers can route or authorize a small request, but not replace this Python
geospatial renderer. Current Workers limits include 128 MB memory and 10 ms CPU
on Free (five minutes on paid); this pipeline uses Cartopy, GeoPandas, Rasterio,
Xarray, NetCDF/GRIB tooling, and full model inputs. On-demand rendering would
also depend on provider availability and credentials for each page view.
[Workers limits](https://developers.cloudflare.com/workers/platform/limits/)

### Future interactive path

If users need interaction before a data portal is warranted, publish derived
regional summaries instead of raw grids: JSON by named region/lead/variable
with anomaly, category probability, contributors, and uncertainty label. Store
it beside the map release in R2 and fetch it by release ID. Add a Worker only
when a stable endpoint must combine or authorize static objects. Reconsider a
grid/tile service only after spatial operation, latency, volume, licensing, and
client/service implementation are specified.

## Immutable release contract

Every successful refresh creates a never-reused release ID, for example
`2026-08-02T143012Z-<git-sha>-<catalog-sha-prefix>`, with this R2 layout:

```text
releases/<release-id>/
  catalog.json
  provenance.json
  maps/<variable>/<view>/<issue-month>/<valid-month>/<source-id>.png
  maps/<variable>/<view>/<issue-month>/<valid-month>/<source-id>.webp  # optional
  receipts/<...>.json                                                  # safe to expose only
```

Keep paths relative inside `catalog.json`. Add a small `release.json` in the
Worker bundle with `release_id`, `asset_base_url`, `catalog_sha256`,
`generated_at`, and a compatibility version. The browser resolves a map as
`asset_base_url + relative_map_path`. This retains local portability and avoids
environment-specific URLs in the artifact model.

Before public release, add these deliberate, versioned catalogue fields:

- `schema_version`, `release_id`, `generated_at`, `refresh_started_at`, and
  `published_at` (UTC), plus a plain-language freshness status;
- producer Git revision and renderer version;
- per-artifact byte size, SHA-256, MIME type, preferred variant, and public
  receipt reference when one exists;
- an explicit public allowlist marker.

The Pydantic models currently reject extra fields. Evolve this as a schema
change with fixtures and a backward-read decision; do not silently relax
validation.

### Caching

| URL class | Policy | Reason |
|---|---|---|
| `/release.json` | `no-cache` | Lets an open app discover a new release |
| `releases/<id>/catalog.json` | `public, max-age=31536000, immutable` | Release ID is immutable |
| `releases/<id>/maps/...` and receipts | `public, max-age=31536000, immutable` | Objects are never overwritten |
| App HTML/JS/CSS | short cache initially; fingerprint before immutable caching | Safe application fixes |
| Optional `latest.json` | `no-store` or short TTL | Convenience only, not a consistency boundary |

Attach `assets.<domain>` directly to the public R2 bucket. Do not use `r2.dev`
in production: it is development-only and rate-limited. A custom domain enables
Cloudflare cache configuration, WAF, and access controls. [R2 public buckets](https://developers.cloudflare.com/r2/buckets/public-buckets/)
[R2 cache configuration](https://developers.cloudflare.com/cache/interaction-cloudflare-products/r2/)

### Atomic publication

1. Build a local release manifest and the two public outputs.
2. Validate catalogue schema, artifact existence, image MIME/dimensions,
   checksums, provenance fields, and the public allowlist. Reject symlinks,
   traversal paths, raw formats, and credentials.
3. Upload all R2 objects under a new release prefix with content type and cache
   control; list/read the exact expected keys to verify the upload.
4. Deploy the Worker shell, `release.json`, and catalogue that reference only
   the completed R2 prefix. The Worker deployment is the public pointer flip.
5. Probe the Worker deployment and representative R2 map URLs. Record outcome
   and release digest.

Never overwrite a release object. If R2 upload fails, no Worker deployment can
reference it. If a Worker deployment fails, the prior Worker deployment still
references its complete retained R2 release. This avoids a mutable current
pointer becoming visible before a site is ready.

## Cloudflare resources and access

| Resource | Proposed name | Purpose | Access |
|---|---|---|---|
| Workers Static Assets Worker | `climate-outlook` | App shell and release catalogue | GitHub Actions Workers Scripts Edit token |
| Production public R2 bucket | `climate-outlook-public` | Immutable maps and metadata | CI write/list; anonymous read only via custom domain |
| Preview public R2 bucket | `climate-outlook-preview` | Pull-request fixture releases | Separate CI write/list; isolated from production |
| Private archive | `climate-outlook-archive` | Raw files, Zarr, manifests | No public domain; separate credentials; retained indefinitely |
| Domains | `climateoutlook.lambl.net`, `assets.climateoutlook.lambl.net` | App and map endpoints | Cloudflare DNS/zone administration |
| Optional routing Worker | `climate-outlook-assets` | Later authorization/routing only | No scientific rendering |

Use separate environment-scoped credentials:

- `CLOUDFLARE_ACCOUNT_ID` as a protected GitHub secret; never emit it into
  browser files.
- A production token scoped to the account with **Workers Scripts: Edit**;
  the Wrangler static-assets deployment needs this capability.
- A production R2 S3 token scoped only to the public production bucket with
  object read/write/list; preview has a different token and bucket.
- A private archive token unavailable to the Worker deploy job.
- `CDSAPI_URL` and `CDSAPI_KEY` in protected GitHub production secrets, never
  Cloudflare variables or client JavaScript.

Use GitHub environments for approval/branch protection. Limit every token to
one account and named resource, rotate on exposure, and retain `contents: read`
workflow permission unless another permission is proven necessary.

## Workflow and operational plan

The manual `publish-cloudflare-worker.yml` is the bootstrap: it
refreshes, builds an allowlisted public bundle, and deploys with Wrangler.
Evolve it; the Worker must not fetch CDS data or run Python refreshes itself.

| Trigger | Job | Destination | Purpose |
|---|---|---|---|
| `workflow_dispatch` | Live refresh and publication | Production | Controlled release/recovery |
| Scheduled provider cadence | Live refresh and publication | Production | Normal forecast updates after availability window |
| Pull request changing UI/schema/renderer | Fixture build and deploy | Preview Worker + preview R2 | Review without live provider secrets |
| Push to `main` | Tests; no automatic live refresh initially | None | A code push is not a scientific issue |
| Manual rollback | Redeploy prior Worker version | Production | Restore known-good release |

Keep the non-cancelling publication concurrency group. Once R2 exists, split
the workflow into `test`, `refresh`, `validate`, `upload-assets`,
`deploy-pages`, and `record` jobs. `record` writes the release ID, catalogue
digest, public URLs, input run IDs, prior release, and failure message to the
workflow summary.

Refactor `prepare-public-site` into `data/public/worker` and
`data/public/r2`. Its validation must prove their combined content is exactly
the approved manifest, including expected destinations, and must fail closed on
a private or unlisted file. Local `forecast-site` remains fully local and uses
relative asset paths without R2 credentials.

## Delivery checklist

### 0. Resolve product choices

- [x] Confirm that first launch needs rendered maps/source metadata only.
- [x] Select `climateoutlook.lambl.net` for the app and reserve
  `assets.climateoutlook.lambl.net` for public map assets.
- [x] Use a private R2 archive with no expiry for raw provider responses and normalized Zarr stores.
- [ ] Select public rendered-map retention (recommended: retain every
  intentionally published issue; do not promise raw-data retention publicly).
- [ ] Review CPC, ECMWF/CDS, and future-provider terms for public derivative
  maps, attribution, and retention.
- [ ] Choose whether public receipts show request URLs or only documentation
  links when provider URLs contain signed/query credentials.

### 1. Add the local public-release contract

- [ ] Add release schema, checksums/MIME/dimensions, format preference,
  renderer revision, and redacted provenance.
- [ ] Adapt browser code to resolve a configurable asset base URL while keeping
  local serving independent of R2.
- [ ] Split Worker/R2 public outputs and add strict combined-manifest validation.
- [ ] Add fixtures for stale files, traversal, unlisted maps, raw provider
  files, wrong checksums, and incomplete releases.
- [ ] Compare representative PNG/WebP maps at desktop and mobile widths.

**Exit:** local build creates a complete immutable-looking release plus minimal
Worker directory; it fails closed on unapproved content.

### 2. Provision and prove preview

- [x] Create the `climate-outlook` Static Assets Worker.
- [ ] Create production/preview R2 buckets,
  custom domains, and narrowly scoped environment secrets.
- [ ] Leave `r2.dev` disabled for production.
- [ ] Configure HTTPS, cache rules, and basic traffic protection as needed.
- [ ] Add lifecycle rules for transient prefixes only; never delete retained raw/Zarr
  inputs or a release referenced by a live Worker deployment.
- [ ] Publish and view a harmless fixture through a preview Worker and preview R2.

**Exit:** preview is isolated and needs no production or CDS credential.

### 3. Automate and test production safety

- [ ] Implement the immutable R2-upload then Worker-deploy sequence.
- [ ] Smoke-test status, schema, cache headers, map URL, unavailable-state UI,
  freshness label, and asset loading on the exact deployment URL.
- [ ] Test intentional R2 and Worker failures and prove the live release remains
  complete.
- [ ] Test rollback to a retained release, then forward recovery.
- [ ] Add release-log/workflow-summary evidence and alerting for failures.

**Exit:** a visitor cannot observe a partial release and a maintainer can
identify/restore every live release.

### 4. Operate and extend

- [ ] Schedule only after observing provider publication delays and partial
  availability.
- [ ] Show latest successful generation, source issue time, and stale state.
- [ ] Monitor UI errors, URL availability, R2 storage/object/request use, and
  cache effectiveness.
- [ ] Add region JSON summaries only if a concrete viewer requirement exists.
- [ ] Give any grid/tile-service proposal its own design and licence review.

## Sizing and acceptance criteria

Before provisioning, run one full refresh and record count/bytes by
source/variable/view/issue, PNG/WebP distribution, catalogue/receipt size,
issues per year, and intended published history. Estimate public objects as:

```text
issues retained × sources × variables × views × valid periods × format variants
    + catalogues + receipts + app deployments
```

Use that number—not raw download size—to validate the public architecture. R2's
current Standard free tier includes 10 GB-month, one million Class A, and ten
million Class B operations monthly; prices can change, so alerts and the
calculator remain the operational source of truth. [R2 pricing](https://developers.cloudflare.com/r2/pricing/)

The first hosted release is ready only when a visitor can use the site without
private credentials; every displayed map is immutable, cacheable, catalogued,
and checksummed; public storage contains no raw data or secrets; failure leaves
the previous release visible; preview cannot mutate production; local tests
need no Cloudflare access; and a rollback has been performed and recorded.

## Decisions for our next pass

1. Select public rendered-map retention and whether historical issues are
   browsable at first launch.
2. Set the private-archive storage-class policy: keep all retained data in
   Standard or move older inputs to Infrequent Access after a chosen age.
3. Set the transient-prefix cleanup age for staging and incomplete uploads.
4. Decide whether regional numeric summaries are near-term; if yes, name the
   regions and fields for their first JSON contract.
5. Approve the public-provenance disclosure level after provider licence review.
