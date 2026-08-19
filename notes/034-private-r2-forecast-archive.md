# Private R2 forecast archive

## Objective

Make Cloudflare R2, rather than GitHub Actions cache, the durable private
archive for raw provider downloads, normalized Zarrs, archive state, and
rendered local catalogue inputs. GitHub Actions must restore that archive at
the start of a run, download only missing source issues, write updated objects
back to R2, and deploy only the allowlisted public map bundle.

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

## Workflow

1. Restore `data/raw`, `data/normalized`, `data/state`, and `data/rendered`
   from the private R2 prefix using a least-privilege S3 token.
2. Run the monthly-member and anomaly-member archive commands. Their existing
   state files skip completed issue/source/region chunks.
3. Refresh current CFSv2 and C3S products, render all retained issues, and
   prepare the validated public bundle.
4. Upload the updated private archive to R2. Exclude `data/public/` and any
   credentials; delete no remote objects.
5. Deploy `data/public/` through the existing Workers Static Assets command.

An R2 transfer failure aborts before deployment, preserving the previous public
site. A deployment failure leaves the private archive intact for retry.

## Configuration

Add protected production-environment secrets:

- `R2_ARCHIVE_ENDPOINT_URL`
- `R2_ARCHIVE_ACCESS_KEY_ID`
- `R2_ARCHIVE_SECRET_ACCESS_KEY`
- `R2_ARCHIVE_BUCKET` (`climate-outlook-archive`)

The token needs only object list/get/put for this bucket. No R2 credential is
put in source, generated assets, browser JavaScript, or map metadata.

## Implementation and verification

- Add an archive-sync command that uses the S3-compatible API, verifies all
  uploaded/downloaded object checksums, and supports `pull` and `push` modes.
- Replace GitHub Actions cache restore/save with archive-sync pull/push.
- Keep the workflow’s public-bundle validation before upload/deploy.
- Test local pull/push behavior against a fake S3 client, including missing
  remote prefixes, changed files, and private/public path exclusion.
- Run the normal checks, refresh a local fixture, and prove the public bundle
  contains no raw or Zarr data.

## Rollout

Provision the private bucket and GitHub production secrets before enabling the
new workflow. Seed it once from a known-good local `data/` archive or let the
first production run populate it. After one successful restore/refresh/push
cycle, remove the GitHub cache dependency entirely.
