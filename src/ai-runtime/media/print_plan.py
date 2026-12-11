# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §2a (print presets as data; WC218-R006)
# Constitutional basis: C-058
"""A print plan from rule-set data. Compute only: no file is made without a preset and the owner's confirmed size, and none is released until a print-export route exists."""

from __future__ import annotations

from dataclasses import dataclass

from media.rules import PrintPresets

PRINT_PRESET_MISSING = "print_preset_missing"
PRINT_SIZE_NOT_CONFIRMED = "print_size_not_confirmed"
_MM_PER_FOOT = 304.8


class PrintRefused(Exception):  # noqa: N818
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class PrintPlan:
    product: str
    size_id: str
    trim_mm: tuple[float, float]
    bleed_mm: float | None
    file_mm: tuple[float, float] | None
    safe_zone_mm: tuple[float, float] | None
    dpi: int | None
    ppi: tuple[int, int] | None
    colour: str
    printer_margin: str | None
    releasable: bool
    rule_set_version: str


def plan_print(presets: PrintPresets, *, product: str, size_id: str | None, confirmed_size_id: str | None) -> PrintPlan:
    """``size_id`` is the preset asked for; ``confirmed_size_id`` is the size the owner confirmed with her printer. They must be the same one."""
    spec = presets.products.get(product)
    preset = spec.sizes.get(size_id) if spec is not None and size_id is not None else None
    if spec is None or preset is None:
        raise PrintRefused(PRINT_PRESET_MISSING)
    if confirmed_size_id != preset.size_id:
        raise PrintRefused(PRINT_SIZE_NOT_CONFIRMED)
    scale = _MM_PER_FOOT if spec.unit == "ft" else 1.0
    trim = (round(preset.width * scale, 1), round(preset.height * scale, 1))
    bleed = spec.bleed_mm
    file_size = None if bleed is None else (round(trim[0] + 2 * bleed, 1), round(trim[1] + 2 * bleed, 1))
    return PrintPlan(
        product=product,
        size_id=preset.size_id,
        trim_mm=trim,
        bleed_mm=bleed,
        file_mm=file_size,
        safe_zone_mm=spec.safe_zone_mm,
        dpi=spec.dpi,
        ppi=spec.ppi,
        colour=spec.colour,
        printer_margin=spec.printer_margin,
        releasable=presets.export_route_built,
        rule_set_version=presets.version,
    )
