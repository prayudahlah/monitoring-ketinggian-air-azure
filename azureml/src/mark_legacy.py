"""Mark models trained before the protocol manifest as legacy baselines.

These versions were selected on the period that is now the final test window,
so they are operational baselines, not official protocol champions. This
script only writes registry tags; serving artifacts are not touched.

Safety rules:
    * --apply requires at least one --run-id.
    * Versions already tagged with a real protocol (v1, v2, ...) are skipped.
    * Running the same command twice is safe.

Usage:
    python mark_legacy.py --dry-run --run-id <old-run-id>
    python mark_legacy.py --apply --run-id <old-run-id>
"""

from __future__ import annotations

import argparse
import os

import mlflow
from mlflow.tracking import MlflowClient
from schema import HORIZONS, STATIONS

PROTOCOL_TAGS = (None, "", "pre_protocol")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write tags to the registry")
    parser.add_argument("--dry-run", action="store_true", help="only print the plan")
    parser.add_argument(
        "--run-id",
        action="append",
        default=[],
        help="only tag versions created by this MLflow run (repeatable)",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    if not args.apply and not args.dry_run:
        raise SystemExit("pass --dry-run or --apply")
    if args.apply and not args.run_id:
        raise SystemExit("--apply needs at least one explicit --run-id")
    allowed = set(args.run_id)

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI")
    if tracking_uri:
        mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient()

    tagged = 0
    skipped = 0
    for station in STATIONS:
        for horizon in HORIZONS:
            model_name = f"hydrology-{station}-h{horizon}"
            versions = client.search_model_versions(f"name='{model_name}'")
            for version in versions:
                if allowed and version.run_id not in allowed:
                    skipped += 1
                    continue
                existing = version.tags or {}
                protocol = existing.get("protocol_version")
                if protocol not in PROTOCOL_TAGS:
                    print(f"skip {model_name} v{version.version}: protocol={protocol}")
                    skipped += 1
                    continue
                lifecycle = (
                    "legacy_operational_baseline"
                    if version.current_stage == "Production"
                    else "pre_protocol"
                )
                tags = {
                    "lifecycle": lifecycle,
                    "selection_basis": "final_test_legacy",
                    "protocol_version": "pre_protocol",
                }
                print(f"{model_name} v{version.version} {version.current_stage} -> {tags}")
                if args.apply:
                    for key, value in tags.items():
                        client.set_model_version_tag(model_name, version.version, key, value)
                tagged += 1
    print(f"tagged={tagged} skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
