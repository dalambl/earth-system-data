# Climate Outlook

Seasonal forecast maps for North America and Europe, designed for quick
comparison of temperature and precipitation guidance.

[![ECMWF SEAS5 September 2026 temperature-anomaly forecast for North America](https://climateoutlook.lambl.net/maps/temperature/anomaly/2026-08/2026-09/ecmwf-seas5.png)](https://climateoutlook.lambl.net/?tab=forecasts&region=north-america&variable=temperature&issue=2026-08&month=2026-09&view=anomaly)

**[View the live forecast site](https://climateoutlook.lambl.net/)**

## Forecast sources

- **NOAA CFSv2** — temperature and precipitation anomalies, plus CPC's
  next-month probability outlook.
- **ECMWF SEAS5**, **Météo-France System 9**, and **DWD GCFS System 22** —
  Copernicus C3S seasonal ensemble forecasts, including member-derived
  anomaly, probability, and agreement views.
- **UK Met Office GloSea6** — retained member-mean forecasts where available.

Anomalies are measured against each provider's model climatology, not observed
weather normals. Forecast issue and valid months are shown separately.

## Run locally

```bash
uv sync
uv run refresh-forecasts
uv run forecast-site
```

CFSv2 downloads automatically. C3S sources additionally need accepted CDS
terms and credentials in `~/.cdsapirc`. Generated data stays in the
Git-ignored `data/` directory.

## Update the private forecast archive

The production site deployment does not download forecast data. It restores
only retained rendered maps from private R2, packages them, and deploys only
the public bundle. To refresh provider data and update the full archive, run
this locally with `R2_ARCHIVE_ENDPOINT_URL`, `R2_ARCHIVE_ACCESS_KEY_ID`,
`R2_ARCHIVE_SECRET_ACCESS_KEY`, and `R2_ARCHIVE_BUCKET` configured:

```bash
uv run sync-forecast-archive pull
uv run archive-seasonal-history --start 2026-01
uv run archive-seasonal-anomalies --start 2026-01
uv run refresh-forecasts
uv run sync-forecast-archive push
```

The private bucket stores `data/raw`, `data/normalized`, `data/state`, and
`data/rendered`. `data/public` is deliberately excluded: it is rebuilt during
each deployment and is the only data published to the website.
