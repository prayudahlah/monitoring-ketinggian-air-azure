from __future__ import annotations

import math

from gate import (
    BEAT_CHAMPION,
    BOOTSTRAP,
    CHAMPION_HOLDS,
    CHAMPION_UNSCORABLE,
    DUPLICATE_KEYS,
    FINGERPRINT_MISMATCH,
    INSUFFICIENT,
    KEEP,
    PROMOTE,
    REBASE,
    RESCORE,
    SKIP,
    Champion,
    decide,
    unscorable,
)

FP = "fingerprint-a"


def _champion(**overrides) -> Champion:
    values = {
        "version": "12",
        "mae": 0.020,
        "fingerprint": FP,
        "protocol_version": "v1",
    }
    values.update(overrides)
    return Champion(**values)


def test_first_candidate_bootstraps() -> None:
    decision = decide(0.030, rows=400, min_rows=300, champion=None, fingerprint=FP, protocol_version="v1")
    assert decision.action == PROMOTE
    assert decision.reason == BOOTSTRAP


def test_insufficient_rows_skips() -> None:
    decision = decide(0.010, rows=200, min_rows=300, champion=None, fingerprint=FP, protocol_version="v1")
    assert decision.action == SKIP
    assert decision.reason == INSUFFICIENT


def test_duplicate_keys_skip() -> None:
    decision = decide(
        0.010,
        rows=400,
        min_rows=300,
        champion=None,
        fingerprint=FP,
        protocol_version="v1",
        duplicates=2,
    )
    assert decision.action == SKIP
    assert decision.reason == DUPLICATE_KEYS


def test_non_finite_metric_skips() -> None:
    decision = decide(
        math.nan,
        rows=400,
        min_rows=300,
        champion=None,
        fingerprint=FP,
        protocol_version="v1",
    )
    assert decision.action == SKIP


def test_new_protocol_rebases() -> None:
    decision = decide(
        0.050,
        rows=400,
        min_rows=300,
        champion=_champion(protocol_version="pre_protocol"),
        fingerprint=FP,
        protocol_version="v1",
    )
    assert decision.action == PROMOTE
    assert decision.reason == REBASE


def test_fingerprint_mismatch_requests_rescore() -> None:
    decision = decide(
        0.010,
        rows=400,
        min_rows=300,
        champion=_champion(fingerprint="older"),
        fingerprint=FP,
        protocol_version="v1",
    )
    assert decision.action == RESCORE
    assert decision.reason == FINGERPRINT_MISMATCH


def test_missing_champion_metric_requests_rescore() -> None:
    decision = decide(
        0.010,
        rows=400,
        min_rows=300,
        champion=_champion(mae=None),
        fingerprint=FP,
        protocol_version="v1",
    )
    assert decision.action == RESCORE


def test_better_candidate_wins() -> None:
    decision = decide(
        0.010,
        rows=400,
        min_rows=300,
        champion=_champion(),
        fingerprint=FP,
        protocol_version="v1",
    )
    assert decision.action == PROMOTE
    assert decision.reason == BEAT_CHAMPION


def test_equal_candidate_keeps_champion() -> None:
    decision = decide(
        0.020,
        rows=400,
        min_rows=300,
        champion=_champion(),
        fingerprint=FP,
        protocol_version="v1",
    )
    assert decision.action == KEEP
    assert decision.reason == CHAMPION_HOLDS


def test_worse_candidate_keeps_champion() -> None:
    decision = decide(
        0.021,
        rows=400,
        min_rows=300,
        champion=_champion(),
        fingerprint=FP,
        protocol_version="v1",
    )
    assert decision.action == KEEP


def test_unscorable_never_promotes() -> None:
    decision = unscorable()
    assert decision.action == SKIP
    assert decision.reason == CHAMPION_UNSCORABLE
    assert decision.replaces_champion is False
