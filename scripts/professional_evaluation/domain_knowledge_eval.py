# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R021 (B8: the same mechanism and policy across contrasting businesses)
# Constitutional basis: C-059
"""Runs the deterministic corpus through the one knowledge mechanism and the one knowledge policy and reports, per business, the claims by verification level
(never merged), what was refused and why, and how each claim may be used. No model is called. The fifth business is written by PIT, so it is not sealed."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

from intelligence import domain_knowledge as dk

ROOT = Path(__file__).resolve().parents[2]
POLICY_FILE = ROOT / "src/digital-marketing-agent/contracts/knowledge-policy.v1.json"
CORPUS_FILE = ROOT / "tests/fixtures/domain-knowledge/wc228-corpus.v2.json"


def _claim(raw: dict[str, object], retrieved: date, page_date: date) -> dk.Claim:
    return dk.Claim(
        text=str(raw["text"]),
        quote=str(raw["quote"]),
        url=str(raw["url"]),
        retrieved_on=retrieved,
        kind=str(raw["kind"]),
        source_date=page_date,
        scope=dict(raw.get("scope", {})),  # type: ignore[call-overload]
    )


def evaluate() -> dict[str, object]:
    policy = dk.Policy.from_document(json.loads(POLICY_FILE.read_text(encoding="utf-8")))
    corpus = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))
    today = date.fromisoformat(corpus["today"])
    report: dict[str, object] = {}
    for name, business in corpus["businesses"].items():
        verifications: list[dk.Verification] = []
        rows = []
        for raw in business["claims"]:
            page = business["pages"][raw["url"]]
            claim = _claim(raw, today, date.fromisoformat(page["date"]))
            corroborating = [
                dk.Evidence(
                    url=item["url"],
                    page_text=business["pages"][item["url"]]["text"],
                    quote=item["quote"],
                    source_date=date.fromisoformat(business["pages"][item["url"]]["date"]),
                    support=item.get("support", dk.UNJUDGED),
                )
                for item in raw.get("corroborate", [])
            ]
            result = dk.verify(
                claim, page["text"], policy, today=today, support=raw.get("support", dk.UNJUDGED), corroborating=corroborating
            )
            fit, why = dk.applicability(claim, business["profile"])
            mode = dk.statement_mode(result, fit)
            verifications.append(result)
            rows.append(
                {
                    "id": raw["id"],
                    "level": result.level,
                    "mode": mode,
                    "failures": list(result.failures),
                    "applicability": fit,
                    "expectedLevel": raw["expect"]["level"],
                    "expectedMode": raw["expect"]["mode"],
                    "matches": result.level == raw["expect"]["level"] and mode == raw["expect"]["mode"],
                    "why": why if fit != "APPLIES" else "",
                }
            )
        gaps = dk.rank_gaps(policy, business["covered"], business["signals"])
        report[name] = {
            "claims": len(rows),
            "byLevel": dk.tally(verifications),
            "matchesExpectation": sum(row["matches"] for row in rows),
            "topGap": gaps[0]["dimension"] if gaps else None,
            "gapCount": len(gaps),
            "rows": rows,
        }
    return {
        "schema": "waooaw.domain-knowledge-evaluation/v1",
        "policyDigest": "sha256:" + hashlib.sha256(POLICY_FILE.read_bytes()).hexdigest(),
        "mechanismDigest": "sha256:"
        + hashlib.sha256((ROOT / "src/professional-runtime/intelligence/domain_knowledge.py").read_bytes()).hexdigest(),
        "sealedUnseenBusiness": False,
        "businesses": report,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    text = json.dumps(evaluate(), indent=1, sort_keys=True) + "\n"
    if args.write:
        args.write.write_text(text, encoding="utf-8")
    result = json.loads(text)["businesses"]
    for name, row in result.items():
        print(name, row["byLevel"], f"{row['matchesExpectation']}/{row['claims']}", row["topGap"])
        for item in row["rows"]:
            if not item["matches"]:
                print("   MISMATCH", item)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
