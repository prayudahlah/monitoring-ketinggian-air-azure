from __future__ import annotations

import pandas as pd
import pytest
from slot_data import chronological_split, resolve_dataset_version, slot_frame

TARGET = "stage_h1"


def _frame() -> pd.DataFrame:
    stamps = pd.date_range("2015-09-01", periods=8, freq="h", tz="UTC")
    return pd.DataFrame(
        {
            "station_id": ["A"] * 4 + ["B"] * 4,
            "time_utc": list(stamps[:4]) + list(stamps[4:]),
            "stage_now": [1.0] * 8,
            TARGET: [1.1, None, 1.3, 1.4, None, 1.6, 1.7, 1.8],
        }
    )


def test_slot_frame_filters_missing_targets() -> None:
    rows, duplicates = slot_frame(_frame(), "A", TARGET)
    assert len(rows) == 3
    assert rows[TARGET].notna().all()
    assert duplicates == 0


def test_slot_frame_counts_duplicate_keys() -> None:
    frame = _frame()
    duplicated = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    rows, duplicates = slot_frame(duplicated, "A", TARGET)
    assert duplicates == 1
    assert len(rows) == 4


def test_slot_frame_keeps_other_stations() -> None:
    assert slot_frame(_frame(), "B", TARGET)[0]["station_id"].eq("B").all()


def test_chronological_split_keeps_time_order() -> None:
    frame = _frame()
    frame = frame[frame["station_id"] == "A"]
    inner, holdout = chronological_split(frame, fraction=0.25, min_rows=1)
    assert holdout is not None
    assert inner["time_utc"].max() < holdout["time_utc"].min()


def test_chronological_split_skips_small_frames() -> None:
    frame = _frame().iloc[:2]
    inner, holdout = chronological_split(frame, min_rows=200)
    assert holdout is None
    assert len(inner) == 2


def test_resolve_dataset_version_joins_incremental_writes() -> None:
    frame = pd.DataFrame({"dataset_version": ["g1-b", None, "g1-a", "g1-b"]})
    assert resolve_dataset_version(frame) == "g1-a+g1-b"


def test_resolve_dataset_version_rejects_missing() -> None:
    with pytest.raises(RuntimeError):
        resolve_dataset_version(pd.DataFrame({"dataset_version": [None]}))
