import json
from datetime import UTC, datetime
from types import SimpleNamespace

import numpy as np
import pytest
import xarray as xr

from climate_outlook import cfsv2, seas5
from climate_outlook.catalog import catalog_path, load_catalog, write_catalog
from climate_outlook.cfsv2 import _probability, _run_id
from climate_outlook.composite import combine_mean_anomalies
from climate_outlook.models import ForecastRegion, ForecastVariable, ForecastView, MapArtifact
from climate_outlook.provenance import write_run_manifest
from climate_outlook.publish import prepare_public_site, validate_public_site
from climate_outlook.regions import EUROPE, region_for
from climate_outlook.seas5 import (
    DWD_SOURCE,
    METEO_FRANCE_SOURCE,
    _dominant_member_probability,
    _latest_initialization,
    _member_agreement,
    _member_anomalies,
    _wind_members,
)
from climate_outlook.seas5 import (
    _run_id as _seasonal_run_id,
)
from climate_outlook.site import build_site


def test_cfsv2_run_id_uses_latest_ensemble_window() -> None:
    assert _run_id("Jul. 21-30 2026") == "cfsv2-e3-20260721-20260730"
    assert _run_id("20260721 - 20260730") == "cfsv2-e3-20260721-20260730"


def test_cfsv2_refresh_command_keeps_existing_maps_and_updates_both_regions(
    tmp_path, monkeypatch
) -> None:
    existing = MapArtifact(
        source_id="ecmwf-seas5",
        variable=ForecastVariable.TEMPERATURE,
        view=ForecastView.FORECAST,
        issue_month="2026-08",
        valid_month="2026-09",
        path="maps/temperature/forecast/2026-08/2026-09/ecmwf-seas5.png",
        run_id="ecmwf-seas5-202608",
        initialization="2026-08-01",
        climatology="Not applicable: absolute forecast values",
        member_treatment="Arithmetic mean of retained members",
    )
    current_cfsv2 = MapArtifact(
        source_id="cfsv2-e3",
        variable=ForecastVariable.TEMPERATURE,
        view=ForecastView.ANOMALY,
        issue_month="2026-08",
        valid_month="2026-09",
        path="maps/temperature/anomaly/2026-08/2026-09/cfsv2-e3.png",
        run_id="cfsv2-e3-20260810-20260819",
        initialization="20260810 - 20260819",
        climatology="1991-2020",
        member_treatment="CPC-published 40-member E3 ensemble mean",
    )
    write_catalog(tmp_path, [existing])
    refreshed_regions = []

    def fake_refresh(data_dir, region):
        assert data_dir == tmp_path
        refreshed_regions.append(region.id)
        path = current_cfsv2.path
        if region.id is ForecastRegion.EUROPE:
            path = f"maps/europe/{path.removeprefix('maps/')}"
        return [current_cfsv2.model_copy(update={"region": region.id, "path": path})]

    monkeypatch.setattr(cfsv2, "parse_args", lambda: SimpleNamespace(data_dir=tmp_path))
    monkeypatch.setattr(cfsv2, "refresh", fake_refresh)

    cfsv2.main()

    catalog = load_catalog(tmp_path)
    assert refreshed_regions == [ForecastRegion.NORTH_AMERICA, ForecastRegion.EUROPE]
    assert {(artifact.source_id, artifact.region) for artifact in catalog.artifacts} == {
        ("ecmwf-seas5", ForecastRegion.NORTH_AMERICA),
        ("cfsv2-e3", ForecastRegion.NORTH_AMERICA),
        ("cfsv2-e3", ForecastRegion.EUROPE),
    }


def test_cfsv2_refresh_command_rebuilds_matching_ecmwf_composites(tmp_path, monkeypatch) -> None:
    cfsv2_anomaly = MapArtifact(
        source_id="cfsv2-e3",
        variable=ForecastVariable.TEMPERATURE,
        view=ForecastView.ANOMALY,
        issue_month="2026-08",
        valid_month="2026-09",
        path="maps/temperature/anomaly/2026-08/2026-09/cfsv2-e3.png",
        run_id="cfsv2-e3-20260810-20260819",
        initialization="20260810 - 20260819",
        climatology="1991-2020",
        member_treatment="CPC-published 40-member E3 ensemble mean",
    )
    ecmwf_anomaly = cfsv2_anomaly.model_copy(
        update={
            "source_id": "ecmwf-seas5",
            "path": "maps/temperature/anomaly/2026-08/2026-09/ecmwf-seas5.png",
            "run_id": "ecmwf-seas5-202608",
            "initialization": "2026-08-01",
        }
    )
    write_catalog(tmp_path, [ecmwf_anomaly])
    (tmp_path / "normalized" / "ecmwf-seas5" / "ecmwf-seas5-202608.zarr").mkdir(parents=True)
    composite_inputs = []

    def fake_refresh(_, region):
        return [cfsv2_anomaly.model_copy(update={"region": region.id})]

    def fake_composites(_, artifacts):
        composite_inputs.extend(artifacts)
        return []

    monkeypatch.setattr(cfsv2, "parse_args", lambda: SimpleNamespace(data_dir=tmp_path))
    monkeypatch.setattr(cfsv2, "refresh", fake_refresh)
    monkeypatch.setattr(cfsv2, "build_mean_anomaly_composites", fake_composites)

    cfsv2.main()

    assert [artifact.source_id for artifact in composite_inputs] == [
        "ecmwf-seas5",
        "cfsv2-e3",
        "cfsv2-e3",
    ]


def test_ecmwf_refresh_command_updates_both_regions_and_keeps_existing_maps(
    tmp_path, monkeypatch
) -> None:
    existing = MapArtifact(
        source_id="cfsv2-e3",
        variable=ForecastVariable.TEMPERATURE,
        view=ForecastView.ANOMALY,
        issue_month="2026-08",
        valid_month="2026-09",
        path="maps/temperature/anomaly/2026-08/2026-09/cfsv2-e3.png",
        run_id="cfsv2-e3-20260810-20260819",
        initialization="20260810 - 20260819",
        climatology="1991-2020",
        member_treatment="CPC-published 40-member E3 ensemble mean",
    )
    refreshed = existing.model_copy(
        update={
            "source_id": "ecmwf-seas5",
            "run_id": "ecmwf-seas5-202608",
            "initialization": "2026-08-01",
            "path": "maps/temperature/anomaly/2026-08/2026-09/ecmwf-seas5.png",
        }
    )
    write_catalog(tmp_path, [existing])
    refreshed_regions = []

    def fake_refresh(data_dir, source=seas5.SEAS5_SOURCE, region=ForecastRegion.NORTH_AMERICA):
        assert data_dir == tmp_path
        assert source is seas5.SEAS5_SOURCE
        refreshed_regions.append(region.id)
        path = refreshed.path
        if region.id is ForecastRegion.EUROPE:
            path = f"maps/europe/{path.removeprefix('maps/')}"
        return [refreshed.model_copy(update={"region": region.id, "path": path})]

    monkeypatch.setattr(seas5, "parse_args", lambda: SimpleNamespace(data_dir=tmp_path))
    monkeypatch.setattr(seas5, "refresh", fake_refresh)

    seas5.main()

    catalog = load_catalog(tmp_path)
    assert refreshed_regions == [ForecastRegion.NORTH_AMERICA, ForecastRegion.EUROPE]
    assert {(artifact.source_id, artifact.region) for artifact in catalog.artifacts} == {
        ("cfsv2-e3", ForecastRegion.NORTH_AMERICA),
        ("ecmwf-seas5", ForecastRegion.NORTH_AMERICA),
        ("ecmwf-seas5", ForecastRegion.EUROPE),
    }


def test_probability_uses_the_most_likely_cpc_category(tmp_path) -> None:
    values = np.array([[[[[70.0, 20.0, 10.0]]]]])
    dataset = xr.Dataset(
        {
            "proba": (("ens", "time", "lev", "lat", "lon"), values),
            "probb": (("ens", "time", "lev", "lat", "lon"), np.array([[[[[20.0, 80.0, 10.0]]]]])),
            "probn": (("ens", "time", "lev", "lat", "lon"), np.array([[[[[10.0, 0.0, 90.0]]]]])),
        },
        coords={
            "ens": [1],
            "time": ["2026-08-01"],
            "lev": [1],
            "lat": [40],
            "lon": [250, 251, 252],
        },
    )
    dataset.proba.attrs = {"initial_time": "20260731", "climatoloy_period": "19912020"}
    path = tmp_path / "probability.nc"
    dataset.to_netcdf(path)

    probability, initialization, climatology = _probability(path, ForecastVariable.TEMPERATURE)

    assert probability.values.tolist() == [[[70.0, -80.0, 0.0]]]
    assert initialization == "20260731"
    assert climatology == "19912020"


def test_seas5_member_anomalies_use_cds_model_climate_and_units(tmp_path) -> None:
    dataset = xr.Dataset(
        {
            "t2a": (
                ("number", "forecast_reference_time", "forecastMonth", "latitude", "longitude"),
                np.array([[[[[1.0]]]], [[[[3.0]]]]]),
            ),
            "tpara": (
                ("number", "forecast_reference_time", "forecastMonth", "latitude", "longitude"),
                np.array([[[[[1e-6]]]], [[[[2e-6]]]]]),
            ),
            "u10a": (
                ("number", "forecast_reference_time", "forecastMonth", "latitude", "longitude"),
                np.array([[[[[1.0]]]], [[[[3.0]]]]]),
            ),
            "v10a": (
                ("number", "forecast_reference_time", "forecastMonth", "latitude", "longitude"),
                np.array([[[[[2.0]]]], [[[[4.0]]]]]),
            ),
        },
        coords={
            "number": [0, 1],
            "forecast_reference_time": ["2026-07-01"],
            "forecastMonth": [1],
            "latitude": [40],
            "longitude": [-100],
        },
    )
    path = tmp_path / "members.nc"
    dataset.to_netcdf(path)

    members, initialization = _member_anomalies(path)

    temperature = members[ForecastVariable.TEMPERATURE]
    precipitation = members[ForecastVariable.PRECIPITATION]
    assert initialization == "2026-07-01"
    assert temperature.valid_month.dt.strftime("%Y-%m").item() == "2026-08"
    assert temperature.values.tolist() == [[[[1.0]]], [[[3.0]]]]
    np.testing.assert_allclose(precipitation.values, [[[[86.4]]], [[[172.8]]]])
    assert _dominant_member_probability(temperature).values.item() == 100
    assert _member_agreement(temperature).values.item() == 100

    u, v = _wind_members(path)
    assert u.attrs["units"] == "m/s"
    assert v.attrs["units"] == "m/s"
    assert u.values.tolist() == [[[[1.0]]], [[[3.0]]]]
    assert v.values.tolist() == [[[[2.0]]], [[[4.0]]]]


def test_seas5_uses_previous_month_before_the_common_c3s_release_day() -> None:
    assert _latest_initialization(datetime(2026, 8, 2, tzinfo=UTC)).strftime("%Y-%m") == "2026-07"
    assert _latest_initialization(datetime(2026, 8, 9, tzinfo=UTC)).strftime("%Y-%m") == "2026-07"
    assert _latest_initialization(datetime(2026, 8, 10, tzinfo=UTC)).strftime("%Y-%m") == "2026-08"


def test_multisystem_runs_use_source_specific_ids() -> None:
    initialization = datetime(2026, 7, 1, tzinfo=UTC)

    assert _seasonal_run_id(initialization, METEO_FRANCE_SOURCE) == "meteo-france-system9-202607"
    assert _seasonal_run_id(initialization, DWD_SOURCE) == "dwd-gcfs-system22-202607"
    assert (
        _seasonal_run_id(initialization, METEO_FRANCE_SOURCE, EUROPE)
        == "meteo-france-system9-202607-europe"
    )
    assert region_for(ForecastRegion.EUROPE).cds_area == [72, -30, 30, 60]


def test_catalog_persists_map_artifacts_and_source_profiles(tmp_path) -> None:
    artifact = MapArtifact(
        source_id="cfsv2-e3",
        variable=ForecastVariable.TEMPERATURE,
        view=ForecastView.ANOMALY,
        issue_month="2026-07",
        valid_month="2026-08",
        path="maps/temperature/anomaly/2026-07/2026-08/cfsv2-e3.png",
        run_id="cfsv2-e3-20260721-20260730",
        initialization="Jul. 21-30 2026",
        climatology="1991-2020",
        member_treatment="CPC-published 40-member E3 ensemble mean",
    )

    catalog = write_catalog(tmp_path, [artifact])

    assert catalog.generated_at.tzinfo is UTC
    assert [source.id for source in catalog.sources] == [
        "cfsv2-e3",
        "ecmwf-seas5",
        "meteo-france-system9",
        "dwd-gcfs-system22",
        "met-office-glosea6",
        "multi-source-experimental",
    ]
    assert all(source.mean_anomaly for source in catalog.sources)
    assert all(source.probability for source in catalog.sources)
    assert all(source.agreement for source in catalog.sources)
    assert all(source.wind for source in catalog.sources)
    assert all(source.climatology_definition for source in catalog.sources)
    assert catalog.artifacts[0].region is ForecastRegion.NORTH_AMERICA
    assert load_catalog(tmp_path).artifacts == [artifact]


def test_catalog_ignores_artifacts_from_an_incompatible_schema(tmp_path) -> None:
    catalog_path(tmp_path).parent.mkdir(parents=True)
    catalog_path(tmp_path).write_text(
        '{"generated_at": "2026-08-01T00:00:00Z", "sources": [], "artifacts": []}'
    )

    assert load_catalog(tmp_path).artifacts == []


def test_run_manifest_records_request_and_file_checksum(tmp_path) -> None:
    raw = tmp_path / "raw.nc"
    raw.write_bytes(b"forecast")

    write_run_manifest(
        tmp_path,
        source_id="example",
        run_id="example-202607",
        initialization="2026-07-01",
        climatology="example model climate",
        request={"url": "https://example.test/forecast.nc"},
    )

    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["request"]["url"] == "https://example.test/forecast.nc"
    assert manifest["files"] == [
        {
            "path": "raw.nc",
            "bytes": 8,
            "sha256": "59f0db478528b4c446cfaf3d5b8a358dc500a6d97b29a215ee8c216a2f7174e2",
        }
    ]


def test_composite_regrids_and_equally_weights_anomalies() -> None:
    target = xr.DataArray(
        [[1.0, 3.0]],
        coords={"latitude": [40], "longitude": [-100, -99]},
        dims=("latitude", "longitude"),
    )
    other = xr.DataArray(
        [[3.0, 5.0]],
        coords={"latitude": [40], "longitude": [-100, -99]},
        dims=("latitude", "longitude"),
    )

    composite = combine_mean_anomalies({"first": target, "second": other})

    np.testing.assert_allclose(composite.values, [[2.0, 4.0]])
    assert composite.attrs["composite_method"] == (
        "experimental equal-weight mean of source-native anomalies"
    )


def test_site_builds_without_a_refresh(tmp_path) -> None:
    output = build_site(tmp_path)

    assert (output / "catalog.json").exists()
    assert (output / "index.html").exists()
    assert (output / "app.js").exists()
    assert (output / "style.css").exists()


def test_public_site_contains_only_catalogued_artifacts(tmp_path) -> None:
    artifact = MapArtifact(
        source_id="cfsv2-e3",
        variable=ForecastVariable.TEMPERATURE,
        view=ForecastView.ANOMALY,
        issue_month="2026-07",
        valid_month="2026-08",
        path="maps/temperature/anomaly/2026-07/2026-08/cfsv2-e3.png",
        run_id="cfsv2-e3-20260721-20260730",
        initialization="Jul. 21-30 2026",
        climatology="1991-2020",
        member_treatment="CPC-published 40-member E3 ensemble mean",
    )
    write_catalog(tmp_path, [artifact])
    rendered = build_site(tmp_path)
    map_path = rendered / artifact.path
    map_path.parent.mkdir(parents=True, exist_ok=True)
    map_path.write_bytes(b"map")

    output = prepare_public_site(tmp_path, tmp_path / "public")

    assert (output / artifact.path).read_bytes() == b"map"
    assert (output / "_headers").exists()


def test_public_site_discards_stale_files_and_rejects_unexpected_files(tmp_path) -> None:
    artifact = MapArtifact(
        source_id="cfsv2-e3",
        variable=ForecastVariable.TEMPERATURE,
        view=ForecastView.ANOMALY,
        issue_month="2026-07",
        valid_month="2026-08",
        path="maps/temperature/anomaly/2026-07/2026-08/cfsv2-e3.png",
        run_id="cfsv2-e3-20260721-20260730",
        initialization="Jul. 21-30 2026",
        climatology="1991-2020",
        member_treatment="CPC-published 40-member E3 ensemble mean",
    )
    write_catalog(tmp_path, [artifact])
    rendered = build_site(tmp_path)
    map_path = rendered / artifact.path
    map_path.parent.mkdir(parents=True, exist_ok=True)
    map_path.write_bytes(b"map")
    stale = tmp_path / "public" / "raw" / "provider-download.nc"
    stale.parent.mkdir(parents=True)
    stale.write_bytes(b"private")

    output = prepare_public_site(tmp_path, tmp_path / "public")

    assert not stale.exists()
    unexpected = output / "unexpected.txt"
    unexpected.write_text("not catalogued")
    with pytest.raises(ValueError, match="does not exactly match"):
        validate_public_site(output)
