# Local CFSv2 site

## What changed

The project now has a working localhost forecast catalog. `refresh-forecasts`
downloads CPC's current CFSv2 E3 monthly 2 m temperature and precipitation
anomaly NetCDF files, derives the run identifier from source metadata, stores
the exact downloads under `data/raw/`, writes a per-run xarray Zarr dataset,
renders individual CONUS maps, and creates `data/rendered/catalog.json`.

`forecast-site` serves the generated static site only on `127.0.0.1` and selects
an available local port by default. Its
Forecasts tab has separate Temperature and Precipitation views with one route
per valid month. Its Sources tab gives CFSv2 and SEAS5 catalog-style product
profiles, including climatology, resolution, ensemble aggregation, and member
treatment.

The current CFSv2 CPC E3 endpoint provides published ensemble-mean anomalies,
so the local site correctly exposes anomaly maps only. It does not imply a
probability or spread product. The refresh also retrieves CPC's separate,
provider-published next-calendar-month below/near/above-normal probability
fields for temperature and precipitation. The probability map colours the most
likely category (red=above, blue=below, gray=near normal); it is available only
for that product's valid month. Member agreement remains visibly unavailable
until member-resolved fields are retrieved.

Every configured source now has a card in every map-grid view. The SEAS5 card
states that no map is installed and directs the user to its source details,
rather than silently disappearing. The CDS client is installed, but no local
CDS credential file is configured, so live ECMWF data has not been downloaded.

## Verification

The refresh completed against the live CPC endpoint for the E3 run initialized
2026-07-21 through 2026-07-30. It generated 12 artifacts: August 2026 through
January 2027 for both temperature and precipitation. The current CPC daily
probability product added two September 2026 artifacts. Ruff, ty, and six
pytest tests pass. The local HTTP server returned the site and catalog
successfully.
