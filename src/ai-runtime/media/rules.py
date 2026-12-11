# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §1a U3, U5, U8, §2a, §6.1 (WC218-R003, R004, R006, R012, R019)
# Constitutional basis: C-058, C-061, C-062
"""The rule sets of the media gateway are data: versioned JSON beside this file, loaded and checked here, never constants in code."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

RULES_DIR = Path(__file__).parent / "rule_sets"


class RuleSetError(ValueError):
    """A rule set that is missing, malformed or weaker than the Founder's floor."""


def load_rule_set(name: str, directory: Path | None = None) -> dict[str, Any]:
    path = (directory or RULES_DIR) / f"{name}.v1.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RuleSetError(f"rule set {name} cannot be read") from error
    if not isinstance(data, dict) or not isinstance(data.get("version"), str) or not isinstance(data.get("ruleSet"), str):
        raise RuleSetError(f"rule set {name} has no ruleSet and version")
    return data


def _positive(data: Mapping[str, Any], key: str) -> int:
    value = data.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise RuleSetError(f"{key} must be a positive integer")
    return value


def _ratio(data: Mapping[str, Any], key: str) -> tuple[int, int]:
    value = data.get(key)
    if not (isinstance(value, list) and len(value) == 2 and all(isinstance(n, int) and n > 0 for n in value)):
        raise RuleSetError(f"{key} must be two positive integers")
    return value[0], value[1]


@dataclass(frozen=True)
class OutputRules:
    version: str
    max_bytes: int
    stored_max_bytes: int
    min_width: int
    max_width: int
    aspect_min: tuple[int, int]
    aspect_max: tuple[int, int]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> OutputRules:
        if data.get("format") != "JPEG" or data.get("colourSpace") != "sRGB":
            raise RuleSetError("output must be JPEG in sRGB")
        return cls(
            version=str(data["version"]),
            max_bytes=_positive(data, "maxBytes"),
            stored_max_bytes=_positive(data, "storedMaxBytes"),
            min_width=_positive(data, "minWidth"),
            max_width=_positive(data, "maxWidth"),
            aspect_min=_ratio(data, "aspectMin"),
            aspect_max=_ratio(data, "aspectMax"),
        )

    @classmethod
    def load(cls, directory: Path | None = None) -> OutputRules:
        return cls.from_dict(load_rule_set("media-output", directory))

    @property
    def byte_limit(self) -> int:
        """The stored bytes are the scanned bytes, so the stricter of Meta's limit and the scanner's governs."""
        return min(self.max_bytes, self.stored_max_bytes)


@dataclass(frozen=True)
class LabelPlan:
    version: str
    producer: str
    visible_kinds: frozenset[str]
    visible_when_person_like: bool
    wording: str
    placement: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> LabelPlan:
        # FD-19: embedded provenance on every generated asset, and the owner cannot remove a visible label. A weaker plan is refused.
        visible = data.get("visible")
        if (
            data.get("metadataAlways") is not True
            or not isinstance(visible, Mapping)
            or visible.get("ownerCanRemove") is not False
        ):
            raise RuleSetError("the label plan must embed metadata always and must not let the owner remove a visible label")
        kinds = visible.get("kinds")
        if not isinstance(kinds, list) or not all(isinstance(kind, str) for kind in kinds):
            raise RuleSetError("visible.kinds must be a list of kinds")
        wording, placement, producer = data.get("wording"), data.get("placement"), data.get("producer")
        if not (isinstance(wording, str) and isinstance(placement, str) and isinstance(producer, str) and wording and producer):
            raise RuleSetError("the label plan needs a producer, wording and placement")
        return cls(
            version=str(data["version"]),
            producer=producer,
            visible_kinds=frozenset(kinds),
            visible_when_person_like=visible.get("whenPersonLike") is True,
            wording=wording,
            placement=placement,
        )

    @classmethod
    def load(cls, directory: Path | None = None) -> LabelPlan:
        return cls.from_dict(load_rule_set("ai-label", directory))

    def visible_required(self, kind: str, person_like: bool) -> bool:
        return kind in self.visible_kinds or (self.visible_when_person_like and person_like)


@dataclass(frozen=True)
class VendorRow:
    kind: str
    provider: str
    model: str
    adapter: str
    enabled: bool
    retires_on: date | None
    processing_region: str
    component: str


@dataclass(frozen=True)
class VendorRegistry:
    version: str
    rows: tuple[VendorRow, ...]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> VendorRegistry:
        rows = []
        for raw in data.get("rows", []):
            try:
                retires = raw.get("retiresOn")
                rows.append(
                    VendorRow(
                        kind=str(raw["kind"]),
                        provider=str(raw["provider"]),
                        model=str(raw["model"]),
                        adapter=str(raw["adapter"]),
                        enabled=raw["enabled"] is True,
                        retires_on=date.fromisoformat(retires) if retires else None,
                        processing_region=str(raw["processingRegion"]),
                        component=str(raw["component"]),
                    )
                )
            except (KeyError, TypeError, ValueError, AttributeError) as error:
                raise RuleSetError("a vendor registry row is malformed") from error
        return cls(version=str(data["version"]), rows=tuple(rows))

    @classmethod
    def load(cls, directory: Path | None = None) -> VendorRegistry:
        return cls.from_dict(load_rule_set("vendor-registry", directory))

    def resolve(self, kind: str, today: date, model: str | None = None) -> VendorRow | None:
        """The enabled, unretired row for a kind (and a model when one is named); None is `vendor_not_enabled` (GE-R024, GE-R014)."""
        for row in self.rows:
            if row.kind != kind or not row.enabled:
                continue
            if model is not None and row.model != model:
                continue
            if row.retires_on is not None and today >= row.retires_on:
                continue
            return row
        return None


@dataclass(frozen=True)
class PromptLayer:
    version: str
    layer: str
    max_theme_length: int
    refusals: tuple[tuple[str, tuple[re.Pattern[str], ...]], ...]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PromptLayer:
        try:
            refusals = tuple((str(rule["code"]), tuple(re.compile(p, re.I) for p in rule["patterns"])) for rule in data["refuse"])
            return cls(str(data["version"]), str(data["layer"]), int(data["maxThemeLength"]), refusals)
        except (KeyError, TypeError, ValueError, re.error) as error:
            raise RuleSetError("the image prompt layer is malformed") from error

    @classmethod
    def load(cls, directory: Path | None = None) -> PromptLayer:
        return cls.from_dict(load_rule_set("image-prompt-layer", directory))

    def screen(self, theme: str, style: str) -> str | None:
        """The code of the first refusal the brief's text trips, or None. Brief text is untrusted data (C-062)."""
        text = f"{theme} {style}"
        for code, patterns in self.refusals:
            if any(pattern.search(text) for pattern in patterns):
                return code
        return None

    def compose(self, theme: str, style: str, aspect: str) -> str:
        clean = re.sub(r"[\x00-\x1f\x7f]", " ", theme)[: self.max_theme_length].strip()
        return f"{self.layer}\nTheme: {clean}\nStyle: {style}\nAspect ratio: {aspect}"


@dataclass(frozen=True)
class RetentionRules:
    version: str
    draft_discarded_days: int
    relationship_tail_days: int

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RetentionRules:
        return cls(
            version=str(data["version"]),
            draft_discarded_days=_positive(data, "draftDiscardedDays"),
            relationship_tail_days=_positive(data, "relationshipTailDays"),
        )

    @classmethod
    def load(cls, directory: Path | None = None) -> RetentionRules:
        return cls.from_dict(load_rule_set("retention", directory))


@dataclass(frozen=True)
class ScannerRules:
    version: str
    region: str
    api_version: str
    image_max_bytes: int
    image_min_pixels: int
    image_max_pixels: int
    block_severity: int
    categories: tuple[str, ...]
    attempts: int
    attempt_timeout: float
    backoff: tuple[float, ...]
    breaker_threshold: int
    breaker_cooldown: float
    health_ttl: float

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ScannerRules:
        try:
            return cls(
                version=str(data["version"]),
                region=str(data["region"]),
                api_version=str(data["apiVersion"]),
                image_max_bytes=_positive(data, "imageMaxBytes"),
                image_min_pixels=_positive(data, "imageMinPixels"),
                image_max_pixels=_positive(data, "imageMaxPixels"),
                block_severity=int(data["blockSeverity"]),
                categories=tuple(str(c) for c in data["categories"]),
                attempts=_positive(data, "attemptsPerCall"),
                attempt_timeout=float(data["attemptTimeoutSeconds"]),
                backoff=tuple(float(s) for s in data["backoffSeconds"]),
                breaker_threshold=_positive(data, "breakerFailureThreshold"),
                breaker_cooldown=float(data["breakerCooldownSeconds"]),
                health_ttl=float(data["healthTtlSeconds"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise RuleSetError("the scanner rules are malformed") from error

    @classmethod
    def load(cls, directory: Path | None = None) -> ScannerRules:
        return cls.from_dict(load_rule_set("scanner", directory))


@dataclass(frozen=True)
class PrintSize:
    size_id: str
    width: float
    height: float


@dataclass(frozen=True)
class PrintProduct:
    product: str
    unit: str
    default: str | None
    bleed_mm: float | None
    safe_zone_mm: tuple[float, float] | None
    dpi: int | None
    ppi: tuple[int, int] | None
    colour: str
    sizes: Mapping[str, PrintSize]
    printer_margin: str | None


@dataclass(frozen=True)
class PrintPresets:
    version: str
    export_route_built: bool
    products: Mapping[str, PrintProduct]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PrintPresets:
        products: dict[str, PrintProduct] = {}
        try:
            for name, raw in data["products"].items():
                sizes = {key: PrintSize(key, float(value[0]), float(value[1])) for key, value in raw["sizes"].items()}
                safe = raw.get("safeZoneMm")
                ppi = raw.get("ppi")
                products[name] = PrintProduct(
                    product=name,
                    unit=str(raw["unit"]),
                    default=raw.get("default"),
                    bleed_mm=None if raw.get("bleedMm") is None else float(raw["bleedMm"]),
                    safe_zone_mm=None if safe is None else (float(safe[0]), float(safe[1])),
                    dpi=raw.get("dpi"),
                    ppi=None if ppi is None else (int(ppi[0]), int(ppi[1])),
                    colour=str(raw["colour"]),
                    sizes=sizes,
                    printer_margin=raw.get("printerMargin"),
                )
            return cls(str(data["version"]), data.get("printExportRouteBuilt") is True, products)
        except (KeyError, TypeError, ValueError, IndexError, AttributeError) as error:
            raise RuleSetError("the print presets are malformed") from error

    @classmethod
    def load(cls, directory: Path | None = None) -> PrintPresets:
        return cls.from_dict(load_rule_set("print-presets", directory))
