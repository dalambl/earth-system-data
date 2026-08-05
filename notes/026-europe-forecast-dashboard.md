# Europe forecast dashboard

## Result

The local site now has separate North America and Europe navigation tabs. The
Europe map extent is 30–72°N and 30°W–60°E, covering Iceland, western Europe,
and eastern Europe in one Lambert conformal view. Map artifacts and seasonal CDS requests
are region-scoped, so European refreshes cannot overwrite the North American
catalogue or raw downloads.

## Data refresh

The current Europe refresh retains CFSv2 plus the July 2026 C3S postprocessed
seasonal runs for ECMWF SEAS5, Météo-France System 9, and DWD GCFS System 22.
Each seasonal source has six monthly leads, temperature and precipitation
anomalies, member probability, agreement, and 10 m mean-wind overlays. The
three Europe CDS raw responses are about 28 MB combined and each has a
source-specific request, manifest, and normalized Zarr store.

The Europe tab defaults to July 2026, the newest issue shared by all three
seasonal systems. The newer CFSv2-only August issue remains available from the
issue selector.

## Rendering validation

Visual inspection of a DWD Europe temperature-anomaly map confirmed the western
and eastern Europe extent and country boundaries. The initial model-climate
caption overflowed the frame; the renderer now uses a headless Agg backend,
wraps captions, and reserves a bottom caption margin. Re-rendering verified the
caption is fully visible.

The western boundary was expanded from 15°W to 30°W and the Europe retrievals
were repeated so Iceland is included in both the data values and map frame.
