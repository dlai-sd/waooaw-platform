"""The business profile: four dimensions, ratings as ranges on a 0 to 5 scale, evidence counts, the leak and the confidence, from signals read."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.6 (WC220-R024)
# Implements: work-contracts/WC-220-ai-native-trial.md (R047: the dimensions are the agent's declaration, as pack data)
# Constitutional basis: C-001, C-059, C-101
#
# Reused: `goal_data` (the pack's dimensions and rating words, the ladder's confidence bands), `puzzle.plain_text` (inert text). Deterministic
# code, never the model, decides every rating. A signal not read counts from the bottom to the top of the scale (live only, R058): the
# range narrows only as signals are read, and a rating is never invented.

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from .goal_data import load_ladder
from .puzzle import plain_text

MAX_SIGNALS = 40


def clean_readings(pack: Mapping[str, Any], readings: Any) -> dict[str, dict[str, Any]]:
    """The signal readings the caller passes (from public pages or a connection), kept only when they name a signal of the pack and carry a
    rating on the scale; evidence text is made inert. Anything else is dropped, never repaired."""
    scale = int(pack["profile"]["scaleMax"])
    known = {s["signalId"] for dimension in pack["profile"]["dimensions"] for s in dimension["signals"]}
    kept: dict[str, dict[str, Any]] = {}
    for reading in readings[:MAX_SIGNALS] if isinstance(readings, Sequence) and not isinstance(readings, (str, bytes)) else []:
        if (
            isinstance(reading, Mapping)
            and reading.get("signalId") in known
            and isinstance(reading.get("rating"), int)
            and not isinstance(reading["rating"], bool)
            and 0 <= reading["rating"] <= scale
        ):
            kept[reading["signalId"]] = {
                "rating": reading["rating"],
                "evidence": plain_text(reading["evidence"], 240) if isinstance(reading.get("evidence"), str) and reading["evidence"].strip() else None,
                "source": plain_text(reading["source"], 80) if isinstance(reading.get("source"), str) and reading["source"].strip() else None,
                "asOf": plain_text(reading["asOf"], 32) if isinstance(reading.get("asOf"), str) and reading["asOf"].strip() else None,
                "evidenceRef": plain_text(reading["evidenceRef"], 64) if isinstance(reading.get("evidenceRef"), str) else None,
            }
    return kept


def rating_words(pack: Mapping[str, Any], low: int, high: int) -> str:
    words = pack["profile"]["ratingWords"]
    return words[low] if low == high else f"{words[low]} to {words[high]}"


def confidence_word(share_read: float) -> str:
    """How much of the picture was read decides the word (bands are provisional data until pilots, OI-5.2)."""
    bands = load_ladder()["confidenceBands"]
    if share_read >= bands["fairlySureAtOrAboveShareRead"]:
        return "FAIRLY_SURE"
    return "POSSIBLE" if share_read >= bands["possibleAtOrAboveShareRead"] else "NOT_SURE_YET"


def compute_profile(pack: Mapping[str, Any], readings: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Per dimension: the rating range, the evidence counts (read from outside, need a connection, read through a connection) and each
    signal; then the overall level, the leak and the confidence. Pure and deterministic."""
    scale = int(pack["profile"]["scaleMax"])
    unknown = pack["profile"]["unknownSignal"]
    dimensions: list[dict[str, Any]] = []
    total = read_total = 0
    for dimension in pack["profile"]["dimensions"]:
        signals: list[dict[str, Any]] = []
        known_sum = unread = 0
        counts = {"outside": 0, "inside": 0, "connected": 0}
        for signal in dimension["signals"]:
            reading = readings.get(signal["signalId"])
            total += 1
            if reading:
                read_total += 1
                known_sum += reading["rating"]
                counts["outside" if signal["mode"] == "OUTSIDE" else "connected"] += 1
            else:
                unread += 1
                if signal["mode"] == "INSIDE":
                    counts["inside"] += 1
            signals.append({"signal": signal, "reading": reading})
        count = len(dimension["signals"])
        read = count - unread
        low = high = None
        if read:
            low = min(scale, math.floor((known_sum + unread * unknown["low"]) / count + 1e-9))
            high = min(scale, math.ceil((known_sum + unread * unknown["high"]) / count - 1e-9))
        dimensions.append(
            {"dimension": dimension, "low": low, "high": high, "counts": counts, "signals": signals, "read": read, "total": count}
        )
    rated = [d for d in dimensions if d["low"] is not None]
    level = None
    if rated:
        level = {
            "low": round(sum(d["low"] for d in rated) / len(rated)),
            "high": round(sum(d["high"] for d in rated) / len(rated)),
        }
    share = read_total / total if total else 0.0
    leak = None
    if rated:
        worst = min(rated, key=lambda d: (d["high"], d["low"], [x["dimension"]["dimensionId"] for x in dimensions].index(d["dimension"]["dimensionId"])))
        leak = worst["dimension"]["dimensionId"]
    return {"dimensions": dimensions, "level": level, "leak": leak, "confidence": confidence_word(share), "shareRead": round(share, 3)}


__all__ = ["clean_readings", "compute_profile", "confidence_word", "rating_words"]
