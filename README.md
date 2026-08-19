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
