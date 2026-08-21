from __future__ import annotations

from io import BytesIO
from pathlib import Path

from botocore.exceptions import ClientError

from climate_outlook.archive_sync import ARCHIVE_PREFIX, pull, push


class Paginator:
    def __init__(self, objects: dict[str, tuple[bytes, dict[str, str]]]) -> None:
        self.objects = objects

    def paginate(self, **kwargs: object):
        prefix = str(kwargs["Prefix"])
        yield {"Contents": [{"Key": key} for key in self.objects if key.startswith(prefix)]}


class FakeS3:
    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, dict[str, str]]] = {}

    def get_paginator(self, _: str) -> Paginator:
        return Paginator(self.objects)

    def get_object(self, **kwargs: object) -> dict[str, object]:
        content, _ = self.objects[str(kwargs["Key"])]
        return {"Body": BytesIO(content)}

    def head_object(self, **kwargs: object) -> dict[str, object]:
        key = str(kwargs["Key"])
        if key not in self.objects:
            raise ClientError({"Error": {"Code": "404"}}, "HeadObject")
        _, metadata = self.objects[key]
        return {"Metadata": metadata}

    def put_object(self, **kwargs: object) -> dict[str, object]:
        body = kwargs["Body"]
        self.objects[str(kwargs["Key"])] = (body.read(), dict(kwargs["Metadata"]))
        return {}


def test_push_excludes_the_public_bundle_and_skips_unchanged_files(tmp_path) -> None:
    (tmp_path / "raw" / "source").mkdir(parents=True)
    (tmp_path / "raw" / "source" / "input.nc").write_bytes(b"raw")
    (tmp_path / "public").mkdir()
    (tmp_path / "public" / "map.png").write_bytes(b"public")
    client = FakeS3()

    assert push(tmp_path, client, "archive") == 1
    assert list(client.objects) == [f"{ARCHIVE_PREFIX}/raw/source/input.nc"]
    assert push(tmp_path, client, "archive") == 0


def test_pull_restores_verified_private_archive_files(tmp_path) -> None:
    source = tmp_path / "source.nc"
    source.write_bytes(b"forecast")
    client = FakeS3()
    push_source = tmp_path / "push"
    (push_source / "normalized" / "source.zarr").mkdir(parents=True)
    target = push_source / "normalized" / "source.zarr" / "zarr.json"
    target.write_bytes(source.read_bytes())
    push(push_source, client, "archive")

    assert pull(tmp_path / "pull", client, "archive") == 1
    assert (
        tmp_path / "pull" / "normalized" / "source.zarr" / "zarr.json"
    ).read_bytes() == b"forecast"


def test_pull_can_restore_only_rendered_maps(tmp_path) -> None:
    client = FakeS3()
    source = tmp_path / "source"
    (source / "normalized" / "forecast.zarr").mkdir(parents=True)
    (source / "normalized" / "forecast.zarr" / "zarr.json").write_text("zarr")
    (source / "rendered" / "maps").mkdir(parents=True)
    (source / "rendered" / "maps" / "forecast.png").write_bytes(b"map")
    push(source, client, "archive")

    destination = tmp_path / "pull"
    assert pull(destination, client, "archive", ("rendered",)) == 1
    assert (destination / "rendered" / "maps" / "forecast.png").read_bytes() == b"map"
    assert not (destination / "normalized").exists()


def test_pull_can_restore_one_archive_path(tmp_path) -> None:
    client = FakeS3()
    source = tmp_path / "source"
    (source / "normalized" / "wanted.zarr").mkdir(parents=True)
    (source / "normalized" / "wanted.zarr" / "zarr.json").write_text("wanted")
    (source / "normalized" / "other.zarr").mkdir()
    (source / "normalized" / "other.zarr" / "zarr.json").write_text("other")
    push(source, client, "archive")

    destination = tmp_path / "pull"
    assert pull(destination, client, "archive", paths=(Path("normalized/wanted.zarr"),)) == 1
    assert (destination / "normalized" / "wanted.zarr" / "zarr.json").read_text() == "wanted"
    assert not (destination / "normalized" / "other.zarr").exists()
