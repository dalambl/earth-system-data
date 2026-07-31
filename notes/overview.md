# Project overview

Earth System Data is an experimental application for ingesting NOAA, ECMWF,
and other numerical weather prediction products, aggregating forecasts to
target regions, and producing signals for hydrology and energy-demand work.

## Current status

**2026-07-31** — The repository is a uv-managed Python 3.13 project with a
geospatial and numerical-weather stack installed. GitHub Actions now runs
locked dependency, formatting, lint, type, test, and import smoke checks on
pull requests and pushes to `main`. A first long-range source survey
identifies C3S seasonal forecasts as the common raw-data route, with NOAA
CFSv2 and ECMWF extended-range as priority complementary feeds. The latest
CFSv2 E3 ensemble has been rendered as monthly temperature and precipitation
anomaly maps for CONUS and Canada.

## Plan

- Define source adapters and a common forecast-run metadata contract, beginning
  with C3S seasonal, NOAA CFSv2, and ECMWF extended range.
- Add region definitions and deterministic spatial aggregation.
- Add reproducible model evaluation and forecast publication workflows.

## Notes index

| # | Topic | Summary |
|---|-------|---------|
| [009](009-weather-project-bootstrap.md) | Weather project bootstrap | Replaced the old investment-project metadata with a uv-managed weather-model package, baseline checks, and a small forecast-run contract. |
| [010](010-geospatial-stack.md) | Geospatial stack | Added vector, raster, NetCDF/GRIB, chunked-array, meteorological, regional-mask, and map-plotting dependencies, including the native ecCodes runtime for cfgrib. |
| [011](011-long-range-forecast-sources.md) | Long-range forecast sources | Compared NOAA, ECMWF, C3S, Met Office, DWD, JMA, and BoM products at one-month-plus horizons; identified data access, history, formats, variables, and initial adapter priorities. |
| [012](012-ci.md) | Continuous integration | Added a locked uv/GitHub Actions workflow for formatting, linting, type checking, tests, and geospatial/NWP import smoke tests. |
| [013](013-cfsv2-monthly-conus-canada-heatmaps.md) | CFSv2 monthly anomaly maps | Downloaded the latest CFSv2 E3 ensemble-mean fields and rendered separate monthly CONUS/Canada 2 m temperature and precipitation anomaly heatmaps. |
