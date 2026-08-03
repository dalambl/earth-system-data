# ECMWF ENS and GloSea6 source setup

**Status:** access and delivery route required before adapter implementation
**Decision date:** 2026-08-02

## ECMWF ENS extended range

ECMWF now calls the extended-range product the **sub-seasonal range**. Request
an ECMWF **Real-Time Service Agreement** for the operational sub-seasonal
ensemble and its reforecasts. Request an **Archive/MARS Service Agreement** as
well if the project will backfill historical forecast runs. ECMWF's open-data
selection is not sufficient for the required full product set and archive.

The requirement submitted to ECMWF should specify:

- North America, 15–60°N and 150–45°W;
- 00 UTC forecasts through day 46, with weekly member means;
- 2 m temperature, total precipitation, and optional 850 hPa zonal and
  meridional wind;
- individual members, matching reforecasts/hindcasts, and model-climate or
  hindcast-statistics fields;
- API/delivery method, cadence, retention, grid, format, and attribution
  requirements.

Ask ECMWF to confirm the exact catalogue product IDs and fields. The current
documentation identifies weekly individual-member fields on single and pressure
levels as the relevant sub-seasonal products. Reforecasts normally supply a
20-year by 11-member context, and historical archive access needs the archive
agreement.

Sources:

- [ECMWF forecast ordering](https://www.ecmwf.int/en/forecasts/access-forecasts/ordering)
- [ECMWF hindcast access guide](https://confluence.ecmwf.int/spaces/DAC/pages/600769480/How%2Bcan%2BI%2Baccess%2BHindcast%2BData%2Bfrom%2BECMWF)
- [ECMWF sub-seasonal forecast guide](https://confluence.ecmwf.int/spaces/FUG/pages/673550377/Section%2B2A.1.2.2%2BSub-seasonal%2Brange%2Bforecasts)

## Met Office GloSea6

Use the Copernicus Climate Data Store (CDS) seasonal-original delivery if it
offers both the required GloSea6 operational members and matching hindcasts.
This is the preferred route because the application already has a CDS download
path. The account holder must accept the relevant dataset licence and verify
the current provider/system identifier and variable availability in the CDS
form or API before implementation.

If CDS cannot supply both real-time members and matched hindcasts, obtain an
authorized direct Met Office research or commercial delivery arrangement. Do
not target an undocumented endpoint. Request 2 m temperature, precipitation,
optional 850 hPa u/v wind, initialization dates, members, model/version
metadata, and the matching 1993–2016 hindcasts. GloSea6 documents that period
for its hindcasts and produces a 42-member weekly lagged ensemble from the most
recent three weeks.

Sources:

- [C3S seasonal-original single-level dataset](https://cds.climate.copernicus.eu/datasets/seasonal-original-single-levels?tab=documentation)
- [Met Office GloSea6 documentation](https://www.metoffice.gov.uk/research/climate/seasonal-to-decadal/gpc-outlooks/user-guide/global-seasonal-forecasting-system-glosea6)

## Project integration

Store supplied credentials only in protected runtime secrets. Do not put them
in Git, browser code, manifests, or this note. After either route is provisioned,
first retrieve a small North American sample; validate member counts, grids,
missing values, units, anomaly/climatology semantics, and probability
definitions against the existing CFSv2 and SEAS5 products. Only then add the
real-time adapter, retain the raw response and manifest, and begin the
resumable historical backfill.

## C3S historical archive implementation

The CDS route was verified with the January 2020 UK Met Office monthly-member
sample. Its raw NetCDF response is 18.4 MB for the 15–60°N / 150–45°W domain
and is retained with its exact CDS request, manifest, checksum, and a normalized
Zarr store. The archive command covers January 2020 through the latest released
month, selects the documented UK Met Office `system` value for each nominal
start month, and writes an atomic complete-run marker only after both raw and
Zarr artefacts exist.

For the 2026-08-02 archive run, the scope is 79 monthly runs through July 2026.
After the one completed sample, the measured raw-download estimate for the 78
remaining runs is 1.44 GB; normalized Zarr storage is additional. The command
is `uv run archive-glosea-history`; it resumes after interruption and skips only
verified-complete months. This archive contains monthly source fields, not
derived maps or probabilities. Rendering and climatology/threshold derivation
remain separate implementation work.
