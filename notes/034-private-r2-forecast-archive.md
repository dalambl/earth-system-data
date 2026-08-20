# Private R2 forecast archive

## Objective

Make Cloudflare R2, rather than GitHub Actions cache, the durable private
archive for raw provider downloads, normalized Zarrs, archive state, and
rendered local catalogue inputs. GitHub Actions must restore that archive at
the start of a run, package only retained maps, and deploy only the allowlisted
public map bundle. Provider downloads and private-archive updates run locally.

## Boundary

The private bucket contains `data/raw/`, `data/normalized/`, `data/state/`,
and `data/rendered/`. It has no public domain and is never referenced by the
browser. `data/public/` remains an ephemeral deployment bundle containing only
the app shell, public catalogue, and catalogued map images.

## Archive contract

Use the private bucket `climate-outlook-archive` with the fixed prefix
`forecast-data/`. Object names mirror the local `data/` tree:

```text
forecast-data/raw/<source>/<run>/...
forecast-data/normalized/<source>/<run>.zarr/...
forecast-data/state/archives/<source>.json
forecast-data/rendered/catalog.json
forecast-data/rendered/maps/...
```

Every retained provider run already has a request/manifest/checksum contract.
Uploads preserve these immutable run paths. The mutable archive-state and
rendered catalogue files are updated only after a successful refresh and
public-bundle validation.

## Operational workflow

### Local archive update

When asked to refresh forecasts, perform this sequence from the repository
root. The local shell must already have the four `R2_ARCHIVE_*` variables and
the CDS credentials configured; never request or print their values.

```bash
uv run sync-forecast-archive pull
uv run archive-seasonal-history --start 2026-01
uv run archive-seasonal-anomalies --start 2026-01
uv run refresh-forecasts
uv run sync-forecast-archive push
```

1. Restore `data/raw`, `data/normalized`, `data/state`, and `data/rendered`
   from the private R2 prefix using a least-privilege S3 token.
2. Run the monthly-member and anomaly-member archive commands. Their existing
   state files skip completed issue/source/region chunks.
3. Refresh current CFSv2 and C3S products, render all retained issues, and
   rebuild the retained catalogue.
4. Upload the updated private archive to R2. Exclude `data/public/` and any
   credentials; delete no remote objects.

### GitHub Actions publication

1. Restore only `data/rendered/` from the private archive in R2.
2. Build and validate `data/public/` from the retained rendered maps and
   catalogue.
3. Deploy that public bundle through the existing Workers Static Assets command.

The publication action does not contact forecast providers, run refresh or
archive commands, download raw/Zarr data, or update the private archive. An
R2 transfer failure aborts before deployment, preserving the previous public
site.

After a successful local archive update, dispatch `Publish forecast site` from
`main`, wait for it to complete, then confirm the live `catalog.json` contains
the expected sources and issue months. It restores only `rendered` from R2,
validates the public bundle, and deploys it.

## Configuration

Add protected production-environment secrets:

- `R2_ARCHIVE_ENDPOINT_URL`
- `R2_ARCHIVE_ACCESS_KEY_ID`
- `R2_ARCHIVE_SECRET_ACCESS_KEY`
- `R2_ARCHIVE_BUCKET` (`climate-outlook-archive`)

The token needs only object list/get/put for this bucket. No R2 credential is
put in source, generated assets, browser JavaScript, or map metadata.

## Implementation and verification

- Added `sync-forecast-archive pull|push`, using R2's S3-compatible API and
  SHA-256 metadata to skip verified objects and reject corrupt downloads.
- Pull supports a directory allowlist; publication restores only `rendered`,
  while a local archive refresh restores and saves the complete private set.
- The sync allowlist is `raw`, `normalized`, `state`, and `rendered`; it never
  uploads `public`, temporary files, or credentials, and never deletes remote
  objects.
- Replaced the Actions cache with an R2 restore. The publish workflow now only
  restores, prepares/validates the public map bundle, and deploys it.
- Added fake-S3 tests for checked uploads, unchanged-file skipping, verified
  restores, and public-bundle exclusion. The complete format, lint, type, and
  test suite passes locally.

## Rollout

Provision the private bucket and GitHub production secrets before enabling the
new workflow. Seed it once from a known-good local `data/` archive using the
local refresh-and-push sequence. The initial seed and first successful
map-only restore/deploy completed on 2026-08-20; the Actions cache dependency
is fully removed.
