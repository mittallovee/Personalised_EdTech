# ruff: noqa: N803  (the fake mirrors boto3's own CamelCase argument names)
import io
from pathlib import Path
from typing import Any

import pytest

from qbank.core.config import AppEnv, Settings
from qbank.core.storage import (
    AlreadyExists,
    LocalDiskStorage,
    Missing,
    NotAllowed,
    S3Storage,
    StorageError,
)

KEY = "org/6f1c2a9e-0000-4000-8000-000000000001/image/6f1c2a9e-0000-4000-8000-000000000002"


def test_a_stored_file_can_be_read_back(tmp_path: Path) -> None:
    storage = LocalDiskStorage(tmp_path)
    storage.put(KEY, b"hello")
    assert storage.get(KEY) == b"hello"


def test_a_file_is_never_replaced(tmp_path: Path) -> None:
    storage = LocalDiskStorage(tmp_path)
    storage.put(KEY, b"first")
    with pytest.raises(AlreadyExists):
        storage.put(KEY, b"second")
    assert storage.get(KEY) == b"first"


def test_no_half_written_file_is_left_beside_it(tmp_path: Path) -> None:
    storage = LocalDiskStorage(tmp_path)
    storage.put(KEY, b"x")
    with pytest.raises(AlreadyExists):
        storage.put(KEY, b"y")
    names = [p.name for p in (tmp_path / KEY).parent.iterdir()]
    assert names == [KEY.rsplit("/", 1)[1]]


def test_a_missing_file_is_reported(tmp_path: Path) -> None:
    with pytest.raises(Missing):
        LocalDiskStorage(tmp_path).get(KEY)


def test_delete_removes_the_file_and_is_harmless_twice(tmp_path: Path) -> None:
    storage = LocalDiskStorage(tmp_path)
    storage.put(KEY, b"x")
    storage.delete(KEY)
    storage.delete(KEY)
    with pytest.raises(Missing):
        storage.get(KEY)


@pytest.mark.parametrize(
    "key",
    [
        "",
        "image",
        "../outside",
        "org/../../outside",
        "/etc/passwd",
        "org//image/x",
        "org/a/image/x/",
        "org/a b/image/x",
        "org/a.png/image/x",
        "org\\a\\image",
        "org/a/b/c/d/e/f/g",
    ],
)
def test_keys_that_could_leave_the_folder_are_refused(tmp_path: Path, key: str) -> None:
    storage = LocalDiskStorage(tmp_path)
    for call in (
        lambda: storage.put(key, b"x"),
        lambda: storage.get(key),
        lambda: storage.delete(key),
        lambda: storage.purge(key),
    ):
        with pytest.raises(StorageError):
            call()
    assert list(tmp_path.iterdir()) == []


class FakeS3:
    """An in-memory stand-in for the S3 client: the calls S3Storage makes, with S3's errors."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.fail_with: str | None = None

    def _error(self, code: str) -> Exception:
        error = Exception(code)
        error.response = {"Error": {"Code": code}}  # type: ignore[attr-defined]
        return error

    def put_object(self, *, Bucket: str, Key: str, Body: bytes, IfNoneMatch: str) -> None:
        assert Bucket == "bucket" and IfNoneMatch == "*", "never overwrites"
        if self.fail_with:
            raise self._error(self.fail_with)
        if Key in self.objects:
            raise self._error("PreconditionFailed")
        self.objects[Key] = Body

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, Any]:
        if self.fail_with:
            raise self._error(self.fail_with)
        if Key not in self.objects:
            raise self._error("NoSuchKey")
        return {"Body": io.BytesIO(self.objects[Key])}

    def delete_object(self, *, Bucket: str, Key: str) -> None:
        if self.fail_with:
            raise self._error(self.fail_with)
        self.objects.pop(Key, None)


def test_s3_keeps_the_same_promises_as_the_folder() -> None:
    client = FakeS3()
    storage = S3Storage("bucket", client=client)
    storage.put(KEY, b"first")
    assert storage.get(KEY) == b"first"
    with pytest.raises(AlreadyExists):
        storage.put(KEY, b"second")
    assert storage.get(KEY) == b"first"
    storage.delete(KEY)
    storage.delete(KEY)
    with pytest.raises(Missing):
        storage.get(KEY)


@pytest.mark.parametrize("key", ["../outside", "/etc/passwd", "org//image/x", "org/a.png/image/x"])
def test_s3_refuses_keys_before_any_call(key: str) -> None:
    client = FakeS3()
    storage = S3Storage("bucket", client=client)
    for call in (
        lambda: storage.put(key, b"x"),
        lambda: storage.get(key),
        lambda: storage.delete(key),
        lambda: storage.purge(key),
    ):
        with pytest.raises(StorageError):
            call()
    assert client.objects == {}


def test_s3_failures_become_storage_errors_not_missing_or_exists() -> None:
    client = FakeS3()
    storage = S3Storage("bucket", client=client)
    client.fail_with = "AccessDenied"
    for call in (
        lambda: storage.put(KEY, b"x"),
        lambda: storage.get(KEY),
        lambda: storage.delete(KEY),
    ):
        with pytest.raises(StorageError) as raised:
            call()
        assert not isinstance(raised.value, (Missing, AlreadyExists))


def test_settings_choose_the_backend_and_s3_needs_a_bucket() -> None:
    local = Settings(app_env=AppEnv.TEST, database_url="postgresql://x", storage_dir=Path("/x"))
    assert isinstance(local.storage(), LocalDiskStorage)
    with pytest.raises(ValueError, match="STORAGE_S3_BUCKET"):
        Settings(app_env=AppEnv.TEST, database_url="postgresql://x", storage_backend="s3")
    cloud = Settings(
        app_env=AppEnv.TEST,
        database_url="postgresql://x",
        storage_backend="s3",
        storage_s3_bucket="bucket",
        storage_s3_region="ap-south-1",
    )
    assert isinstance(cloud.storage(), S3Storage)  # builds a client; makes no request


def test_purge_removes_the_file_from_a_folder_and_is_harmless_twice(tmp_path: Path) -> None:
    storage = LocalDiskStorage(tmp_path)
    storage.put(KEY, b"x")
    assert storage.purge(KEY) == 1
    assert storage.purge(KEY) == 0
    with pytest.raises(Missing):
        storage.get(KEY)


class VersionedS3:
    """An S3 bucket that keeps every version: ``delete_object`` only adds a delete marker, and
    only ``delete_objects`` with a version id removes a copy. Listings come in small pages."""

    PAGE = 2

    def __init__(self) -> None:
        self.copies: list[dict[str, Any]] = []  # oldest first
        self.deny: str | None = None  # "list", "delete" or "delete-item"
        self._next = 0

    def _error(self, code: str) -> Exception:
        error = Exception(code)
        error.response = {"Error": {"Code": code}}  # type: ignore[attr-defined]
        return error

    def _add(self, key: str, body: bytes | None) -> None:
        self._next += 1
        self.copies.append({"Key": key, "VersionId": f"v{self._next}", "Body": body})

    def _current(self, key: str) -> dict[str, Any] | None:
        mine = [c for c in self.copies if c["Key"] == key]
        return mine[-1] if mine else None

    def put_object(self, *, Bucket: str, Key: str, Body: bytes, IfNoneMatch: str) -> None:
        current = self._current(Key)
        if current is not None and current["Body"] is not None:
            raise self._error("PreconditionFailed")
        self._add(Key, Body)

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, Any]:
        current = self._current(Key)
        if current is None or current["Body"] is None:
            raise self._error("NoSuchKey")
        return {"Body": io.BytesIO(current["Body"])}

    def delete_object(self, *, Bucket: str, Key: str) -> None:
        self._add(Key, None)  # a delete marker; the older copies stay

    def list_object_versions(self, *, Bucket: str, Prefix: str, **position: str) -> dict[str, Any]:
        if self.deny == "list":
            raise self._error("AccessDenied")
        matching = [c for c in self.copies if c["Key"].startswith(Prefix)]

        def order(key: str, version_id: str) -> tuple[str, int]:
            return (key, -int(version_id[1:]))  # newest first within a key, as S3 lists them

        matching.sort(key=lambda c: order(c["Key"], c["VersionId"]))
        if position:  # resume after the marker by order: its own copy may be gone by now
            after = order(position["KeyMarker"], position["VersionIdMarker"])
            matching = [c for c in matching if order(c["Key"], c["VersionId"]) > after]
        chunk = matching[: self.PAGE]
        more = len(matching) > self.PAGE
        answer: dict[str, Any] = {
            "Versions": [c for c in chunk if c["Body"] is not None],
            "DeleteMarkers": [c for c in chunk if c["Body"] is None],
            "IsTruncated": more,
        }
        if more:
            answer["NextKeyMarker"] = chunk[-1]["Key"]
            answer["NextVersionIdMarker"] = chunk[-1]["VersionId"]
        return answer

    def delete_objects(self, *, Bucket: str, Delete: dict[str, Any]) -> dict[str, Any]:
        if self.deny == "delete":
            raise self._error("AccessDenied")
        if self.deny == "delete-item":
            return {"Errors": [{"Code": "AccessDenied", "Key": Delete["Objects"][0]["Key"]}]}
        wanted = {(o["Key"], o["VersionId"]) for o in Delete["Objects"]}
        self.copies = [c for c in self.copies if (c["Key"], c["VersionId"]) not in wanted]
        return {}


def test_delete_leaves_old_versions_behind_and_purge_removes_every_one() -> None:
    client = VersionedS3()
    storage = S3Storage("bucket", client=client)
    storage.put(KEY, b"first")
    storage.delete(KEY)  # a marker on top of the file
    storage.put(KEY, b"second")  # allowed again: the newest copy is a marker no longer
    storage.delete(KEY)
    assert len(client.copies) == 4  # two files and two markers: delete alone removed nothing
    with pytest.raises(Missing):
        storage.get(KEY)

    assert storage.purge(KEY) == 4  # listed in pages of two
    assert client.copies == []
    assert storage.purge(KEY) == 0  # safe to repeat


def test_purge_removes_only_the_exact_key_not_longer_keys_with_the_same_start() -> None:
    client = VersionedS3()
    storage = S3Storage("bucket", client=client)
    longer = KEY + "-copy"
    storage.put(KEY, b"a")
    storage.put(longer, b"b")
    assert storage.purge(KEY) == 1
    assert storage.get(longer) == b"b"
    assert [c["Key"] for c in client.copies] == [longer]


def test_purge_without_the_extra_rights_says_so_and_removes_nothing() -> None:
    for deny in ("list", "delete", "delete-item"):
        client = VersionedS3()
        storage = S3Storage("bucket", client=client)
        storage.put(KEY, b"x")
        client.deny = deny
        with pytest.raises(NotAllowed):
            storage.purge(KEY)
        assert len(client.copies) == 1, deny
        client.deny = None
        assert storage.get(KEY) == b"x"  # still there, and purge works once the rights exist
        assert storage.purge(KEY) == 1


def test_purge_reports_other_cloud_failures_as_storage_errors() -> None:
    client = FakeS3()
    storage = S3Storage("bucket", client=client)

    def broken(**_: Any) -> dict[str, Any]:
        raise client._error("InternalError")

    client.list_object_versions = broken  # type: ignore[attr-defined]
    with pytest.raises(StorageError) as raised:
        storage.purge(KEY)
    assert not isinstance(raised.value, (NotAllowed, Missing))
