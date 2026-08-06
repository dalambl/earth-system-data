# August 2026 source availability

## Result

The dashboard catalogue contains CFSv2 E3 issue `2026-08` anomaly and
probability maps for both North America and Europe. Browser validation confirms
that the August issue is selectable and the North America temperature anomaly
map renders from the CPC E3 run initialized from 25 July through 3 August.

The August C3S postprocessed requests for ECMWF SEAS5, Météo-France System 9,
and DWD GCFS System 22 were submitted for both regions. CDS rejected every
request because the requested August 2026 combinations are not published yet.
No empty raw files, Zarr stores, or map artifacts were added.

## Dashboard behaviour

When a selected issue is newer than a source's latest available issue, an
unavailable card now says that the provider publication is awaited. This keeps
the available CFSv2 August map visible while accurately distinguishing an
unpublished C3S release from a local refresh failure.

## Publication workflow guard

The first public refresh after midnight UTC on 6 August tried the August C3S
postprocessed request and failed because that release remained unavailable.
The live C3S refresh now uses the common 10th-of-month release boundary already
used by the raw monthly-member archive. Until then it retains the previous
complete C3S issue, allowing a public update to publish current CFSv2 and the
last valid C3S maps without a failed CDS request.
