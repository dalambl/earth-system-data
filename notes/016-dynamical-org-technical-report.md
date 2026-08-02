# dynamical.org technical architecture report

**Inspected:** 2026-08-02  
**Primary repository:** [dynamical-org/dynamical.org](https://github.com/dynamical-org/dynamical.org) at [`c70d3e3`](https://github.com/dynamical-org/dynamical.org/tree/c70d3e3fe5a218e83715bc23ecc041972bb4ac5c)  
**Related repositories:** [dynamical-stac](https://github.com/dynamical-org/dynamical-stac) at `355612c`, [reformatters](https://github.com/dynamical-org/reformatters)

## Executive summary

`dynamical.org` is a **static documentation and data-catalog website**, not a
conventional server-rendered or SPA application. Node.js and Eleventy generate
HTML/CSS/JavaScript from Markdown, Nunjucks templates, HTML, JavaScript, and
static assets. Cloudflare Pages serves the generated `docs/` directory at
`https://dynamical.org`. No server functions, API routes, database client, or
application secrets are present in the website repository.

The weather data is not stored with the web source. Public, versioned
[Icechunk](https://icechunk.io/) repositories in AWS S3 `us-west-2` expose Zarr
arrays. The web catalog obtains their current locations from a separate STAC
catalog served at `stac.dynamical.org`, whose JSON files are uploaded to
Cloudflare R2. Operational status, pipeline, scorecard, and globe data are
static JSON/CSV/Parquet assets under `assets.dynamical.org`, also served through
Cloudflare; the `wxopticon/` asset prefix is explicitly documented as R2.

```text
GitHub: dynamical.org ──Eleventy build──> Cloudflare Pages ──> dynamical.org
      Markdown/Nunjucks/JS                   static HTML/CSS/JS
                │
                ├──build-time STAC fetch──> stac.dynamical.org (Cloudflare R2)
                │                                    │
Browser ─runtime JSON/Parquet fetch─> assets.dynamical.org (Cloudflare R2)    │
                                                                             v
Raw NOAA/ECMWF/DWD/NASA files ─reformatters─> public AWS S3 Icechunk/Zarr stores
                                  Docker + AWS EKS Kubernetes CronJobs
```

## Website implementation

### Language, framework, and local development

- **Static-site generator:** `@11ty/eleventy` 3.1.6.
- **Build runtime:** Node.js. GitHub Actions uses Node 24.
- **Source formats:** Markdown, Nunjucks, HTML, CommonJS JavaScript, browser
  ES modules, CSS, and static image/font assets.
- **Not used:** React, Vue, Next.js, TypeScript, an ORM, a database, or a
  server-side API layer.
- **Important dependencies:** `@11ty/eleventy-fetch`, RSS and syntax-highlight
  plugins, `markdown-it`, `luxon`, Turf/TopoJSON, Sharp, Satori, and Playwright.
- **Tests:** Node's built-in test runner for fast unit tests and Playwright for
  browser-level scorecard checks.

There is no `package-lock.json`; CI runs `npm install`, not `npm ci`.

| Path | Function |
|---|---|
| `content/` | Authored Markdown/Nunjucks/HTML pages |
| `_includes/` | Layouts and reusable fragments |
| `_data/` | Build-time data sources, notably STAC catalog ingestion |
| `public/` | Copied static assets: CSS, browser modules, images, fonts, CNAME |
| `.eleventy.js` | Eleventy configuration |
| `docs/` | Generated deployment output; not checked in |

The essential website commands are defined in
[`package.json`](https://github.com/dynamical-org/dynamical.org/blob/main/package.json):

```json
"scripts": {
  "build": "STAC_CACHE_DURATION=0s npx @11ty/eleventy",
  "test": "node --test test/*.test.mjs",
  "test:e2e": "playwright test",
  "start": "npx @11ty/eleventy --serve --port=8081",
  "start:staging": "STAC_BASE_URL=https://stac-staging.dynamical.org npx @11ty/eleventy --serve --port=8081"
}
```

Eleventy uses `content/` as input and `docs/` as the published output:

```js
// .eleventy.js
return {
  dir: {
    input: "content",
    includes: "../_includes",
    data: "../_data",
    output: "docs",
  },
};
```

### Build-time catalog generation

The catalog pages are rendered from live STAC metadata *while the static site
is built*. The browser does not query STAC to render ordinary catalog pages.
Production builds have no STAC cache; local builds default to one hour. Pages
preview builds point at the staging catalog automatically.

```js
// _data/catalog.js
const STAC_BASE_URL =
  process.env.STAC_BASE_URL ||
  (process.env.CF_PAGES_BRANCH && process.env.CF_PAGES_BRANCH !== "main"
    ? "https://stac-staging.dynamical.org"
    : "https://stac.dynamical.org");

const STAC_CACHE_DURATION = process.env.STAC_CACHE_DURATION || "1h";

module.exports = async function () {
  const rootCatalog = await fetch(`${STAC_BASE_URL}/catalog.json`, {
    type: "json", duration: STAC_CACHE_DURATION,
  });
  const childLinks = rootCatalog.links.filter((link) => link.rel === "child");
  const entries = await Promise.all(childLinks.map(async (link) => {
    const collection = await fetch(link.href, {
      type: "json", duration: STAC_CACHE_DURATION,
    });
    return { status: "live", ...reshapeStacCollection(collection) };
  }));
  validateEntries(entries); // aborts a bad Pages deployment
  return { entries /* plus grouped models, forecasts, analyses */ };
};
```

Templates then paginate those entries into dataset pages and emit JSON-LD.
The STAC collection is the source of truth for variable lists, dimensions,
documentation, license links, extent, and Icechunk access URLs.

### Dynamic browser features

The site has no bespoke backend, but browser code fetches changing files:

| Feature | Location | When fetched |
|---|---|---|
| Status summary/incidents/event log | `assets.dynamical.org/status/` | Browser runtime |
| Pipeline dashboard/history/feed | `assets.dynamical.org/wxopticon/` | Browser runtime |
| Scorecard stations | `assets.dynamical.org/scorecard/stations.csv` | Build time, one-day cache |
| Scorecard measurements | `assets.dynamical.org/scorecard/statistics.parquet` | Browser runtime |
| Usage count | `assets.dynamical.org/site/usage-data.json` | Build time, one-day cache |
| Globe data | `assets.dynamical.org/site/globe-data.json` | Browser runtime |

For example, the configurable status input is just a static URL exposed to the
front-end template:

```js
// _data/statusFeed.js
module.exports = process.env.STATUS_URL ||
  "https://assets.dynamical.org/status/status.json";
```

The base template also loads Sentry (browser errors) and PostHog (anonymous
product analytics). These are third-party observability/analytics integrations,
not data-storage or application-serving infrastructure.

## Hosting and deployment

### Public site: Cloudflare Pages

The active hosting target is **Cloudflare Pages**:

- The repository's current maintainer instructions say `main` automatically
  deploys to Cloudflare Pages and that `docs/` is regenerated/not checked in.
- The live page includes a `*.dynamical-org.pages.dev` deployment URL in its
  HTML metadata and has Cloudflare response headers.
- `public/CNAME` contains `dynamical.org`.
- The site code uses Cloudflare Pages environment variables `CF_PAGES_BRANCH`
  and `CF_PAGES_URL`.

The site repository does not contain a deploy workflow because the deployment
connection lives in Cloudflare. Pushes to `main` deploy. The STAC production
workflow calls a protected Pages deploy hook after metadata upload, forcing the
static catalog HTML to be rebuilt after STAC changes.

The top-level website `README.md` still says GitHub Pages. That is stale: the
current maintainer instructions, source configuration, deployment hook, and
live deployment URL all identify Cloudflare Pages.

### Public domains and origins

| Host | Role | Proven hosting detail |
|---|---|---|
| `dynamical.org` | Static site | Cloudflare Pages custom domain |
| `assets.dynamical.org` | Shared identity assets plus JSON/CSV/Parquet data | Cloudflare-fronted object assets; wxopticon prefix documented as R2 |
| `stac.dynamical.org` | Production STAC catalog/collections | `dynamical-stac` uploads JSON to R2 bucket `stac` |
| `stac-staging.dynamical.org` | Preview STAC catalog | Separate R2 bucket `stac-staging` |
| `status.dynamical.org` | Status/webhook service | Cloudflare-fronted; an observed `modal-function-call-id` header indicates a Modal function behind it |

Cloudflare fronts all of these domains, so Cloudflare headers alone do not
identify each origin. The STAC/R2 conclusion is direct code/workflow evidence;
the `assets` R2 conclusion is direct repository-plan evidence for its dynamic
pipeline assets.

## Data storage and access

### STAC metadata and website supporting data

[`dynamical-stac`](https://github.com/dynamical-org/dynamical-stac) is a small
Python 3.12+ project that generates and validates static STAC JSON. Its
production upload uses an S3-compatible boto3 client configured with Cloudflare
R2 credentials:

```python
# dynamical-stac/src/upload.py
_BUCKET = os.environ.get("R2_BUCKET", "stac")


def upload(stac_dir: pathlib.Path) -> None:
    s3 = boto3.client(
        "s3",
        endpoint_url=os.environ["R2_ENDPOINT_URL"],
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
    )
    for file in sorted(stac_dir.rglob("*.json")):
        s3.upload_file(
            str(file),
            _BUCKET,
            str(file.relative_to(stac_dir)),
            ExtraArgs={"ContentType": "application/json"},
        )
```

The deployment workflow confirms the two R2 locations and the Pages rebuild:

```yaml
# dynamical-stac/.github/workflows/upload-stac.yml
- run: uv run --locked python src/__main__.py upload stac
  env:
    R2_ENDPOINT_URL: ${{ secrets.R2_STAC_ENDPOINT_URL }}
    R2_ACCESS_KEY_ID: ${{ secrets.R2_STAC_ACCESS_KEY_ID }}
    R2_SECRET_ACCESS_KEY: ${{ secrets.R2_STAC_SECRET_ACCESS_KEY }}
- name: Trigger dynamical.org rebuild
  run: curl -fsS -d "" "$DEPLOY_HOOK"
```

The corresponding staging workflow sets `R2_BUCKET: stac-staging` and
regenerates an inclusive catalog with the staging root URL before uploading.

### Weather-data stores: AWS S3 + Icechunk/Zarr

The production STAC catalog currently advertises these public AWS S3 buckets,
each in `us-west-2`:

| Dataset family | Icechunk bucket |
|---|---|
| NOAA GFS analysis and forecast | `dynamical-noaa-gfs` |
| NOAA GEFS analysis and 35-day forecast | `dynamical-noaa-gefs` |
| NOAA HRRR analysis, materialized forecast, virtual forecast | `dynamical-noaa-hrrr` |
| NOAA MRMS CONUS analysis | `dynamical-noaa-mrms` |
| ECMWF AIFS single | `dynamical-ecmwf-aifs-single` |
| ECMWF AIFS ensemble and IFS ensemble | `dynamical-ecmwf-aifs-ens` |
| DWD ICON-EU | `dynamical-dwd-icon-eu` |
| NASA IMERG Early and Late | `dynamical-nasa-imerg` |

Every STAC collection contains an `icechunk` asset (`s3://…`) and an
`icechunk-https` asset, such as:

```json
"icechunk-https": {
  "href": "https://dynamical-noaa-gefs.s3.us-west-2.amazonaws.com/noaa-gefs-forecast-35-day/v0.2.0.icechunk",
  "type": "application/x-icechunk",
  "title": "Icechunk v2 repository (HTTPS)"
}
```

The expected client pattern is to resolve the current URL through STAC rather
than hard-code the versioned object path:

```python
import icechunk
import pystac
import xarray as xr

catalog = pystac.Catalog.from_file("https://stac.dynamical.org/catalog.json")
collection = catalog.get_child("noaa-gfs-forecast")
asset = collection.assets["icechunk-https"]

repo = icechunk.Repository.open(icechunk.http_storage(asset.href))
session = repo.readonly_session("main")
ds = xr.open_zarr(session.store, chunks=None)
```

The historic `data.dynamical.org` proxy is not the current data interface. The
site's July 2026 update says it will be discontinued at the end of August, and
its root returned HTTP 404 during this inspection.

### Materialized and virtual data mean different physical storage

- **Materialized datasets:** a pipeline downloads provider files, transforms and
  rechunks selected variables, and writes their data/metadata into a Dynamical
  Icechunk/Zarr repository in the S3 bucket.
- **Virtual datasets:** the Dynamical Icechunk repository contains Zarr metadata
  and manifests with `(location, offset, length)` references into the original
  provider files. A per-variable codec such as `GribberishCodec` decodes bytes
  at read time. The Icechunk manifests live in the Dynamical S3 bucket, while
  the large source bytes remain in the public upstream object store.

NOAA catalog records specifically name NOAA Open Data Dissemination/AWS Open
Data and NOAA NOMADS as source paths. ECMWF, DWD, and NASA adapters ingest their
respective provider products. Per-collection STAC `description_details` and
validation reports are the authoritative source for each transformation.

## Reformatting and operational data pipeline

The public website does not operate the weather transformation pipeline.
That work is in [dynamical-org/reformatters](https://github.com/dynamical-org/reformatters):

- **Runtime:** Python 3.14+, xarray, Dask, Zarr, Icechunk, s3fs/obstore,
  Rasterio/rioxarray, NumPy/Pandas, HTTP clients, and Gribberish.
- **Packaging:** Docker images.
- **Execution:** Kubernetes indexed jobs and CronJobs on AWS EKS.
- **Image registry:** Amazon ECR.
- **Authentication/deploy:** GitHub Actions uses AWS OIDC credentials, updates
  kubeconfig, builds/pushes a multi-architecture image, then calls the
  reformatter deployment command.
- **Operations:** update CronJobs are paired with validation CronJobs; Sentry
  tracks cron failures and logs. Backfills fan out across indexed workers.

The essential production-deploy sequence is visible in the workflow:

```yaml
# reformatters/.github/workflows/deploy-operational-updates.yml
- uses: aws-actions/configure-aws-credentials@…
  with:
    role-to-assume: ${{ secrets.AWS_ROLE_TO_ASSUME }}
    aws-region: ${{ secrets.AWS_REGION }}
- run: aws eks update-kubeconfig --name ${{ secrets.EKS_CLUSTER_NAME }}
- uses: depot/build-push-action@…
  with:
    platforms: linux/amd64,linux/arm64
    push: true
    tags: ${{ env.IMAGE_TAG }}
    file: deploy/Dockerfile
- run: uv run main deploy --docker-image ${{ env.IMAGE_TAG }}
```

Virtual stores commit each discovered source-file update atomically. Thus a
reader of the `main` Icechunk branch sees a fully committed file/update or none
of it, rather than partly written data. Immutable, split manifests prevent a
large historical archive from requiring its full metadata to be rewritten for
every operational append.

## Quality and monitoring

- Website unit tests run on every pull request and `main` push.
- Browser scorecard rendering runs on related pull requests and daily at
  08:00 UTC, checking against the real published Parquet data.
- STAC code validates schema, links, storage readability, and compatible client
  releases; it deploys a Modal read canary every 10 minutes that opens each
  advertised Icechunk store and reads a value.
- Reformatters gate production deployment on code-quality success and have
  dataset-level validation CronJobs.

## Practical takeaway

For data consumers, the durable integration boundary is
`https://stac.dynamical.org/catalog.json` (or the `dynamical-catalog` client),
not generated website HTML or an old `data.dynamical.org` URL. Resolve the
current Icechunk asset from STAC and read the Zarr data directly from public
object storage. For contributors, website presentation changes belong in
`dynamical.org`; data transformation belongs in `reformatters`; published
catalog metadata belongs in `dynamical-stac`.

## Evidence consulted

- [Website package scripts/dependencies](https://github.com/dynamical-org/dynamical.org/blob/main/package.json), [Eleventy configuration](https://github.com/dynamical-org/dynamical.org/blob/main/.eleventy.js), and [current deployment instructions](https://github.com/dynamical-org/dynamical.org/blob/main/CLAUDE.md)
- [Build-time STAC provider](https://github.com/dynamical-org/dynamical.org/blob/main/_data/catalog.js), [status feed configuration](https://github.com/dynamical-org/dynamical.org/blob/main/_data/statusFeed.js), and [wxopticon R2 plan](https://github.com/dynamical-org/dynamical.org/blob/main/plan/60_wxopticon_dashboard.md)
- [Production STAC catalog](https://stac.dynamical.org/catalog.json), [R2 upload workflow](https://github.com/dynamical-org/dynamical-stac/blob/main/.github/workflows/upload-stac.yml), and [upload implementation](https://github.com/dynamical-org/dynamical-stac/blob/main/src/upload.py)
- [Reformatter production deployment](https://github.com/dynamical-org/reformatters/blob/main/.github/workflows/deploy-operational-updates.yml) and [virtual-dataset design](https://github.com/dynamical-org/reformatters/blob/main/docs/virtual_datasets.md)
