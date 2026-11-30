from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest
from protocol import (
    ProtocolError,
    Window,
    load_manifest,
    protocol_hash,
    resolve_protocol,
)

MANIFEST = Path(__file__).resolve().parents[1] / "src" / "holdout.yml"


def test_v1_windows_are_frozen() -> None:
    protocol = resolve_protocol("v1", load_manifest(MANIFEST))
    assert protocol.train == Window(date(2015, 7, 10), date(2015, 9, 25))
    assert protocol.selection == Window(date(2015, 9, 26), date(2015, 10, 10))
    assert protocol.final_test == Window(date(2015, 10, 11), date(2015, 10, 28))
    assert protocol.selection.days == 15
    assert protocol.final_test.days == 18


def test_v1_does_not_overlap() -> None:
    protocol = resolve_protocol("v1", load_manifest(MANIFEST))
    assert not protocol.train.overlaps(protocol.selection)
    assert not protocol.train.overlaps(protocol.final_test)
    assert not protocol.selection.overlaps(protocol.final_test)


def test_protocol_hash_is_stable_when_manifest_grows() -> None:
    manifest = load_manifest(MANIFEST)
    before = protocol_hash(manifest["protocols"]["v1"])
    manifest["protocols"]["v3"] = {"mode": "fixed"}
    after = protocol_hash(manifest["protocols"]["v1"])
    assert before == after


def test_protocol_hash_changes_when_window_changes() -> None:
    manifest = load_manifest(MANIFEST)
    before = protocol_hash(manifest["protocols"]["v1"])
    manifest["protocols"]["v1"]["selection"]["start"] = "2015-09-25"
    after = protocol_hash(manifest["protocols"]["v1"])
    assert before != after


def test_v2_is_bounded_expanding() -> None:
    protocol = resolve_protocol(
        "v2",
        load_manifest(MANIFEST),
        data_start=date(2014, 1, 1),
        data_end=date(2016, 12, 31),
    )
    assert protocol.selection == Window(date(2016, 12, 8), date(2016, 12, 28))
    assert protocol.selection.days == 21
    assert protocol.train.end == date(2016, 12, 7)
    assert protocol.train.start == date(2016, 12, 7) - timedelta(days=729)
    assert protocol.final_test is None
    assert protocol.maturity_days == 3


def test_v2_expands_until_cap_then_slides() -> None:
    manifest = load_manifest(MANIFEST)
    early = resolve_protocol(
        "v2", manifest, data_start=date(2015, 6, 26), data_end=date(2015, 10, 30)
    )
    assert early.train.start == date(2015, 6, 26)

    late = resolve_protocol(
        "v2", manifest, data_start=date(2014, 1, 1), data_end=date(2017, 6, 30)
    )
    assert late.train.days == 730


def test_v2_rejects_short_history() -> None:
    with pytest.raises(ProtocolError, match="training window has"):
        resolve_protocol(
            "v2",
            load_manifest(MANIFEST),
            data_start=date(2016, 12, 1),
            data_end=date(2016, 12, 31),
        )


def test_unknown_protocol_is_rejected() -> None:
    with pytest.raises(ProtocolError, match="unknown protocol"):
        resolve_protocol("v9", load_manifest(MANIFEST))
