# Active seasonal history

## What changed

`archive-seasonal-history` archives the active C3S seasonal sources: ECMWF
SEAS5, Météo-France System 9, and DWD GCFS System 22. It requests monthly
member fields for 2 m temperature, total precipitation, and 10 m u/v wind over
15–60°N and 150–45°W, retaining the exact CDS request and raw NetCDF response.
Each monthly initialization is normalized into a separate Zarr store under the
same source-specific directory convention as the live products.

The command defaults to January 2026 through the latest common C3S release
month, estimates its raw download from retained local samples, resumes only
unfinished monthly chunks, and writes a complete marker after the raw file,
manifest, and Zarr metadata all exist.

## CFSv2 boundary

The current CPC CFSv2 endpoint exposes only the latest aggregate anomaly and
next-month probability NetCDFs. Its month-history pages retain rendered maps,
but not equivalent gridded NetCDF fields. NOAA's NCEI operational monthly-mean
GRIB2 archive is now available through May 2026, but June and July 2026 have
not yet been published there. The existing CFSv2 adapter does not ingest the
NCEI GRIB2 archive, so it cannot retrospectively create the June or July
Xarray/Zarr runs from either configured source. The live CFSv2 refresh already
retains every new source response and Zarr store going forward.

## CFSv2 monthly retention cadence

CFSv2 E3 retention is limited to source windows whose final initialization is
the first day of a month. These are the requested monthly snapshots: each is
the CPC E3 aggregate over the preceding ten days, ending on that month start.
The separately published CPC probability file follows the same month-start
retention rule. Later daily updates are discarded from staging and do not
create raw files, Zarr stores, or dashboard artifacts.
