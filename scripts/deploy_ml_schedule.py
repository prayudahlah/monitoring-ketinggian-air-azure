#!/usr/bin/env python3
"""Create or update the weekly retrain schedule in Azure ML.

No job is executed. This is an artifact deployment only.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESOURCE_GROUP = os.getenv("AZURE_RESOURCE_GROUP", "rg-hidrologi-v0")
WORKSPACE = os.getenv("AZURE_ML_WORKSPACE", "mlw-hidrologi-v0")
SCHEDULE = ROOT / "azureml/schedule_retrain.yml"


def main() -> int:
    print(f"schedule: {SCHEDULE.name}")
    subprocess.run(
        [
            "az", "ml", "schedule", "create",
            "--file", str(SCHEDULE),
            "--resource-group", RESOURCE_GROUP,
            "--workspace-name", WORKSPACE,
            "--output", "none",
        ],
        check=True,
    )
    print("azure ml retrain schedule deployed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
