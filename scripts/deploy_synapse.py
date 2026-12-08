#!/usr/bin/env python3
"""Deploy Synapse notebooks, the pipelines, and the schedule triggers.

No notebook is executed. This is an artifact deployment only.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYNAPSE = os.getenv("AZURE_SYNAPSE_NAME", "syn-hidrologi-v0")
SPARK_POOL = os.getenv("AZURE_SPARK_POOL", "sparksmall")
NOTEBOOKS = [
    "01_ingest",
    "02_silver",
    "03_gold",
    "04_predict",
    "05_publish_serving",
]
PIPELINES = ["pl_daily_hidrologi_syn"]
TRIGGERS = ["tr_daily_1300_wib"]
LEGACY_TRIGGERS = [
    "tr_daily_0600_wib",
    "tr_weekly_monday_0700_wib",
    "tr_weekly_tuesday_1400_wib",
]


def run(*args: str) -> str:
    result = subprocess.run(args, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"{' '.join(args)} failed:\n{result.stderr or result.stdout}"
        )
    return result.stdout


def deploy_notebooks() -> None:
    for name in NOTEBOOKS:
        path = ROOT / "synapse/notebooks" / f"{name}.ipynb"
        print(f"notebook: {name}")
        run(
            "az", "synapse", "notebook", "create",
            "--workspace-name", SYNAPSE,
            "--name", name,
            "--file", f"@{path}",
            "--spark-pool-name", SPARK_POOL,
            "--executor-count", "2",
            "--executor-size", "Small",
            "--output", "none",
        )


def deploy_pipeline() -> None:
    for name in PIPELINES:
        path = ROOT / "synapse/pipeline" / f"{name}.json"
        print(f"pipeline: {name}")
        run(
            "az", "synapse", "pipeline", "create",
            "--workspace-name", SYNAPSE,
            "--name", name,
            "--file", f"@{path}",
            "--output", "none",
        )


def remove_legacy_trigger(name: str) -> None:
    print(f"legacy trigger: {name}")
    try:
        run(
            "az", "synapse", "trigger", "stop",
            "--workspace-name", SYNAPSE,
            "--name", name,
            "--output", "none",
        )
    except RuntimeError as exc:
        message = str(exc).lower()
        if (
            "not found" in message
            or "notfound" in message
            or "does not exist" in message
            or "could not be found" in message
        ):
            return
        # Synapse returns a generic 400 when the trigger is already stopped.
        if (
            "not started" not in message
            and "not running" not in message
            and "stopped" not in message
            and "bad request" not in message
        ):
            raise

    try:
        run(
            "az", "synapse", "trigger", "delete",
            "--workspace-name", SYNAPSE,
            "--name", name,
            "--yes",
            "--output", "none",
        )
    except RuntimeError as exc:
        message = str(exc).lower()
        if (
            "not found" not in message
            and "notfound" not in message
            and "does not exist" not in message
            and "could not be found" not in message
        ):
            raise


def deploy_trigger(name: str) -> None:
    trigger = ROOT / "synapse/trigger" / f"{name}.json"
    print(f"trigger: {name}")
    try:
        run(
            "az", "synapse", "trigger", "create",
            "--workspace-name", SYNAPSE,
            "--name", name,
            "--file", f"@{trigger}",
            "--output", "none",
        )
    except RuntimeError as exc:
        message = str(exc).lower()
        if "started" not in message and "running" not in message:
            raise
        run(
            "az", "synapse", "trigger", "stop",
            "--workspace-name", SYNAPSE,
            "--name", name,
            "--output", "none",
        )
        run(
            "az", "synapse", "trigger", "create",
            "--workspace-name", SYNAPSE,
            "--name", name,
            "--file", f"@{trigger}",
            "--output", "none",
        )

    try:
        run(
            "az", "synapse", "trigger", "start",
            "--workspace-name", SYNAPSE,
            "--name", name,
            "--output", "none",
        )
    except RuntimeError as exc:
        if "already" not in str(exc).lower():
            raise


def main() -> int:
    deploy_notebooks()
    deploy_pipeline()
    for name in LEGACY_TRIGGERS:
        remove_legacy_trigger(name)
    for name in TRIGGERS:
        deploy_trigger(name)
    print("synapse artifacts deployed; triggers started")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
