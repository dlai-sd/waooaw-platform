# Implements: validation/evidence/wc229/wc229-founder-decision-log-implementation.md (Founder acceptance of ADR-066, 068, 069, 074 amendments and Founder Action I-2)
# Constitutional basis: C-031 (only the Founder accepts an ADR), C-059
"""Writes the four accepted ADR amendment records under adr/ by extracting the exact reviewed text, section by section, from the reviewed file and verifying the
reviewed file's digest first. Nothing is rewritten: a changed reviewed file fails the run. The Founder accepted these exact texts on 2026-12-27.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_adr_acceptance [--write|--check]"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEWED = ROOT / "validation/evidence/wc229/wc229-adr-amendment-texts-for-review.md"
REVIEWED_SHA256 = "cb356ccc0b29691b49fee79a5c332852a26891ee139ecddecd59b5f1ed3ed209"
ACCEPTED_ON = "2026-12-27"
ACCEPTANCE = (
    "I explicitly accept the four reviewed architectural amendments prepared under WC-229: ADR-066 Addendum 1, ADR-068 Amendment 1, "
    "ADR-069 Addendum 1 and ADR-074 Amendment 1. (Founder decision of 2026-12-27, recorded in the session; no unreviewed substantive change.)"
)

# (reviewed heading prefix, output file, parent ADR, closure-additions bullet prefix)
RECORDS = [
    (
        "## 1. ADR-066 Addendum 1",
        "adr/ADR-066-addendum-1-pooled-capacity-cost-enforcement.md",
        "ADR-066",
        "- **ADR-066 Addendum 1.**",
    ),
    (
        "## 2. ADR-068 Amendment 1",
        "adr/ADR-068-amendment-1-learning-ledger-payload-storage-and-reconciliation.md",
        "ADR-068",
        "- **ADR-068 Amendment 1.**",
    ),
    (
        "## 3. ADR-074 Amendment 1",
        "adr/ADR-074-amendment-1-capability-planning-continuity-and-engagement.md",
        "ADR-074",
        "- **ADR-074 Amendment 1.**",
    ),
    ("## 4. ADR-069 Addendum 1", "adr/ADR-069-addendum-1-capability-admission-and-consent-controls.md", "ADR-069", ""),
]


def sections(text: str) -> dict[str, str]:
    parts = re.split(r"(?m)^(?=## )", text)
    return {p.split("\n", 1)[0]: p.rstrip() + "\n" for p in parts if p.startswith("## ")}


def build() -> dict[str, str]:
    raw = REVIEWED.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REVIEWED_SHA256:
        raise SystemExit("the reviewed amendment text changed; acceptance applies only to the exact reviewed text")
    text = raw.decode("utf-8")
    secs = sections(text)
    additions = next(v for k, v in secs.items() if k.startswith("## Independent review closure additions"))
    out: dict[str, str] = {}
    for prefix, path, parent, bullet in RECORDS:
        heading = next(k for k in secs if k.startswith(prefix))
        body = secs[heading]
        extra = ""
        if bullet:
            line = next(entry for entry in additions.splitlines() if entry.startswith(bullet))
            extra = f"\n### Review closure additions to this amendment (part of the reviewed text)\n\n{line}\n"
        out[path] = (
            f"# {heading.removeprefix('## ').split(':')[0]}: ACCEPTED\n\n"
            f'**Status: ACCEPTED by the Founder on {ACCEPTED_ON}** (C-031). Parent: {parent}. Acceptance statement: "{ACCEPTANCE}"\n\n'
            f"**Text provenance:** the exact reviewed text of `validation/evidence/wc229/wc229-adr-amendment-texts-for-review.md` "
            f"(SHA-256 `{REVIEWED_SHA256}`), merged by pull request #768. Extracted verbatim by `scripts/professional_evaluation/wc229_adr_acceptance.py`; "
            f"no wording was changed. Acceptance of this text issues no price, package, instrument or admission, and authorises no deployment.\n\n"
            + body.replace(heading, heading.replace("## ", "## Text: ", 1), 1)
            + extra
        )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    outputs = build()
    if args.write:
        for path, content in outputs.items():
            (ROOT / path).write_text(content, encoding="utf-8")
        print(f"wrote {len(outputs)} accepted amendment records")
        return 0
    stale = [p for p, c in outputs.items() if not (ROOT / p).exists() or (ROOT / p).read_text(encoding="utf-8") != c]
    print("STALE: " + ", ".join(stale) if stale else "accepted amendment records current")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
