"""Evaluation protocols for the hydrology pipeline.

A protocol fixes which dates may be used for training, which window is used
to choose the champion, and which window, if any, is reserved for the final
report. The manifest is versioned in git; every run records the protocol
version and its hash so a model can be reconstructed later.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import yaml

FIXED = "fixed"
BOUNDED_EXPANDING = "bounded_expanding"


class ProtocolError(RuntimeError):
    """Raised when a manifest or protocol request is not usable."""


@dataclass(frozen=True)
class Window:
    """Inclusive date window."""

    start: date
    end: date

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    def contains(self, value: date) -> bool:
        return self.start <= value <= self.end

    def overlaps(self, other: Window) -> bool:
        return self.start <= other.end and other.start <= self.end

    def as_dict(self) -> dict[str, str]:
        return {"start": self.start.isoformat(), "end": self.end.isoformat()}


@dataclass(frozen=True)
class Protocol:
    version: str
    mode: str
    train: Window
    selection: Window
    final_test: Window | None
    maturity_days: int
    min_rows_per_slot: int
    manifest_hash: str
    data_start: date | None = None
    data_end: date | None = None

    def tags(self) -> dict[str, str]:
        tags = {
            "protocol_version": self.version,
            "protocol_mode": self.mode,
            "protocol_hash": self.manifest_hash,
            "train_start": self.train.start.isoformat(),
            "train_end": self.train.end.isoformat(),
            "selection_start": self.selection.start.isoformat(),
            "selection_end": self.selection.end.isoformat(),
            "maturity_days": str(self.maturity_days),
            "min_rows_per_slot": str(self.min_rows_per_slot),
        }
        if self.final_test:
            tags["final_test_start"] = self.final_test.start.isoformat()
            tags["final_test_end"] = self.final_test.end.isoformat()
        return tags


def load_manifest(path: str | Path) -> dict[str, Any]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("protocols"), dict):
        raise ProtocolError("manifest must contain a protocols mapping")
    return data


def canonical_hash(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def protocol_hash(entry: dict[str, Any]) -> str:
    """Hash of one protocol entry.

    Adding another protocol to the manifest must not change this hash,
    otherwise champion history would be invalidated for no reason.
    """
    return canonical_hash(entry)


def file_hash(manifest: dict[str, Any]) -> str:
    return canonical_hash(manifest)


def _as_date(value: Any, field: str) -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise ProtocolError(f"{field} is not an ISO date: {value!r}") from exc


def _window(section: Any, name: str) -> Window:
    if not isinstance(section, dict):
        raise ProtocolError(f"{name} must be a mapping with start and end")
    try:
        start = _as_date(section["start"], f"{name}.start")
        end = _as_date(section["end"], f"{name}.end")
    except KeyError as exc:
        raise ProtocolError(f"{name} needs start and end") from exc
    if end < start:
        raise ProtocolError(f"{name} ends before it starts")
    return Window(start, end)


def _validate_layout(train: Window, selection: Window, final_test: Window | None) -> None:
    if train.overlaps(selection):
        raise ProtocolError("train overlaps selection")
    if final_test is not None:
        if train.overlaps(final_test):
            raise ProtocolError("train overlaps final_test")
        if selection.overlaps(final_test):
            raise ProtocolError("selection overlaps final_test")
        if final_test.start < selection.end:
            raise ProtocolError("final_test must come after selection")


def _validate_inside(window: Window, data_start: date, data_end: date, name: str) -> None:
    if window.start < data_start or window.end > data_end:
        raise ProtocolError(f"{name} is outside the declared data snapshot")


def _resolve_fixed(entry: dict[str, Any], version: str, mhash: str) -> Protocol:
    train = _window(entry.get("train"), "train")
    selection = _window(entry.get("selection"), "selection")
    final_test = _window(entry["final_test"], "final_test") if entry.get("final_test") else None
    _validate_layout(train, selection, final_test)
    data = entry.get("data") or {}
    data_start = _as_date(data["start"], "data.start") if data.get("start") else None
    data_end = _as_date(data["end"], "data.end") if data.get("end") else None
    if data_start and data_end:
        if data_end < data_start:
            raise ProtocolError("data snapshot ends before it starts")
        _validate_inside(train, data_start, data_end, "train")
        _validate_inside(selection, data_start, data_end, "selection")
        if final_test:
            _validate_inside(final_test, data_start, data_end, "final_test")
    maturity = int(entry.get("maturity_days", 0))
    min_rows = int(entry.get("min_rows_per_slot", 300))
    if maturity < 0 or min_rows < 1:
        raise ProtocolError("maturity_days must be >= 0 and min_rows_per_slot >= 1")
    return Protocol(
        version=version,
        mode=FIXED,
        train=train,
        selection=selection,
        final_test=final_test,
        maturity_days=maturity,
        min_rows_per_slot=min_rows,
        manifest_hash=mhash,
        data_start=data_start,
        data_end=data_end,
    )


def _resolve_bounded_expanding(
    entry: dict[str, Any],
    version: str,
    mhash: str,
    data_start: date,
    data_end: date,
) -> Protocol:
    anchor_mode = entry.get("anchor", "mature_max_date")
    if anchor_mode != "mature_max_date":
        raise ProtocolError(f"unsupported anchor {anchor_mode!r}")
    maturity = int(entry.get("maturity_days", 3))
    selection_days = int(entry.get("selection_days", 21))
    train_cfg = entry.get("train") or {}
    min_days = int(train_cfg.get("min_days", 90))
    max_days = int(train_cfg.get("max_days", 730))
    min_rows = int(entry.get("min_rows_per_slot", 300))
    if maturity < 0 or min_rows < 1:
        raise ProtocolError("maturity_days must be >= 0 and min_rows_per_slot >= 1")
    if selection_days < 1 or min_days < 1 or max_days < min_days:
        raise ProtocolError("invalid selection or training window sizes")

    anchor = data_end - timedelta(days=maturity)
    if anchor < data_start:
        raise ProtocolError("data is younger than the maturity offset")

    selection_end = anchor
    selection_start = selection_end - timedelta(days=selection_days - 1)
    train_end = selection_start - timedelta(days=1)
    train_start = max(data_start, train_end - timedelta(days=max_days - 1))
    if train_end < train_start:
        raise ProtocolError("no room for a training window before selection")

    train = Window(train_start, train_end)
    selection = Window(selection_start, selection_end)
    if train.days < min_days:
        raise ProtocolError(
            f"training window has {train.days} days, protocol needs {min_days}"
        )
    _validate_layout(train, selection, None)
    return Protocol(
        version=version,
        mode=BOUNDED_EXPANDING,
        train=train,
        selection=selection,
        final_test=None,
        maturity_days=maturity,
        min_rows_per_slot=min_rows,
        manifest_hash=mhash,
        data_start=data_start,
        data_end=data_end,
    )


def resolve_protocol(
    version: str,
    manifest: dict[str, Any],
    data_start: date | None = None,
    data_end: date | None = None,
) -> Protocol:
    protocols = manifest["protocols"]
    if version not in protocols:
        raise ProtocolError(f"unknown protocol {version!r}")
    entry = protocols[version]
    mode = entry.get("mode")
    mhash = protocol_hash(entry)
    if mode == FIXED:
        return _resolve_fixed(entry, version, mhash)
    if mode == BOUNDED_EXPANDING:
        if data_start is None or data_end is None:
            raise ProtocolError("bounded_expanding needs data_start and data_end")
        return _resolve_bounded_expanding(entry, version, mhash, data_start, data_end)
    raise ProtocolError(f"unsupported protocol mode {mode!r}")
