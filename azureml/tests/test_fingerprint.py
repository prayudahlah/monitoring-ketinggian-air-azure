from __future__ import annotations

import pandas as pd
import pytest
from fingerprint import evaluation_fingerprint, fingerprint_matches

FEATURES = ("stage_now", "stage_lag_1")
TARGET = "stage_h1"


def _frame() -> pd.DataFrame:
    stamps = pd.date_range("2015-10-01", periods=4, freq="h", tz="UTC")
    return pd.DataFrame(
        {
            "station_id": ["11525670"] * 4,
            "time_utc": stamps,
            "stage_now": [1.0, 1.1, 1.2, 1.3],
            "stage_lag_1": [0.9, 1.0, 1.1, 1.2],
            TARGET: [1.1, 1.2, 1.3, 1.4],
        }
    )


def _fingerprint(frame: pd.DataFrame, horizon: int = 1) -> dict:
    return evaluation_fingerprint(
        frame, FEATURES, TARGET, horizon, "gold-v1", "metrics-v1"
    )


def test_same_data_same_fingerprint() -> None:
    left = _fingerprint(_frame())
    right = _fingerprint(_frame())
    assert fingerprint_matches(left, right)
    assert left["rows"] == 4


def test_row_order_does_not_change_fingerprint() -> None:
    frame = _frame()
    shuffled = frame.sample(frac=1, random_state=7).reset_index(drop=True)
    assert fingerprint_matches(_fingerprint(frame), _fingerprint(shuffled))


def test_value_correction_changes_content_hash() -> None:
    frame = _frame()
    changed = frame.copy()
    changed.loc[1, "stage_now"] = 1.15
    left, right = _fingerprint(frame), _fingerprint(changed)
    assert left["keys"] == right["keys"]
    assert left["schema"] == right["schema"]
    assert left["content"] != right["content"]
    assert not fingerprint_matches(left, right)


def test_missing_row_changes_fingerprint() -> None:
    frame = _frame()
    left = _fingerprint(frame)
    right = _fingerprint(frame.iloc[:-1].copy())
    assert left["rows"] != right["rows"]
    assert not fingerprint_matches(left, right)


def test_metrics_version_changes_fingerprint() -> None:
    frame = _frame()
    left = _fingerprint(frame)
    right = evaluation_fingerprint(
        frame, FEATURES, TARGET, 1, "gold-v1", "metrics-v2"
    )
    assert left["content"] == right["content"]
    assert not fingerprint_matches(left, right)


def test_missing_column_is_rejected() -> None:
    frame = _frame().drop(columns=[TARGET])
    with pytest.raises(ValueError, match="missing columns"):
        _fingerprint(frame)


def test_horizon_changes_fingerprint() -> None:
    frame = _frame()
    left = _fingerprint(frame, horizon=1)
    right = _fingerprint(frame, horizon=24)
    assert left["content"] == right["content"]
    assert left["keys"] != right["keys"]
    assert left["schema"] != right["schema"]
    assert not fingerprint_matches(left, right)
