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
from datetime import date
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
    for item in document.get("skills", ()):
        skill = str(item.get("skillId", "")) if isinstance(item, dict) else ""
        if not skill or skill in seen:
            findings.append(f"{skill or '?'}: SKILL_ID_MISSING_OR_DUPLICATE")
            continue
        seen.add(skill)
        status = item.get("reviewStatus")
        if status not in STATUSES:
            findings.append(f"{skill}: REVIEW_STATUS_UNKNOWN")
        try:
            body = section_text((layers / str(item["file"])).read_text(encoding="utf-8"), str(item.get("section", "EXPERTISE")))
        except (OSError, KeyError):
            findings.append(f"{skill}: ASSET_MISSING")
            continue
        if body is None:
            findings.append(f"{skill}: NO_EXPERTISE_SECTION")
        elif digest_of(body) != item.get("sha256"):
            findings.append(f"{skill}: DIGEST_MISMATCH")
        parsed = _applicability(skill, item.get("applicability"))
        if parsed is False:
            findings.append(f"{skill}: APPLICABILITY_MALFORMED")
        scope, regulated = parsed if isinstance(parsed, tuple) else (None, False)
        if regulated and (scope is None or scope.level != "COMPLIANCE" or scope.review_by is None):
            findings.append(f"{skill}: REGULATED_NEEDS_COMPLIANCE_SCOPE_AND_REVIEW_BY")
        if status == ADMITTING:
            findings.extend(_review_findings(skill, item.get("review"), root))
            if regulated and scope is not None and scope.review_by is not None and scope.review_by < date.today():
                findings.append(f"{skill}: REVIEW_BY_PASSED")
    if declaration_file is not None:
        findings.extend(_declaration_findings(declaration_file))
    return findings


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
