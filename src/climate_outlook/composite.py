from __future__ import annotations

import json
from pathlib import Path

import xarray as xr

from climate_outlook.models import ForecastRegion, ForecastVariable, ForecastView, MapArtifact
from climate_outlook.render import RenderMetadata, render_anomaly

SOURCE_ID = "multi-source-experimental"
NORMALIZED_DIRECTORIES = {"cfsv2-e3": "cfsv2", "ecmwf-seas5": "ecmwf-seas5"}


def combine_mean_anomalies(values: dict[str, xr.DataArray]) -> xr.DataArray:
    assert len(values) >= 2, "A composite needs at least two source anomalies"
    source_id, target = next(iter(values.items()))
    aligned = {source_id: target}
    for other_id, other_values in values.items():
        if other_id != source_id:
            if other_values.latitude.identical(
                target.latitude
            ) and other_values.longitude.identical(target.longitude):
                aligned[other_id] = other_values
            else:
                aligned[other_id] = other_values.interp_like(target)
    result = xr.concat(list(aligned.values()), dim="source").mean("source", keep_attrs=True)
    result.attrs = {
        **target.attrs,
        "composite_method": "experimental equal-weight mean of source-native anomalies",
    }
    return result


def _anomaly_values(data_dir: Path, artifact: MapArtifact) -> xr.DataArray:
    normalized = (
        data_dir
        / "normalized"
        / NORMALIZED_DIRECTORIES[artifact.source_id]
        / f"{artifact.run_id}.zarr"
    )
    with xr.open_zarr(normalized) as dataset:
        names = [
            f"{artifact.variable.value}_anomaly",
            f"{artifact.variable.value}_anomaly_members",
            artifact.variable.value,
        ]
        name = next(name for name in names if name in dataset)
        values = dataset[name]
        if "number" in values.dims:
            values = values.mean("number")
        month = values.sel(valid_month=artifact.valid_month).squeeze().load()
    return month


def _write_receipt(path: Path, artifacts: list[MapArtifact]) -> None:
    receipt = {
        "method": "experimental equal-weight mean of source-native anomalies",
        "sources": [
            {
                "source_id": artifact.source_id,
                "run_id": artifact.run_id,
                "issue_month": artifact.issue_month,
                "valid_month": artifact.valid_month,
                "weight": 1 / len(artifacts),
                "climatology": artifact.climatology,
            }
            for artifact in artifacts
        ],
        "excluded_views": {
            "probability": "No compatible calibrated or tercile probability inputs are installed.",
            "agreement": "No compatible member-resolved inputs are installed for multiple sources.",
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(receipt, indent=2) + "\n")


def build_mean_anomaly_composites(
    data_dir: Path, artifacts: list[MapArtifact]
) -> list[MapArtifact]:
    groups: dict[tuple[ForecastRegion, ForecastVariable, str, str], list[MapArtifact]] = {}
    for artifact in artifacts:
        if artifact.view is ForecastView.ANOMALY and artifact.source_id in {
            "cfsv2-e3",
            "ecmwf-seas5",
        }:
            groups.setdefault(
                (artifact.region, artifact.variable, artifact.issue_month, artifact.valid_month), []
            ).append(artifact)

    composites: list[MapArtifact] = []
    for (region, variable, issue_month, valid_month), members in groups.items():
        if len(members) < 2:
            continue
        composite = combine_mean_anomalies(
            {artifact.source_id: _anomaly_values(data_dir, artifact) for artifact in members}
        )
        relative_path = (
            Path("maps")
            / (Path() if region is ForecastRegion.NORTH_AMERICA else Path(region.value))
            / variable.value
            / ForecastView.ANOMALY.value
            / issue_month
            / valid_month
            / f"{SOURCE_ID}.png"
        )
        render_anomaly(
            composite,
            variable,
            data_dir / "rendered" / relative_path,
            RenderMetadata(
                source_name="Experimental multi-source blend",
                initialization=issue_month,
                climatology="Source-native model climates; see composite receipt",
                region=region,
            ),
        )
        _write_receipt(
            data_dir
            / "rendered"
            / "composites"
            / (Path() if region is ForecastRegion.NORTH_AMERICA else Path(region.value))
            / variable.value
            / issue_month
            / f"{valid_month}.json",
            members,
        )
        composites.append(
            MapArtifact(
                source_id=SOURCE_ID,
                region=region,
                variable=variable,
                view=ForecastView.ANOMALY,
                issue_month=issue_month,
                valid_month=valid_month,
                path=relative_path.as_posix(),
                run_id=f"{SOURCE_ID}-{issue_month}",
                initialization=issue_month,
                climatology="Source-native model climates; see composite receipt",
                member_treatment=(
                    "Experimental equal-weight mean of source-native anomalies; source weights "
                    "and exclusions are recorded in the composite receipt"
                ),
            )
        )
    return composites
