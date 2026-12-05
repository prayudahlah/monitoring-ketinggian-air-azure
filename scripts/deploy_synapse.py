#!/usr/bin/env python3
"""Deploy Synapse notebooks, the daily pipeline, and the schedule trigger.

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
TRIGGER = "tr_daily_0600_wib"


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
    pipeline = ROOT / "synapse/pipeline/pl_daily_hidrologi_syn.json"
    print("pipeline: pl_daily_hidrologi_syn")
    run(
        "az", "synapse", "pipeline", "create",
        "--workspace-name", SYNAPSE,
        "--name", "pl_daily_hidrologi_syn",
        "--file", f"@{pipeline}",
        "--output", "none",
    )


def deploy_trigger() -> None:
    trigger = ROOT / "synapse/trigger" / f"{TRIGGER}.json"
    print(f"trigger: {TRIGGER}")
    try:
        run(
            "az", "synapse", "trigger", "create",
            "--workspace-name", SYNAPSE,
            "--name", TRIGGER,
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
            "--name", TRIGGER,
            "--output", "none",
        )
        run(
            "az", "synapse", "trigger", "create",
            "--workspace-name", SYNAPSE,
            "--name", TRIGGER,
            "--file", f"@{trigger}",
            "--output", "none",
        )

    try:
        run(
            "az", "synapse", "trigger", "start",
            "--workspace-name", SYNAPSE,
            "--name", TRIGGER,
            "--output", "none",
        )
    except RuntimeError as exc:
        if "already" not in str(exc).lower():
            raise


def main() -> int:
    deploy_notebooks()
    deploy_pipeline()
    deploy_trigger()
    print("synapse artifacts deployed; trigger started")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
