# Climate Outlook

Climate Outlook is an experimental, local-first seasonal forecast viewer. It
turns public numerical weather prediction products into comparable monthly maps
for the contiguous United States (CONUS), with the eventual goal of producing
regional signals useful for hydrology and energy-demand analysis.

It currently refreshes and displays:

- **NOAA CFSv2 E3** monthly 2 m temperature and precipitation anomalies, plus
  CPC's published next-month below/near/above-normal probabilities.
- **ECMWF SEAS5** monthly temperature and precipitation anomalies from the
  Copernicus Climate Data Store (CDS), together with member probability and
  agreement maps when CDS credentials are available.

The project downloads source files into local Git-ignored storage, normalizes
them into Zarr datasets, renders static map images, and serves a small browser
catalog on `127.0.0.1`. It is research tooling—not an operational forecast
service, a calibrated decision product, or a general-purpose Python library.

## What the maps mean

An anomaly is a departure from that provider's own model climatology. It is not
necessarily a departure from observed weather normals, and values from
different providers should be compared with that distinction in mind.

CFSv2 E3 anomaly maps are CPC-published ensemble means. Its next-month maps
are CPC's published categorical probabilities. SEAS5 member probability is the
share of members above or below ECMWF's model climate; member agreement is the
difference between those shares. Neither SEAS5 measure is presented as a
calibrated tercile forecast.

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
CONUS map images + catalog.json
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
```

## Repository layout

- `src/climate_outlook/` — forecast-source adapters, normalization, rendering,
  catalog generation, and local site assets
- `tests/` — automated checks for the data and catalog contracts
- `notes/` — experiment records, source research, and implementation decisions
- `data/` — local source files and generated forecast artifacts (ignored by Git)

## Status and direction

The present product is deliberately narrow: a reproducible, local CONUS view
of available CFSv2 and SEAS5 seasonal guidance. Planned work focuses on region
definitions, deterministic spatial aggregation, model evaluation, and
publication workflows. The running project record is in
[notes/overview.md](notes/overview.md).
