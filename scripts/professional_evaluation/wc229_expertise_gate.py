# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R042 (P1.9: expertise assets are admitted by evidence, not by being present)
# Constitutional basis: C-059, C-101
"""Deterministic admission gate for a professional's expertise index. Read-only: no model, no network, no spend, nothing written.

An asset reaches customers only when its review status is one the professional's declaration lists. This gate makes that status honest: REVIEWED needs a
recorded independent review (who, when, and an evidence file that exists), an asset's pinned digest must match its text, its applicability block (jurisdiction,
business type, dates, level) must be well formed, a regulated asset needs a compliance-level scope and a review-by date, and a declaration may list only
REVIEWED. Authoring an asset and reviewing it are different acts; this gate cannot be satisfied by the author alone.

Usage (Docker runner): python -m professional_evaluation.wc229_expertise_gate --index INDEX --layers DIR --declaration FILE [--root REPO]"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from intelligence.skill_expertise import SCHEMA, _applicability, digest_of, section_text

STATUSES = ("DRAFT_NOT_REVIEWED", "REVIEWED")
ADMITTING = "REVIEWED"


def check(index_file: Path, layers: Path, declaration_file: Path | None, root: Path) -> list[str]:
    """Every reason the index may not be relied on, as `SKILL: CODE` lines; empty when the gate passes."""
    findings: list[str] = []
    try:
        document = json.loads(index_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ["INDEX: UNREADABLE"]
    if not isinstance(document, dict) or document.get("schema") != SCHEMA:
        return ["INDEX: SCHEMA"]
    seen: set[str] = set()
    register = _load_sources(index_file)
    for item in document.get("skills", ()):
        skill = str(item.get("skillId", "")) if isinstance(item, dict) else ""
        if not skill or skill in seen:
            findings.append(f"{skill or '?'}: SKILL_ID_MISSING_OR_DUPLICATE")
            continue
        seen.add(skill)
        findings.extend(_asset_findings(skill, item, layers, root, register))
    packs: set[str] = set()
    for item in document.get("sharedPacks", ()):
        pack = str(item.get("packId", "")) if isinstance(item, dict) else ""
        if not pack or pack in packs or pack in seen:
            findings.append(f"{pack or '?'}: PACK_ID_MISSING_OR_DUPLICATE")
            continue
        packs.add(pack)
        findings.extend(_asset_findings(pack, item, layers, root, register))
        findings.extend(f"{pack}: ATTACH_TO_UNKNOWN_SKILL:{skill}" for skill in item.get("attachTo", ()) if skill not in seen)
        scope = item.get("applicability") if isinstance(item.get("applicability"), dict) else {}
        vocabulary = document.get("businessTypes") if isinstance(document.get("businessTypes"), dict) else {}
        findings.extend(
            f"{pack}: BUSINESS_TYPE_WITHOUT_VOCABULARY:{business_type}"
            for business_type in scope.get("businessTypes", ())
            if business_type not in vocabulary
        )
    for item in document.get("skills", ()):
        if isinstance(item, dict):
            for named in item.get("packs", ()):
                if named not in packs:
                    findings.append(f"{item.get('skillId', '?')}: PACK_UNKNOWN:{named}")
    if declaration_file is not None:
        findings.extend(_declaration_findings(declaration_file))
    return findings


def _asset_findings(
    label: str, item: dict[str, Any], layers: Path, root: Path, register: dict[str, dict[str, Any]] | None = None
) -> list[str]:
    """The findings for one skill entry or one shared pack: the same evidence rules for both."""
    findings: list[str] = []
    status = item.get("reviewStatus")
    if status not in STATUSES:
        findings.append(f"{label}: REVIEW_STATUS_UNKNOWN")
    if "file" not in item and isinstance(item.get("packs"), list) and item.get("packs"):
        # A shared-only entry has no text of its own to pin; its packs carry the digests. It is still a claim of review when it says REVIEWED.
        return [*findings, *_review_findings(label, item.get("review"), root)] if status == ADMITTING else findings
    try:
        body = section_text((layers / str(item["file"])).read_text(encoding="utf-8"), str(item.get("section", "EXPERTISE")))
    except (OSError, KeyError):
        return [*findings, f"{label}: ASSET_MISSING"]
    if body is None:
        findings.append(f"{label}: NO_EXPERTISE_SECTION")
    elif digest_of(body) != item.get("sha256"):
        findings.append(f"{label}: DIGEST_MISMATCH")
    elif str(item.get("file", "")).startswith("expertise_") and not _states_source_and_unknown(body):
        findings.append(f"{label}: SOURCE_AND_UNKNOWN_STATEMENT_MISSING")
    parsed = _applicability(label, item.get("applicability"))
    if parsed is False:
        findings.append(f"{label}: APPLICABILITY_MALFORMED")
    scope, regulated = parsed if isinstance(parsed, tuple) else (None, False)
    if regulated and (scope is None or scope.level != "COMPLIANCE" or scope.review_by is None):
        findings.append(f"{label}: REGULATED_NEEDS_COMPLIANCE_SCOPE_AND_REVIEW_BY")
    if regulated:
        findings.extend(_provenance_findings(label, item.get("provenance"), register, True))
    elif not str(item.get("file", "")).startswith("expertise_") or item.get("provenance") is not None:
        # the WC-228 originals carry no in-file source statement, so their provenance is declared in the index
        findings.extend(_provenance_findings(label, item.get("provenance"), register, False))
    refusals = item.get("gate", {}).get("refusePhrases") if isinstance(item.get("gate"), dict) else None
    if refusals is not None and (
        not isinstance(refusals, list) or not all(isinstance(p, str) and 3 <= len(p.strip()) <= 60 for p in refusals)
    ):
        findings.append(f"{label}: REFUSE_PHRASES_MALFORMED")
    if status == ADMITTING:
        findings.extend(_review_findings(label, item.get("review"), root))
        if regulated and scope is not None and scope.review_by is not None and scope.review_by < datetime.now(UTC).date():
            findings.append(f"{label}: REVIEW_BY_PASSED")
    return findings


VERIFICATION_STATES = (
    "OFFICIAL_TEXT_READ",
    "OFFICIAL_TEXT_EXCERPT_CHECKED",
    "SECONDARY_SUMMARY_CHECKED",
    "RECALLED_NOT_RECHECKED",
    "REPOSITORY_RESEARCH",
    "AUTHORING_JUDGEMENT",
)
CHECKED_STATES = ("OFFICIAL_TEXT_READ", "OFFICIAL_TEXT_EXCERPT_CHECKED", "SECONDARY_SUMMARY_CHECKED")


def _states_source_and_unknown(body: str) -> bool:
    """Authored expertise says where it came from and what it does not know."""
    lowered = body.lower()
    marker = lowered.find("source and freshness")
    return marker >= 0 and "unknown" in lowered[marker:]


def _provenance_findings(label: str, raw: Any, register: dict[str, dict[str, Any]] | None, regulated: bool) -> list[str]:
    """Where each rule came from and how far it was checked, so sourced fact, third-party summary, recalled summary and authoring judgement stay apart. A source
    is an id in the dated source register (or, without a register, an inline record). A regulated asset must cite at least one source that was actually checked,
    with an https address and a date; nothing here says the guidance was reviewed."""
    if not isinstance(raw, dict) or not str(raw.get("basis", "")).strip():
        return [f"{label}: PROVENANCE_MISSING"]
    sources = raw.get("sources")
    if not isinstance(sources, list) or not sources:
        return [f"{label}: PROVENANCE_SOURCES_MISSING"]
    findings: list[str] = []
    resolved: list[dict[str, Any]] = []
    for source in sources:
        record = register.get(source) if isinstance(source, str) and register is not None else source
        if not isinstance(record, dict):
            findings.append(f"{label}: PROVENANCE_SOURCE_UNKNOWN:{source if isinstance(source, str) else '?'}")
            continue
        resolved.append(record)
        name = str(record.get("source") or record.get("title") or "").strip()
        state = record.get("verification")
        if not name or state not in VERIFICATION_STATES:
            findings.append(f"{label}: PROVENANCE_SOURCE_INCOMPLETE")
        elif state in CHECKED_STATES and (
            not str(record.get("url", "")).startswith("https://") or not str(record.get("checkedOn", "")).strip()
        ):
            findings.append(f"{label}: PROVENANCE_SOURCE_NEEDS_URL_AND_DATE")
    if regulated and not any(r.get("verification") in CHECKED_STATES for r in resolved):
        findings.append(f"{label}: REGULATED_CITES_NO_CHECKED_SOURCE")
    return findings


def _load_sources(index_file: Path) -> dict[str, dict[str, Any]] | None:
    path = index_file.parent / "expertise-sources.v1.json"
    if not path.is_file():
        return None
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return {str(item["id"]): item for item in document.get("sources", ()) if isinstance(item, dict) and "id" in item}


def _review_findings(skill: str, review: Any, root: Path) -> list[str]:
    if not isinstance(review, dict):
        return [f"{skill}: REVIEWED_WITHOUT_REVIEW_RECORD"]
    found: list[str] = []
    if not str(review.get("reviewer", "")).strip():
        found.append(f"{skill}: REVIEWER_MISSING")
    if review.get("independent") is not True:
        found.append(f"{skill}: REVIEW_NOT_INDEPENDENT")
    try:
        date.fromisoformat(str(review.get("date")))
    except ValueError:
        found.append(f"{skill}: REVIEW_DATE_INVALID")
    evidence = review.get("evidence")
    if not isinstance(evidence, str) or not evidence or not (root / evidence).is_file():
        found.append(f"{skill}: REVIEW_EVIDENCE_MISSING")
    return found


def _declaration_findings(declaration_file: Path) -> list[str]:
    try:
        raw = json.loads(declaration_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ["DECLARATION: UNREADABLE"]
    statuses = (raw.get("intelligence") or {}).get("expertiseStatuses") if isinstance(raw, dict) else None
    if statuses in (None, []):
        return []
    return [f"DECLARATION: LISTS_{status}" for status in statuses if status != ADMITTING]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--layers", type=Path, required=True)
    parser.add_argument("--declaration", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    findings = check(args.index, args.layers, args.declaration, args.root)
    for line in findings:
        print(line, file=sys.stderr)
    print("expertise gate: " + ("FAIL" if findings else "PASS"))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
