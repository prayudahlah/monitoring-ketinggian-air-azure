from __future__ import annotations

import json

import pytest
from model_store import (
    append_history,
    archive_dir,
    assert_final_test_available,
    commit_staging,
    final_test_marker,
    load_metadata,
    read_history,
    restore_from_archive,
    slot_dir,
    slot_lock,
    staging_dir,
    write_final_test_report,
    write_metadata,
)


def _make_staging(export_dir, model_name: str, marker: str) -> None:
    staging = staging_dir(export_dir, model_name)
    staging.mkdir(parents=True)
    (staging / "MLmodel").write_text(marker, encoding="utf-8")


def test_commit_without_previous_champion(tmp_path) -> None:
    export_dir = tmp_path
    name = "hydrology-1-h1"
    _make_staging(export_dir, name, "first")
    target = commit_staging(export_dir, name, None)
    assert (target / "MLmodel").read_text(encoding="utf-8") == "first"
    assert not staging_dir(export_dir, name).exists()


def test_commit_archives_previous_champion(tmp_path) -> None:
    export_dir = tmp_path
    name = "hydrology-1-h1"

    _make_staging(export_dir, name, "first")
    commit_staging(export_dir, name, None)

    _make_staging(export_dir, name, "second")
    commit_staging(export_dir, name, "v1")

    assert (slot_dir(export_dir, name) / "MLmodel").read_text() == "second"
    archived = archive_dir(export_dir, name, "v1")
    assert (archived / "MLmodel").read_text() == "first"


def test_metadata_roundtrip(tmp_path) -> None:
    export_dir = tmp_path
    name = "hydrology-1-h1"
    _make_staging(export_dir, name, "first")
    commit_staging(export_dir, name, None)
    write_metadata(export_dir, name, {"registry_version": "3", "status": "champion"})
    assert load_metadata(export_dir, name)["registry_version"] == "3"


def test_history_appends_in_order(tmp_path) -> None:
    export_dir = tmp_path
    name = "hydrology-1-h1"
    append_history(export_dir, name, {"event": "promote", "to_version": "1"})
    append_history(export_dir, name, {"event": "promote", "to_version": "2"})
    events = read_history(export_dir, name)
    assert [event["to_version"] for event in events] == ["1", "2"]
    assert json.loads((export_dir / "_history" / f"{name}.json").read_text())[0]["event"] == "promote"


def test_archive_of_unknown_version_uses_unknown_label(tmp_path) -> None:
    export_dir = tmp_path
    name = "hydrology-1-h1"
    _make_staging(export_dir, name, "first")
    commit_staging(export_dir, name, None)
    _make_staging(export_dir, name, "second")
    commit_staging(export_dir, name, None)
    assert (archive_dir(export_dir, name, None) / "MLmodel").exists()


def test_final_test_marker_and_report(tmp_path) -> None:
    marker = final_test_marker(tmp_path, "v1", "abc123")
    assert not marker.exists()
    write_final_test_report(tmp_path, "v1", "abc123", {"results": {}})
    assert marker.exists()
    assert load_metadata(tmp_path, "missing") is None


def test_slot_lock_is_exclusive_and_released(tmp_path) -> None:
    name = "hydrology-1-h1"
    with slot_lock(tmp_path, name), pytest.raises(RuntimeError, match="locked"):  # noqa: SIM117
        with slot_lock(tmp_path, name):
            pass
    with slot_lock(tmp_path, name):
        pass


def test_final_test_cannot_run_twice(tmp_path) -> None:
    write_final_test_report(tmp_path, "v1", "abc", {"results": {}})
    with pytest.raises(RuntimeError, match="already evaluated"):
        assert_final_test_available(tmp_path, "v1", "abc")
    assert_final_test_available(tmp_path, "v1", "abc", force=True)


def test_restore_from_archive_keeps_source(tmp_path) -> None:
    name = "hydrology-1-h1"
    _make_staging(tmp_path, name, "first")
    commit_staging(tmp_path, name, None)
    _make_staging(tmp_path, name, "second")
    commit_staging(tmp_path, name, "v1")

    assert restore_from_archive(tmp_path, name, "v1")
    assert (archive_dir(tmp_path, name, "v1") / "MLmodel").read_text() == "first"
    assert (staging_dir(tmp_path, name) / "MLmodel").read_text() == "first"
