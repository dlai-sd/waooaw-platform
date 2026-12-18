"""Layered benchmark data of a domain pack as dated context evidence only: the general layer, the domain layer over it, and the one customer line."""

# Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md §6.4a (WC220-R066, WC220-R003, WC220-R022)
# Constitutional basis: C-001, C-059, C-101
#
# Reused: `puzzle.load_pack_file` (the packaged pack files; a test can replace the loader and so add a domain with no code change),
# `puzzle.merge_overlay`, `goal_data.text`. A benchmark is context (D14, Amendment A3): its source, url, retrievedOn and licence are shown
# beside one short context line, and the customer line appears only where a reason cites a contextual item. Nothing here reads a value, builds
# a prior, a range or a figure, or feeds any number: the data files hold sources, not inputs.

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from .goal_data import GoalDataInvalid
from .puzzle import GENERAL_DOMAIN, PuzzleDeclarationInvalid, load_pack_file, merge_overlay, plain_text

SCHEMA = "waooaw.domain-pack-benchmarks/v1"
LAYERS = ("general", "domain")
CLASSES = ("observed", "owner_confirmed", "benchmark", "assumed")
USE_AS = ("context", "unknown")
STATED_FIELDS = ("source", "url", "retrievedOn", "licence", "class", "useAs", "classLabel")
MAXIMUM_CONTEXT = 3
MAXIMUM_LINE_WORDS = 30
_ISO_DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_ITEM_ID = re.compile(r"^[a-z][a-z0-9_]{2,63}$")
_DIGIT = re.compile(r"\d")


def _fail(code: str) -> None:
    raise GoalDataInvalid(code)


def _plain(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_item(item: Any) -> dict[str, Any]:
    """R066: a stated item has source, url, retrievedOn, licence, class and useAs context; anything else is UNKNOWN with its reason. A
    context line has no digit, so no figure can reach an owner through it."""
    if not isinstance(item, Mapping) or not _ITEM_ID.fullmatch(str(item.get("itemId", ""))):
        _fail("BENCHMARK_ITEM_INVALID")
    status = item.get("status")
    if status == "UNKNOWN":
        if item.get("value") is not None or not _plain(item.get("unknownReason")) or item.get("useAs") != "unknown":
            _fail("BENCHMARK_UNKNOWN_NOT_MARKED")
        if not _ISO_DATE.fullmatch(str(item.get("retrievedOn", ""))):
            _fail("BENCHMARK_UNKNOWN_NOT_DATED")
        return dict(item)
    if status != "KNOWN":
        _fail("BENCHMARK_STATUS_INVALID")
    if not all(_plain(item.get(field)) for field in STATED_FIELDS):
        _fail("BENCHMARK_FIELD_MISSING")
    if item["class"] not in CLASSES or item["useAs"] not in USE_AS or item["useAs"] == "unknown" or item["classLabel"] != "contextual":
        _fail("BENCHMARK_CLASS_OR_USE_INVALID")
    if not _ISO_DATE.fullmatch(item["retrievedOn"]) or not item["url"].startswith("https://"):
        _fail("BENCHMARK_SOURCE_INVALID")
    line = item.get("contextLine")
    if line is not None and (not _plain(line) or _DIGIT.search(line) or len(line.split()) > MAXIMUM_LINE_WORDS):
        _fail("BENCHMARK_CONTEXT_LINE_INVALID")
    if line is not None and not item.get("rungs"):
        _fail("BENCHMARK_CONTEXT_RUNGS_MISSING")
    return dict(item)


def validate_layer(layer: Any) -> dict[str, Any]:
    """One layer file: the schema, the layer kind, and every item through the one item validator."""
    if not isinstance(layer, Mapping) or layer.get("schema") != SCHEMA or layer.get("layer") not in LAYERS:
        _fail("BENCHMARK_LAYER_INVALID")
    if (layer["layer"] == "general") != (layer.get("domain") == GENERAL_DOMAIN):
        _fail("BENCHMARK_LAYER_DOMAIN_MISMATCH")
    items = layer.get("items")
    if not isinstance(items, list):
        _fail("BENCHMARK_ITEMS_INVALID")
    for item in items:
        validate_item(item)
    ids = [item["itemId"] for item in items]
    if len(set(ids)) != len(ids):
        _fail("BENCHMARK_ITEM_NOT_UNIQUE")
    return dict(layer)


def _layer(domain: str) -> dict[str, Any] | None:
    try:
        return validate_layer(load_pack_file("benchmarks", domain))
    except PuzzleDeclarationInvalid as error:
        if str(error) == "PUZZLE_PACK_UNKNOWN":
            return None
        raise GoalDataInvalid("BENCHMARK_LAYER_UNREADABLE") from error


def load_benchmarks(domain: str = GENERAL_DOMAIN) -> dict[str, Any]:
    """The context a domain runs on: the general layer, with the domain's own layer over it. A domain item wins; where the domain layer has
    no item (or marks one UNKNOWN while the general layer has it stated) the general layer is read."""
    general = _layer(GENERAL_DOMAIN)
    if general is None:
        _fail("BENCHMARK_GENERAL_LAYER_MISSING")
    own = _layer(domain) if domain != GENERAL_DOMAIN else None
    items: dict[str, dict[str, Any]] = {item["itemId"]: {**item, "layer": "general"} for item in general["items"]}
    for item in (own or {}).get("items", []):
        current = items.get(item["itemId"])
        if item["status"] == "KNOWN" or current is None or current["status"] != "KNOWN":
            items[item["itemId"]] = {**item, "layer": "domain"}
    line = merge_overlay(general["customerLine"], (own or {}).get("customerLine") or {})
    if not _plain(line.get("key")) or not _plain(line.get("en")):
        _fail("BENCHMARK_CUSTOMER_LINE_MISSING")
    return {
        "domain": domain,
        "layers": ["general", *(["domain"] if own else [])],
        "items": items,
        "customerLine": line,
        "refusedSources": [*general.get("refusedSources", []), *(own or {}).get("refusedSources", [])],
    }


def customer_line(bench: Mapping[str, Any], language: str = "en") -> dict[str, str]:
    """The one short line shown wherever a contextual benchmark is cited. A Hindi or Marathi line is shown only once reviewed."""
    entry = bench["customerLine"]
    reviewed = (entry.get("translations") or {}).get(language, {}).get("status") == "REVIEWED"
    chosen = entry.get(language) if language != "en" and reviewed else None
    return {"key": entry["key"], "text": plain_text(chosen or entry["en"], 240)}


def context_items(bench: Mapping[str, Any], rung: str) -> list[dict[str, Any]]:
    """The stated contextual items that carry a context line for a rung of the goal ladder, in a stable order. Items are context only."""
    found = [
        item
        for item in bench["items"].values()
        if item["status"] == "KNOWN" and item.get("contextLine") and rung in item.get("rungs", [])
    ]
    return sorted(found, key=lambda item: item["itemId"])[:MAXIMUM_CONTEXT]


def benchmark_note(bench: Mapping[str, Any], cited: Sequence[str], language: str = "en") -> dict[str, Any] | None:
    """The customer line and the cited context items (source, url, retrievedOn, licence): present only where a reason cites a contextual item."""
    items = [bench["items"][item_id] for item_id in dict.fromkeys(cited) if item_id in bench["items"] and bench["items"][item_id]["status"] == "KNOWN"]
    if not items:
        return None
    line = customer_line(bench, language)
    return {
        "key": line["key"],
        "text": line["text"],
        "context": [
            {
                "itemId": item["itemId"][:32],
                "text": plain_text(item["contextLine"], 240),
                "source": plain_text(item["source"], 240),
                "url": item["url"][:200],
                "retrievedOn": item["retrievedOn"],
                "licence": plain_text(item["licence"], 240),
            }
            for item in items[:MAXIMUM_CONTEXT]
        ],
    }


__all__ = ["benchmark_note", "context_items", "customer_line", "load_benchmarks", "validate_item", "validate_layer"]
