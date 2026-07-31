# Geospatial stack

## What changed

The uv environment now includes the common foundations for geospatial weather
work: GeoPandas, Shapely, PyProj, and Pyogrio for vector data; Rasterio and
rioxarray for rasters; NetCDF4 and cfgrib for NWP formats; Dask and Zarr for
larger-than-memory datasets; MetPy and regionmask for meteorological and
regional analysis; and Cartopy/Matplotlib for map diagnostics.

`cfgrib` requires the native ecCodes library. `eccodeslib` and its `eckitlib`
dependency provide that runtime through uv, so imports work without a system
package-manager install.

## Verification

`uv sync` completed successfully and imports for every geospatial/NWP package,
including cfgrib and ecCodes, were verified under Python 3.13.12.
