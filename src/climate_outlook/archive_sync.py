from __future__ import annotations

import argparse
import hashlib
import os
import shutil
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

import boto3
from botocore.exceptions import ClientError

ARCHIVE_PREFIX = "forecast-data"
ARCHIVE_DIRECTORIES = ("raw", "normalized", "rendered", "state")


class S3Client(Protocol):
    def get_paginator(self, operation_name: str): ...

    def get_object(self, **kwargs: object) -> dict[str, Any]: ...

    def head_object(self, **kwargs: object) -> dict[str, Any]: ...

    def put_object(self, **kwargs: object) -> dict[str, Any]: ...


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _relative_path(key: str) -> Path:
    path = PurePosixPath(key)
    expected_prefix = PurePosixPath(ARCHIVE_PREFIX)
    assert path.parts[:1] == expected_prefix.parts, f"Unexpected archive key: {key}"
    relative = PurePosixPath(*path.parts[1:])
    assert relative.parts and relative.parts[0] in ARCHIVE_DIRECTORIES, f"Unsafe archive key: {key}"
    return Path(*relative.parts)


def _key(path: Path) -> str:
    assert path.parts and path.parts[0] in ARCHIVE_DIRECTORIES, f"Unsafe archive path: {path}"
    return f"{ARCHIVE_PREFIX}/{path.as_posix()}"


def _archive_files(data_dir: Path) -> Iterator[Path]:
    for directory in ARCHIVE_DIRECTORIES:
        root = data_dir / directory
        if root.exists():
            yield from (
                path
                for path in root.rglob("*")
                if path.is_file() and not path.name.endswith(".tmp")
            )


def _objects(
    client: S3Client, bucket: str, directories: tuple[str, ...], paths: tuple[Path, ...] = ()
) -> Iterator[dict[str, Any]]:
    paginator = client.get_paginator("list_objects_v2")
    prefixes = (
        [f"{ARCHIVE_PREFIX}/{path.as_posix().rstrip('/')}/" for path in paths]
        if paths
        else [f"{ARCHIVE_PREFIX}/{directory}/" for directory in directories]
    )
    for prefix in prefixes:
        for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
            yield from page.get("Contents", [])


def pull(
    data_dir: Path,
    client: S3Client,
    bucket: str,
    directories: tuple[str, ...] = ARCHIVE_DIRECTORIES,
    paths: tuple[Path, ...] = (),
) -> int:
    restored = 0
    for item in _objects(client, bucket, directories, paths):
        key = str(item["Key"])
        relative = _relative_path(key)
        destination = data_dir / relative
        head = client.head_object(Bucket=bucket, Key=key)
        expected = str(head.get("Metadata", {}).get("sha256", ""))
        if expected and destination.exists() and _sha256(destination) == expected:
            continue
        response = client.get_object(Bucket=bucket, Key=key)
        temporary = destination.with_suffix(f"{destination.suffix}.tmp")
        temporary.parent.mkdir(parents=True, exist_ok=True)
        body = response["Body"]
        with temporary.open("wb") as stream:
            shutil.copyfileobj(body, stream)
        actual = _sha256(temporary)
        assert expected and actual == expected, f"Checksum mismatch for {key}"
        temporary.replace(destination)
        restored += 1
    return restored


def push(data_dir: Path, client: S3Client, bucket: str) -> int:
    uploaded = 0
    for path in _archive_files(data_dir):
        relative = path.relative_to(data_dir)
        key = _key(relative)
        checksum = _sha256(path)
        try:
            head = client.head_object(Bucket=bucket, Key=key)
        except ClientError as error:
            assert error.response["Error"]["Code"] in {"404", "NoSuchKey"}
        else:
            if head.get("Metadata", {}).get("sha256") == checksum:
                continue
        with path.open("rb") as stream:
            client.put_object(Bucket=bucket, Key=key, Body=stream, Metadata={"sha256": checksum})
        uploaded += 1
    return uploaded


def _client() -> tuple[S3Client, str]:
    endpoint = os.environ["R2_ARCHIVE_ENDPOINT_URL"]
    bucket = os.environ["R2_ARCHIVE_BUCKET"]
    return (
        boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=os.environ["R2_ARCHIVE_ACCESS_KEY_ID"],
            aws_secret_access_key=os.environ["R2_ARCHIVE_SECRET_ACCESS_KEY"],
            region_name="auto",
        ),
        bucket,
    )


def _archive_path(value: str) -> Path:
    path = PurePosixPath(value)
    assert not path.is_absolute() and ".." not in path.parts, f"Unsafe archive path: {value}"
    assert path.parts and path.parts[0] in ARCHIVE_DIRECTORIES, f"Unsafe archive path: {value}"
    return Path(*path.parts)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Synchronize the private forecast archive with R2."
    )
    parser.add_argument("direction", choices=["pull", "push"])
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument(
        "--directories", nargs="+", choices=ARCHIVE_DIRECTORIES, default=ARCHIVE_DIRECTORIES
    )
    parser.add_argument("--path", action="append", type=_archive_path, default=[])
    args = parser.parse_args()
    client, bucket = _client()
    changed = (
        pull(args.data_dir, client, bucket, tuple(args.directories), tuple(args.path))
        if args.direction == "pull"
        else push(args.data_dir, client, bucket)
    )
    print(f"{args.direction.title()}ed {changed} private archive objects")
