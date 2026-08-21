# Met Office and composite publication recovery

## Result

The public catalogue had no Met Office GloSea6 or experimental multi-source
artifacts. GloSea6's latest monthly members had not been rendered into the
archive-backed publication input, while the composite only had retained ECMWF
map metadata: its matching normalized August Zarr was absent from the private
archive. The composite renderer therefore could not read the ECMWF anomaly
field.

The deployment now retrieves and renders the current GloSea6 members, then
retrieves the current ECMWF SEAS5 postprocessed anomaly members for North
America and Europe before refreshing CFSv2 and building the composite. CFSv2
only passes ECMWF records with a normalized Zarr to the composite, so a
map-only archive restore cannot fail the entire publication.

The 21 August publication completed successfully. Its public catalogue has 12
August GloSea6 North America mean-forecast maps and 24 August experimental
mean-anomaly maps across North America and Europe. The dashboard continues to
show a forecast card only when that source has a map for the selected issue,
variable, valid month, and region.
