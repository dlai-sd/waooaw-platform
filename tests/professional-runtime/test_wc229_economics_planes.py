"""WD-54: WAOOAW's commercial economics and the customer's business economics are separate planes (data contracts, terminology, calculations, visibility). Their only crossing is
the hire fee. The customer plane never applies WAOOAW's margin threshold and never exposes a commercial-plane term."""

import ast
import inspect
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLANES = json.loads((ROOT / "architecture/reference/economics-planes.v1.json").read_text(encoding="utf-8"))
COMMERCIAL = set(PLANES["commercialControlPlane"]["terms"])
CUSTOMER = set(PLANES["customerProfessionalIntelligencePlane"]["terms"])
DMA = ROOT / "src/digital-marketing-agent"
CUSTOMER_SOURCES = [*(DMA / "digital_marketing").glob("*.py"), *(ROOT / "src/professional-runtime/intelligence").glob("*.py")]
COMMERCIAL_MODULES = ("payment", "meter", "pricing", "wallet", "markup", "invoicing", "reconciliation", "spend_chain", "credit")


def test_the_two_planes_share_no_term_and_the_hire_fee_is_the_only_crossing() -> None:
    assert not COMMERCIAL & CUSTOMER
    assert [c["item"] for c in PLANES["crossings"]] == ["hire_fee"]


def test_no_commercial_plane_term_appears_in_any_customer_facing_payload_schema() -> None:
    for schema in (DMA / "contracts/proposal-payloads").glob("*.json"):
        text = schema.read_text(encoding="utf-8").lower()
        assert not [term for term in COMMERCIAL if term in text], schema.name


def test_no_customer_plane_module_mentions_a_commercial_plane_term_or_imports_a_commercial_module() -> None:
    for path in CUSTOMER_SOURCES:
        source = path.read_text(encoding="utf-8")
        assert not [term for term in COMMERCIAL if term in source.lower()], path.name
        for node in ast.walk(ast.parse(source)):
            names = (
                [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            assert not [n for n in names if n.split(".")[0] in COMMERCIAL_MODULES and not n.startswith(".")], (path.name, names)


def test_the_commercial_plane_does_not_import_the_customer_plane() -> None:
    for path in (ROOT / "src/billing-engine").rglob("*.py"):
        if "generated" in path.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = (
                [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            assert not [n for n in names if n.split(".")[0] in ("digital_marketing", "intelligence")], (path.name, names)


def test_no_customer_plane_line_applies_a_sixty_percent_margin_threshold() -> None:
    pattern = re.compile(r"margin[^\n]*(?<![\d.])(0?\.6|60)(?![\d])|(?<![\d.])(0?\.6|60)(?![\d])[^\n]*margin", re.I)
    for path in CUSTOMER_SOURCES:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            assert not pattern.search(line), (path.name, number, line.strip())


def test_the_customer_envelope_takes_only_customer_figures_and_its_result_does_not_change_kind_across_the_internal_threshold() -> (
    None
):
    import sys

    sys.path.insert(0, str(DMA))
    from digital_marketing.economics_envelope import build_envelope

    assert list(inspect.signature(build_envelope).parameters) == ["budget", "fee", "price", "cost", "baseline_sales", "evidence"]
    below = build_envelope(10000, 4000, 1000, 590, 30, [])  # contribution margin 41 percent
    above = build_envelope(10000, 4000, 1000, 390, 30, [])  # contribution margin 61 percent
    assert set(below) == set(above) and below["unknown"] == above["unknown"] == []
    assert below["contributionMarginPercent"] == 41.0 and above["contributionMarginPercent"] == 61.0
    assert not any(term in json.dumps(below).lower() for term in COMMERCIAL)
