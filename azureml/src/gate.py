"""Champion promotion rules.

A slot always keeps one champion. The first candidate that passes technical
validation becomes the champion. Later candidates only replace it when they
beat the champion's MAE on the same evaluation fingerprint.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

PROMOTE = "promote"
KEEP = "keep"
SKIP = "skip"
RESCORE = "rescore"

BOOTSTRAP = "bootstrap"
REBASE = "rebase"
BEAT_CHAMPION = "beat_champion"
CHAMPION_HOLDS = "champion_holds"
CHAMPION_UNSCORABLE = "champion_unscorable"
FINGERPRINT_MISMATCH = "fingerprint_mismatch"
CHAMPION_METRIC_MISSING = "champion_metric_missing"
INSUFFICIENT = "insufficient_evaluation_data"
DUPLICATE_KEYS = "duplicate_evaluation_keys"
INVALID_METRIC = "invalid_metric"


@dataclass(frozen=True)
class Champion:
    version: str | None
    mae: float | None
    fingerprint: str | None
    protocol_version: str | None


@dataclass(frozen=True)
class Decision:
    action: str
    reason: str
    replaces_champion: bool


def decide(
    candidate_mae: float,
    rows: int,
    min_rows: int,
    champion: Champion | None,
    fingerprint: str | None,
    protocol_version: str,
    duplicates: int = 0,
) -> Decision:
    if duplicates:
        return Decision(SKIP, DUPLICATE_KEYS, False)
    if rows < min_rows:
        return Decision(SKIP, INSUFFICIENT, False)
    if candidate_mae is None or not math.isfinite(float(candidate_mae)):
        return Decision(SKIP, INVALID_METRIC, False)

    if champion is None or not champion.version:
        return Decision(PROMOTE, BOOTSTRAP, True)
    if champion.protocol_version != protocol_version:
        return Decision(PROMOTE, REBASE, True)
    if not champion.fingerprint or champion.fingerprint != fingerprint:
        return Decision(RESCORE, FINGERPRINT_MISMATCH, False)
    if champion.mae is None or not math.isfinite(float(champion.mae)):
        return Decision(RESCORE, CHAMPION_METRIC_MISSING, False)
    if float(candidate_mae) < float(champion.mae):
        return Decision(PROMOTE, BEAT_CHAMPION, True)
    return Decision(KEEP, CHAMPION_HOLDS, False)


def unscorable() -> Decision:
    """A champion that cannot be scored is never replaced automatically."""
    return Decision(SKIP, CHAMPION_UNSCORABLE, False)
