"""Pure data helpers for per-slot training.

Kept separate from train.py so the target filtering and the chronological
split can be tested without MLflow, LightGBM, or Azure.
"""

from __future__ import annotations

import pandas as pd

MIN_SLOT_TRAIN_ROWS = 200
INNER_VALIDATION_FRACTION = 0.1


def slot_frame(
    frame: pd.DataFrame, station: str, target: str
) -> tuple[pd.DataFrame, int]:
    """Rows for one station and one target, with missing targets removed.

    A slot is a single horizon, so station plus timestamp identifies a row.
    The horizon is still part of the evaluation fingerprint contract.
    """
    part = frame[frame["station_id"] == station].copy()
    part = part[part[target].notna()]
    duplicates = int(part.duplicated(["station_id", "time_utc"]).sum())
    return part, duplicates


def chronological_split(
    frame: pd.DataFrame,
    fraction: float = INNER_VALIDATION_FRACTION,
    min_rows: int = MIN_SLOT_TRAIN_ROWS,
) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """Split one slot by time, keeping the newest part for early stopping.

    The holdout never comes from the selection window; it is carved out of
    the training window only.
    """
    if len(frame) < min_rows * 4:
        return frame, None
    cutoff = frame["time_utc"].quantile(1 - fraction)
    inner = frame[frame["time_utc"] < cutoff]
    holdout = frame[frame["time_utc"] >= cutoff]
    if len(inner) < min_rows or holdout.empty:
        return frame, None
    return inner, holdout
