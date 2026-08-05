# Climate Outlook

Climate Outlook
turns public numerical weather prediction products into comparable monthly maps
for North America through 60°N, including southern and central Canada.

It currently refreshes and displays:

- **NOAA CFSv2 E3** monthly 2 m temperature and precipitation anomalies, plus
  CPC's published next-month below/near/above-normal probabilities.
- **ECMWF SEAS5** monthly temperature and precipitation anomalies from the
  Copernicus Climate Data Store (CDS), together with member probability and
  agreement maps and a 10 m member-mean wind overlay when CDS credentials are
  available.

The source catalogue also records the planned ECMWF extended-range and Met
Office GloSea6 integrations. Their maps remain unavailable until their
respective real-time and hindcast access routes are configured.

## What the maps mean

An anomaly is a departure from that provider's own model climatology. It is not
necessarily a departure from observed weather normals, and values from
different providers should be compared with that distinction in mind.

Every forecast view keeps its issue month and valid month separate. A member
agreement map is an uncalibrated concentration signal, not a probability. Wind
arrows point toward the direction air is flowing and show the 10 m ensemble-mean
wind anomaly, not the meteorological direction *from* or an 850-hPa wind.

## Run it locally

Install [uv](https://docs.astral.sh/uv/), then install the locked environment:

```bash
uv sync
```

Refresh available forecasts and start the local site:

```bash
uv run refresh-forecasts
uv run forecast-site
```

Open the `http://127.0.0.1:...` address printed by the server. The Forecasts
tab compares sources for a variable, month, and map view; the Sources tab
records the data source, climatology, resolution, ensemble treatment, and map
construction for each provider.

The first command downloads current CFSv2 products automatically. To include
SEAS5, create a CDS account, accept the relevant dataset terms, and configure
your CDS API credentials in `~/.cdsapirc` before refreshing. You can set the
server port explicitly with `uv run forecast-site --port 8765`.

## Data flow

```text
NOAA CPC / ECMWF CDS
          │
          ▼
   local raw downloads
          │
          ▼
normalized per-run Zarr data
          │
          ▼
North American map images + catalog.json
          │
          ▼
local static forecast site
```

All downloaded and generated forecast files live under `data/`, which is
ignored by Git. Running `forecast-site` before a refresh still starts the site,
but it will have no forecast maps to show.

## Development

Run the full local check suite with:

```bash
uv sync --locked --dev
uv run ruff format --check
uv run ruff check
uv run ty check
uv run pytest
```

Useful commands:

```bash
uv run climate-outlook       # package entrypoint
uv run refresh-forecasts     # download, normalize, and render forecasts
uv run forecast-site         # serve the generated local catalog
uv run prepare-public-site   # copy catalogued public assets into data/public
```

## Publication

`.github/workflows/publish-cloudflare-worker.yml` is a manually triggered
Cloudflare Workers Static Assets publication workflow. It refreshes forecasts, prepares only
the catalogued static assets, rejects stale or non-catalogued output before
deployment, and deploys with runtime-only GitHub secrets.
Before enabling it, configure `CDSAPI_URL`, `CDSAPI_KEY`,
`CLOUDFLARE_API_TOKEN`, and `CLOUDFLARE_ACCOUNT_ID`. The token needs
**Account → Workers Scripts → Edit** for the account that owns the
`climate-outlook` Worker. Raw downloads, normalized Zarr stores, manifests,
and credentials are never published.

## Repository layout

- `src/climate_outlook/` — forecast-source adapters, normalization, rendering,
  catalog generation, and local site assets
- `tests/` — automated checks for the data and catalog contracts
- `notes/` — experiment records, source research, and implementation decisions
- `data/` — local source files and generated forecast artifacts (ignored by Git)

## Status and direction

The present product is deliberately local-first: a reproducible North American
view of available CFSv2 and SEAS5 seasonal guidance. The running implementation
checklist and remaining source-access, historical, composite, and publication
work are in
[notes/overview.md](notes/overview.md).
