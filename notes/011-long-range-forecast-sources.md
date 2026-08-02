# Long-range forecast source survey

## Scope

This first-pass inventory covers operational forecasts with at least a one-month
horizon. It separates public, decision-ready outlooks from the gridded ensemble
data needed to calculate hydrology and energy signals. The latter is the
preferred input to this project; outlook maps are useful as a published-product
reference and for communicating results.

## Comparison

| Provider / product | Update cadence | Horizon and spatial scope | History and verification | Programmatic access / format | Primary variables and important notes |
|---|---|---|---|---|---|
| [NOAA CPC outlooks](https://www.cpc.ncep.noaa.gov/products/predictions/long_range/index.php) | Monthly; 90-day outlooks near mid-month | CONUS, Alaska, Hawaii and territories; thirteen overlapping 3-month seasons | Archive, verification, and current GIS downloads are published | Static maps, text, GIS shapefiles/rasters; [ArcGIS REST](https://mapservices.weather.noaa.gov/vector/rest/services/outlooks/cpc_sea_precip_outlk/MapServer) services for seasonal temperature/precipitation layers | Probabilities of above/near/below-normal temperature and precipitation; related drought and ENSO products. This is an official human-produced outlook, rather than raw model output. |
| [NOAA NCEP CFSv2](https://www.ncei.noaa.gov/products/weather-climate-models/climate-forecast-system) | Four cycles daily (00/06/12/18 UTC) | Global, ~9 months; 0.5-degree output in several products | Operational archive from 2011; 1982-2011 reforecasts (full 9-month runs every 5 days) | HTTPS and THREDDS links; GRIB2; monthly means and hourly/6-hourly series | Coupled atmosphere, ocean, land; surface/radiative fluxes, pressure/isentropic levels, ocean, and low-resolution fields. Best NOAA raw-data starting point; substantial volume and no single ergonomic forecast API. |
| [ECMWF ENS extended range](https://www.ecmwf.int/en/forecasts/about-our-forecasts/sub-seasonal-range-forecasts) | Daily, 00 UTC | Global, 46 days, ~36 km | Reforecasts support calibration and skill assessment | ECMWF data services; charts and GRIB datasets | 101-member coupled ensemble; weekly anomaly products. This supplies the 1-to-6-week bridge. Access policy and service choice need confirming for an automated pipeline. |
| [ECMWF SEAS5 seasonal](https://confluence.ecmwf.int/spaces/FUG/pages/673551825/Section%2B10.1%2BOpen%2BAccess%2BCharts) | Monthly; quarterly extension | Global, 7 months monthly; 13 months every quarter | Reforecasts/model climate and graphical verification context | Open charts, GRIB, and [CDS API](https://cds.climate.copernicus.eu/datasets/seasonal-original-single-levels) | Ensemble anomaly/probability charts and raw daily/subdaily or monthly data; temperature, precipitation, MSLP, SST, wind, sea ice, pressure-level fields. |
| [Copernicus C3S seasonal multi-system](https://climate.copernicus.eu/seasonal-forecasts) | Monthly; ECMWF data normally the 6th, remaining systems/products the 10th | Global, six-month chart service; underlying contributor systems vary | Operational real-time forecasts plus common reforecasts, at least 1993-2016 for all contributors | CDS web and API; GRIB and NetCDF downloads; STAC catalogue | The unifying route for ECMWF, Met Office, DWD, Météo-France, CMCC, NCEP, JMA, ECCC, and BoM. More than 30 parameters are available at original, monthly-statistics, anomaly, and bias-corrected forms. Forecasts remain probabilistic and may have model/lead-dependent bias. |
| [UK Met Office GloSea6](https://www.metoffice.gov.uk/binaries/content/assets/metofficegovuk/pdf/business/data/met-office-data-products-and-services-brochure-july-2025.pdf) | Daily | Global, 7 months | Historical web products remain available across system upgrades; hindcast details vary by version | FTP, NetCDF-4 (data product; access/commercial terms must be checked) and C3S CDS API | Coupled atmosphere-land-ocean-sea-ice seasonal ensemble. Treat C3S as the initial automated route; Met Office upgraded to GloSea6 GC5.1 in March 2026. |
| [DWD GCFS2.2](https://www.dwd.de/climatepredictions-data) | Monthly; current data published on the 13th via C3S | Global and Europe; seasonal | 1990-2023 labelled as hindcasts in the DWD ESGF collection | C3S API or DWD ESGF WGET; standard climate data files (confirm per collection) | At least 2m temperature and total precipitation, with other surface and pressure-level variables. DWD offers ~5 km regional seasonal data separately through ESGF. |
| [JMA Seasonal EPS (CPS4)](https://www.data.jma.go.jp/wmc/products/model/outline/) | One-month forecast weekly; 3-month and warm/cold-season outlooks monthly | Japan regional products; 1 month, 3 months, and warm/cold season | Published explanations and product pages; C3S transition from CPS3 to CPS4 was underway in 2026 | Web maps/text; C3S API is the prospective global gridded route once CPS4 is integrated | Temperature, precipitation, sunshine and snowfall in regional probability categories; coupled seasonal EPS. Do not assume current C3S operational availability for CPS4 without checking release status. |
| [Australian BoM ACCESS-S long-range forecast](https://www.bom.gov.au/climate/ahead/about/) | Daily for 1-2 weeks; Thursday weekly for 1- and 3-month outlooks | Australia, weekly/fortnightly/monthly/3-month products; model runs up to 4 months | [Public outlook archive](https://www.bom.gov.au/climate/ahead/outlooks/archive.shtml); ACCESS-S2 hindcasts (1981-2018) available to researchers through NCI | Interactive maps/graphs; raw real-time data by request; C3S availability for multi-system data | Rainfall; daily maximum and minimum temperature; probabilities, percentiles and forecast distributions. 99-member ACCESS-S ensemble. Direct raw-data automation is less open than its web product. |

## Implications for this project

1. Start one adapter around C3S seasonal data. It gives comparable raw ensemble
   forecasts and reforecasts across nine centres, so source-specific evaluation
   is possible without first solving nine access protocols.
2. Add NOAA CFSv2 separately for daily freshness, a nine-month horizon, and
   richer flux/ocean output. Keep CPC outlooks as a separate *published signal*
   adapter, not a replacement for CFSv2.
3. Add ECMWF extended range to cover days 31-46; it is the only surveyed
   product that reliably closes the gap between daily numerical guidance and
   monthly/seasonal means.
4. Preserve `provider`, `system/version`, `initialization`, `valid_start`,
   `valid_end`, `member`, `lead`, `processing` (raw/anomaly/bias-corrected), and
   `retrieved_at` with every value. Forecast revision history cannot be
   reconstructed safely without those fields.

## Presentation paths

The research should remain a source-linked Markdown table in this notes file as
the auditable catalogue. From the same normalized source inventory we can add:

* a small static site for filtering by provider, horizon, variable, access, and
  update cadence;
* an interactive map/canvas for a selected region, showing lead-time bands,
  source coverage, anomalies, probabilities, and ensemble spread; and
* annotations attached to each map/chart/data point for run time, model version,
  source URL, variable definition, aggregation method, and a skill caveat.

Annotations are provenance and interpretation metadata rather than a primary
presentation on their own. A static catalogue plus a region-focused map is the
best initial combination.

## Sources checked

All links in the table are first-party product or data-service documentation.
The C3S data-page quality guidance establishes that the multi-system archive
contains global ensemble forecasts from nine systems, more than 30 parameters,
and common reforecasts from at least 1993-2016. ECMWF’s product documentation
states the daily 46-day extended-range and monthly/quarterly seasonal cadence.
Provider-specific rows retain the direct source rather than infer properties
from C3S alone.
