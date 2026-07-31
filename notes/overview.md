# Project overview

Earth System Data is an experimental application for ingesting NOAA, ECMWF,
and other numerical weather prediction products, aggregating forecasts to
target regions, and producing signals for hydrology and energy-demand work.

## Current status

**2026-07-31** — The repository is a uv-managed Python 3.13 project with a
geospatial and numerical-weather stack installed. The package and checks are
bootstrapped; source-specific ingestion and forecast models are next.

## Plan

- Define source adapters and a common forecast-run metadata contract.
- Add region definitions and deterministic spatial aggregation.
- Add reproducible model evaluation and forecast publication workflows.

## Notes index

| # | Topic | Summary |
|---|-------|---------|
| [009](009-weather-project-bootstrap.md) | Weather project bootstrap | Replaced the old investment-project metadata with a uv-managed weather-model package, baseline checks, and a small forecast-run contract. |
| [010](010-geospatial-stack.md) | Geospatial stack | Added vector, raster, NetCDF/GRIB, chunked-array, meteorological, regional-mask, and map-plotting dependencies, including the native ecCodes runtime for cfgrib. |
