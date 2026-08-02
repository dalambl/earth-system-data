# Earth System Data

Research tooling for ingesting NOAA, ECMWF, and other numerical weather
prediction products, aggregating forecasts to target regions, and publishing
signals for hydrology and energy-demand analysis.

This is an experimental application, not a library. The package is intentionally
small while the data and model interfaces are being established.

## Setup

Install [uv](https://docs.astral.sh/uv/), then create the environment and install
the locked dependencies:

```bash
uv sync
```

Run the checks:

```bash
uv run ruff format --check
uv run ruff check
uv run ty check
uv run pytest
```

Run the package entrypoint:

```bash
uv run weather-models
```

Pull requests and pushes to `main` run the same checks in GitHub Actions via
`.github/workflows/ci.yml`: locked dependency installation, formatting, lint,
type checking, tests, and geospatial/NWP import smoke tests.

Add a runtime or development dependency with `uv add` or `uv add --dev`.

## Local forecast site

Refresh the latest local CFSv2 artifacts, then serve the browser site on your
machine:

```bash
uv run refresh-forecasts
uv run forecast-site
```

Open the localhost URL printed by `forecast-site`. It automatically chooses an
available port; use `uv run forecast-site --port 8765` to choose one yourself.
The refresh downloads the latest CPC CFSv2 E3 monthly anomaly fields into
Git-ignored `data/`, writes a per-run Zarr store, and creates static CONUS maps.
With local CDS credentials in `~/.cdsapirc`, the same refresh also retrieves the
latest ECMWF SEAS5 postprocessed member anomalies. It renders anomaly maps plus
member probabilities and agreement relative to ECMWF's native model climate.

## Installed data stack

- Vector data and coordinate systems: GeoPandas, Shapely, PyProj, and Pyogrio
- Raster data: Rasterio and rioxarray
- Weather formats: xarray, NetCDF4, cfgrib, and the bundled ecCodes runtime
- Seasonal data access: CDS API client (`cdsapi`)
- Large datasets: Dask arrays and Zarr
- Meteorological and regional analysis: MetPy and regionmask
- Map diagnostics: Cartopy and Matplotlib

## Layout

- `src/earth_system_data/`: installable package and model code
- `tests/`: automated tests
- `notes/`: experiment and design notes
- `data/`: local source data (ignored by Git)
