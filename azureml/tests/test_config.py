from __future__ import annotations

from pathlib import Path

import pytest
import yaml

AZUREML = Path(__file__).resolve().parents[1]

CONFIGS = {
    "train_job.yml": "v3",
    "train_backfill120.yml": "v1",
}


@pytest.mark.parametrize("name,protocol", CONFIGS.items())
def test_job_configs_use_protocol_name(name: str, protocol: str) -> None:
    config = yaml.safe_load((AZUREML / name).read_text(encoding="utf-8"))
    command = config["command"]
    assert f"--protocol {protocol}" in command
    assert "--protocol 1 " not in command
    assert "--gold-features ${{inputs.gold_features}}" in command
    assert "--export-dir ${{outputs.models}}" in command


@pytest.mark.parametrize("name", CONFIGS)
def test_job_configs_mount_gold(name: str) -> None:
    config = yaml.safe_load((AZUREML / name).read_text(encoding="utf-8"))
    assert config["inputs"]["gold_features"]["mode"] == "ro_mount"
    assert config["outputs"]["models"]["mode"] == "rw_mount"
