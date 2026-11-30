"""Champion artifact storage.

The serving path keeps exactly one artifact per slot. Promotion writes to a
staging directory first, archives the outgoing champion, then swaps the
directories so a failed write never leaves a half-written champion.
"""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

STAGING = "_staging"
ARCHIVE = "_archive"
HISTORY = "_history"
LOCKS = "_locks"
FINAL_TEST = "_final_test"


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def slot_dir(export_dir: str | Path, model_name: str) -> Path:
    return Path(export_dir) / model_name


def metadata_path(export_dir: str | Path, model_name: str) -> Path:
    return slot_dir(export_dir, model_name) / "metadata.json"


def staging_dir(export_dir: str | Path, model_name: str) -> Path:
    return Path(export_dir) / STAGING / model_name


def archive_dir(export_dir: str | Path, model_name: str, version: str | None) -> Path:
    label = str(version) if version else "unknown"
    return Path(export_dir) / ARCHIVE / model_name / label


def history_path(export_dir: str | Path, model_name: str) -> Path:
    return Path(export_dir) / HISTORY / f"{model_name}.json"


def load_metadata(export_dir: str | Path, model_name: str) -> dict[str, Any] | None:
    path = metadata_path(export_dir, model_name)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_history(export_dir: str | Path, model_name: str) -> list[dict[str, Any]]:
    path = history_path(export_dir, model_name)
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return payload if isinstance(payload, list) else []


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def append_history(export_dir: str | Path, model_name: str, event: dict[str, Any]) -> None:
    events = read_history(export_dir, model_name)
    events.append({"at": utc_now(), **event})
    _write_json(history_path(export_dir, model_name), events)


def stage_model(model: Any, export_dir: str | Path, model_name: str) -> Path:
    """Save an MLflow LightGBM model into a clean staging directory."""
    import mlflow.lightgbm

    staging = staging_dir(export_dir, model_name)
    if staging.exists():
        shutil.rmtree(staging)
    staging.parent.mkdir(parents=True, exist_ok=True)
    mlflow.lightgbm.save_model(model, str(staging))
    return staging


def commit_staging(
    export_dir: str | Path,
    model_name: str,
    outgoing_version: str | None,
) -> Path:
    """Archive the current artifact and move staging into its place.

    If the swap fails after archiving, the archive is moved back so the
    previous champion remains available. Atomicity is filesystem dependent:
    a local filesystem honours rename, an ADLS mount may not. Verify the
    mount behaviour before relying on this in production.
    """
    staging = staging_dir(export_dir, model_name)
    if not staging.exists():
        raise FileNotFoundError(f"no staged artifact for {model_name}")

    target = slot_dir(export_dir, model_name)
    archived: Path | None = None
    if target.exists():
        archived = archive_dir(export_dir, model_name, outgoing_version)
        if archived.exists():
            archived = archived.with_name(f"{archived.name}-{int(datetime.now().timestamp())}")
        archived.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(target), str(archived))

    try:
        os.replace(staging, target)
    except OSError:
        if archived is not None:
            shutil.move(str(archived), str(target))
        raise
    return target


def write_metadata(export_dir: str | Path, model_name: str, payload: dict[str, Any]) -> Path:
    path = metadata_path(export_dir, model_name)
    _write_json(path, payload)
    return path


def final_test_marker(export_dir: str | Path, protocol_version: str, snapshot_id: str) -> Path:
    return Path(export_dir) / FINAL_TEST / f"{protocol_version}_{snapshot_id}.json"


def assert_final_test_available(
    export_dir: str | Path,
    protocol_version: str,
    snapshot_id: str,
    force: bool = False,
) -> Path:
    marker = final_test_marker(export_dir, protocol_version, snapshot_id)
    if marker.exists() and not force:
        raise RuntimeError(f"final test already evaluated: {marker}")
    return marker


def write_final_test_report(
    export_dir: str | Path,
    protocol_version: str,
    snapshot_id: str,
    payload: dict[str, Any],
) -> Path:
    path = final_test_marker(export_dir, protocol_version, snapshot_id)
    _write_json(path, payload)
    return path


def restore_from_archive(
    export_dir: str | Path, model_name: str, version: str
) -> bool:
    """Copy an archived artifact into staging, keeping the archive intact."""
    source = archive_dir(export_dir, model_name, version)
    if not source.exists():
        return False
    staging = staging_dir(export_dir, model_name)
    if staging.exists():
        shutil.rmtree(staging)
    staging.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, staging)
    return True


@contextmanager
def slot_lock(export_dir: str | Path, model_name: str) -> Iterator[None]:
    """Best-effort exclusion for one slot.

    A mounted ADLS path may not honour O_EXCL the way a local filesystem
    does. Treat this as a guard against accidental concurrency, not as a
    distributed lock, and remove stale lock files manually after a crash.
    """
    path = Path(export_dir) / LOCKS / f"{model_name}.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise RuntimeError(f"slot {model_name} is locked by another run") from exc
    try:
        os.write(descriptor, f"{os.getpid()} {utc_now()}".encode())
        os.close(descriptor)
        yield
    finally:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
