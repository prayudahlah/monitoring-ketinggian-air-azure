"""Evaluation fingerprints for champion comparison.

Two MAE values may only be compared when both were measured on the same
evaluation data. This module hashes the slot identity (station, timestamp,
horizon), the schema, and the actual feature and target values used by the
metric.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

KEY_COLUMNS = ("station_id", "time_utc")


def _sha(parts: Sequence[bytes]) -> str:
    digest = hashlib.sha256()
    for part in parts:
        digest.update(part)
    return digest.hexdigest()


def _key_bytes(frame: pd.DataFrame, horizon: int) -> bytes:
    station = frame["station_id"].astype(str).tolist()
    stamps = pd.to_datetime(frame["time_utc"], utc=True).astype("int64").tolist()
    return "".join(
        f"{sid}|{stamp}|{horizon}\n" for sid, stamp in zip(station, stamps)
    ).encode()


def _schema_bytes(columns: Sequence[str], horizon: int) -> bytes:
    return "|".join([*columns, f"horizon:{horizon}"]).encode()


def _content_bytes(frame: pd.DataFrame, columns: Sequence[str]) -> list[bytes]:
    blocks = []
    for column in columns:
        values = pd.to_numeric(frame[column], errors="coerce").to_numpy(dtype=np.float64)
        blocks.append(np.ascontiguousarray(values).tobytes())
    return blocks


def evaluation_fingerprint(
    frame: pd.DataFrame,
    feature_columns: Sequence[str],
    target_column: str,
    horizon: int,
    preprocessing_version: str,
    metrics_version: str,
) -> dict[str, Any]:
    required = [*KEY_COLUMNS, *feature_columns, target_column]
    missing = [column for column in required if column not in frame.columns]
    if missing:
        raise ValueError(f"missing columns for fingerprint: {missing}")

    ordered = frame.loc[:, required].sort_values(
        list(KEY_COLUMNS), kind="mergesort"
    ).reset_index(drop=True)

    stamps = pd.to_datetime(ordered["time_utc"], utc=True)
    columns = [*feature_columns, target_column]
    key_hash = _sha([_key_bytes(ordered, int(horizon))])
    schema_hash = _sha([_schema_bytes(required, int(horizon))])
    content_hash = _sha(_content_bytes(ordered, columns))

    payload: dict[str, Any] = {
        "rows": len(ordered),
        "first_time": stamps.min().isoformat() if len(ordered) else None,
        "last_time": stamps.max().isoformat() if len(ordered) else None,
        "keys": key_hash,
        "schema": schema_hash,
        "content": content_hash,
        "horizon": int(horizon),
        "preprocessing_version": preprocessing_version,
        "metrics_version": metrics_version,
        "feature_count": len(feature_columns),
        "target": target_column,
    }
    payload["fingerprint"] = _sha(
        [json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()]
    )
    return payload


def fingerprint_matches(left: dict[str, Any] | None, right: dict[str, Any] | None) -> bool:
    if not left or not right:
        return False
    return left.get("fingerprint") == right.get("fingerprint")
