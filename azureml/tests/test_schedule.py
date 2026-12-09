from __future__ import annotations

from pathlib import Path

import yaml

AZUREML = Path(__file__).resolve().parents[1]


def test_retrain_schedule_runs_tuesday_1710_wib() -> None:
    schedule = yaml.safe_load((AZUREML / "schedule_retrain.yml").read_text(encoding="utf-8"))
    trigger = schedule["trigger"]
    assert trigger["type"] == "recurrence"
    assert trigger["frequency"] == "week"
    assert trigger["schedule"]["week_days"] == ["tuesday"]
    assert trigger["schedule"]["hours"] == [17]
    assert trigger["schedule"]["minutes"] == [10]
    assert trigger["start_time"] == "2026-12-07T17:10:00"
    assert trigger["time_zone"] == "SE Asia Standard Time"
    assert trigger["end_time"] == "2026-12-16T23:59:59"
    assert schedule["create_job"] == "./pipeline_retrain.yml"


def test_retrain_pipeline_matches_training_job() -> None:
    pipeline = yaml.safe_load((AZUREML / "pipeline_retrain.yml").read_text(encoding="utf-8"))
    step = pipeline["jobs"]["retrain"]
    assert step["environment"] == "azureml:hydrology-training@latest"
    assert "--protocol v3" in step["command"]
    assert "--gold-features ${{inputs.gold_features}}" in step["command"]
    assert step["inputs"]["gold_features"]["mode"] == "ro_mount"
    assert step["outputs"]["models"]["mode"] == "rw_mount"
