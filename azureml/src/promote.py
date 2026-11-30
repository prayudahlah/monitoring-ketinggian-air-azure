"""Inspect, promote, or roll back a champion artifact.

Rollback restores the previous champion recorded in the slot history. It
validates the artifact before swapping, archives the outgoing champion,
keeps the source archive intact, and never depends on file order or guessed
version numbers.

Examples:
    python promote.py --list --model hydrology-11525670-h1
    python promote.py --model hydrology-11525670-h1 --version 12
    python promote.py --model hydrology-11525670-h1 --previous
    python promote.py --model hydrology-11525670-h1 --previous --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from datetime import UTC, datetime

import mlflow
import numpy as np
from mlflow.tracking import MlflowClient
from model_store import (
    append_history,
    archive_dir,
    commit_staging,
    load_metadata,
    read_history,
    restore_from_archive,
    staging_dir,
    write_metadata,
)
from schema import FEATURE_COLS

STAGE = "Production"
HISTORY_EVENTS = {"promote", "manual_promote", "rollback"}


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--export-dir", default=os.getenv("MODEL_EXPORT_DIR"))
    parser.add_argument("--version", help="registry version to promote")
    parser.add_argument("--previous", action="store_true", help="restore the previous champion")
    parser.add_argument("--list", action="store_true", help="show registry and history")
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare registry stage, serving artifact, and history",
    )
    parser.add_argument("--dry-run", action="store_true", help="print the plan without changes")
    return parser.parse_args()


def _require_export_dir(value: str | None) -> str:
    if not value:
        raise SystemExit("set --export-dir or MODEL_EXPORT_DIR")
    return value


def _client() -> MlflowClient:
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI")
    if tracking_uri:
        mlflow.set_tracking_uri(tracking_uri)
    return MlflowClient()


def _current_version(client: MlflowClient, model_name: str) -> str | None:
    versions = client.get_latest_versions(model_name, stages=[STAGE])
    if not versions:
        return None
    return max(versions, key=lambda item: int(item.version)).version


def _list(client: MlflowClient, model_name: str, export_dir: str | None) -> int:
    current = _current_version(client, model_name)
    for version in sorted(
        client.search_model_versions(f"name='{model_name}'"),
        key=lambda item: int(item.version),
    ):
        mark = f" <- {STAGE}" if version.version == current else ""
        print(version.version, version.current_stage, version.run_id, mark)
    if export_dir:
        metadata = load_metadata(export_dir, model_name) or {}
        print(
            f"serving artifact: {metadata.get('registry_version')} "
            f"({metadata.get('status')})"
        )
        for event in read_history(export_dir, model_name)[-10:]:
            print(
                event.get("at"),
                event.get("event"),
                event.get("from_version"),
                "->",
                event.get("to_version"),
            )
    return 0


def _check(client: MlflowClient, model_name: str, export_dir: str) -> int:
    registry = _current_version(client, model_name)
    metadata = load_metadata(export_dir, model_name) or {}
    serving = metadata.get("registry_version")
    lifecycle = metadata.get("lifecycle")
    print(f"registry={registry} serving={serving} lifecycle={lifecycle}")
    events = read_history(export_dir, model_name)
    if events:
        last = events[-1]
        print(f"last_event={last.get('event')} {last.get('from_version')} -> {last.get('to_version')}")
    if str(registry) != str(serving):
        print("MISMATCH: registry and serving artifact disagree")
        return 1
    return 0


def _previous_version(export_dir: str, model_name: str, current: str | None) -> str | None:
    for event in reversed(read_history(export_dir, model_name)):
        if event.get("event") not in HISTORY_EVENTS:
            continue
        target = event.get("to_version")
        if target and str(target) != str(current):
            return str(target)
    return None




def _stage_from_registry(export_dir: str, model_name: str, version: str) -> None:
    model = mlflow.lightgbm.load_model(f"models:/{model_name}/{version}")
    staging = staging_dir(export_dir, model_name)
    if staging.exists():
        shutil.rmtree(staging)
    staging.parent.mkdir(parents=True, exist_ok=True)
    mlflow.lightgbm.save_model(model, str(staging))


def _validate_staging(export_dir: str, model_name: str) -> None:
    staging = staging_dir(export_dir, model_name)
    if not (staging / "MLmodel").exists():
        raise SystemExit("staged artifact is not an MLflow model")
    model = mlflow.lightgbm.load_model(str(staging))
    booster = getattr(model, "booster_", None)
    if booster is not None and booster.num_feature() != len(FEATURE_COLS):
        raise SystemExit(
            f"staged artifact expects {booster.num_feature()} features, "
            f"serving expects {len(FEATURE_COLS)}"
        )
    sample = np.linspace(0.0, 1.0, num=len(FEATURE_COLS) * 2, dtype=np.float64)
    prediction = model.predict(sample.reshape(2, len(FEATURE_COLS)))
    if not np.all(np.isfinite(prediction)):
        raise SystemExit("staged artifact produced non-finite predictions")


def _restore(args: argparse.Namespace) -> int:
    export_dir = _require_export_dir(args.export_dir)
    client = _client()
    model_name = args.model
    current_meta = load_metadata(export_dir, model_name) or {}
    current = current_meta.get("registry_version")
    current = str(current) if current else _current_version(client, model_name)

    if args.version:
        target = str(args.version)
        reason = "manual_promote"
    else:
        target = _previous_version(export_dir, model_name, current)
        reason = "rollback"
        if not target:
            raise SystemExit("no previous champion recorded in history")

    if target == str(current):
        print(f"{model_name} already at {target}")
        return 0

    archived = archive_dir(export_dir, model_name, target)
    print(f"plan: {model_name} {current} -> {target} ({reason})")
    print(f"source archive: {archived} exists={archived.exists()}")
    print(f"outgoing champion: {current}")
    if args.dry_run:
        print("dry run: no changes written")
        return 0

    restored_from_archive = restore_from_archive(export_dir, model_name, target)
    if not restored_from_archive:
        _stage_from_registry(export_dir, model_name, target)
    _validate_staging(export_dir, model_name)

    commit_staging(export_dir, model_name, str(current) if current else None)

    metadata = load_metadata(export_dir, model_name) or {}
    metadata.update(
        {
            "model_name": model_name,
            "status": "champion",
            "lifecycle": "champion",
            "registry_version": target,
            "decision": reason,
            "promoted_at": datetime.now(UTC).isoformat(),
        }
    )
    write_metadata(export_dir, model_name, metadata)
    append_history(
        export_dir,
        model_name,
        {
            "event": reason,
            "from_version": current,
            "to_version": target,
            "restored_from_archive": restored_from_archive,
        },
    )

    try:
        client.transition_model_version_stage(
            model_name,
            target,
            stage=STAGE,
            archive_existing_versions=True,
        )
    except Exception as exc:
        metadata["lifecycle"] = "pending_registry"
        metadata["registry_error"] = str(exc)[:500]
        write_metadata(export_dir, model_name, metadata)
        append_history(
            export_dir,
            model_name,
            {"event": "registry_failed", "error": str(exc)[:500]},
        )
        raise

    print(f"{model_name} {STAGE}: {current} -> {target}")
    print(json.dumps(metadata.get("selection_metrics", {}), indent=2))
    return 0


def main() -> int:
    args = _parse_args()
    if args.list:
        return _list(_client(), args.model, args.export_dir)
    if args.check:
        export_dir = _require_export_dir(args.export_dir)
        return _check(_client(), args.model, export_dir)
    return _restore(args)


if __name__ == "__main__":
    raise SystemExit(main())
