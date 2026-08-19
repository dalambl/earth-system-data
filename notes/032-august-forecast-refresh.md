# August 2026 forecast refresh

## Result

Downloaded the August 2026 C3S postprocessed member products for ECMWF SEAS5,
Météo-France System 9, and DWD GCFS System 22 across North America and Europe.
The refreshed catalogue contains 316 artifacts. The three C3S providers each
have two regions, two variables, four anomaly-derived views, and six valid
months (September 2026 through February 2027); the retained CFSv2 anomaly and
probability maps are also available for both regions.

Every catalogue path resolves to a non-empty map file. Visual review of
North America anomaly and agreement maps and Europe probability and wind maps
confirmed their region extents, source/lead labels, legends, and rendered data.

## Cache compatibility

The prior local `catalog.json` used the pre-issue-month schema, so its missing
fields prevented a post-update refresh from writing the new catalogue after
maps had rendered. Catalog loading now treats a schema-incompatible local
catalogue as a disposable cache and rebuilds it from the current refresh.

CFSv2 now falls back to its newest retained run when CPC's latest rolling
window is between the monthly retention boundaries, keeping its maps visible
alongside the new C3S issue.
