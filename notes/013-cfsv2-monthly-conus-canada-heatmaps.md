# CFSv2 monthly CONUS and Canada anomaly maps

## Result

The latest available CFSv2 E3 ensemble window was initialized between 21 and
30 July 2026. The following maps show its ensemble-mean monthly anomalies for
August 2026 through January 2027 over CONUS and Canada.

![CFSv2 monthly 2 m temperature anomaly maps](plots/cfsv2-t2m-anomaly-20260721-30.png)

![CFSv2 monthly precipitation anomaly maps](plots/cfsv2-precipitation-anomaly-20260721-30.png)

## Data and method

The [CPC CFSv2 seasonal product](https://www.cpc.ncep.noaa.gov/products/CFSv2/CFSv2_body.html)
defines E3 as the latest 10-day ensemble and reports 40 members in each such
ensemble. It published the two latest-window NetCDF inputs on 31 July 2026:

* [2 m temperature monthly anomaly](https://www.cpc.ncep.noaa.gov/products/CFSv2/dataInd3/glbT2mMon.nc)
  (`degK`);
* [precipitation-rate monthly anomaly](https://www.cpc.ncep.noaa.gov/products/CFSv2/dataInd3/glbPrecMon.nc)
  (`mm/day`).

Both inputs contain six monthly calendar fields on a 0.9375-degree global grid,
with anomalies relative to the 1991-2020 CFSv2 model climatology. Differences
in kelvin equal differences in degrees Celsius, so the temperature legend uses
degrees Celsius. The maps crop the source grid to 20-75°N and 170-50°W, draw
national and first-level administrative boundaries, and use a common discrete
scale across all six months for each variable. Teal precipitation colours are
wetter-than-climatology; brown colours are drier-than-climatology.

The NetCDF products hold the published E3 ensemble mean, not the forty
individual member fields. Therefore these figures show the central forecast
signal and do not yet convey ensemble spread, probability, calibration, or
skill. They are a model product, not NOAA's official CPC probability outlook.

## Reproduction

[`scripts/plot_cfsv2_monthly_anomalies.py`](../scripts/plot_cfsv2_monthly_anomalies.py)
reads the two downloaded NetCDF inputs and writes the figures. Retrieve the
latest files from the two URLs above, then run:

```bash
uv run scripts/plot_cfsv2_monthly_anomalies.py \
  /path/to/glbT2mMon.nc /path/to/glbPrecMon.nc notes/plots
```
