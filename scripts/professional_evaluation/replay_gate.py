# Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 3 (Founder direction 22853: replay recorded reasoning outputs through the production gate path)
"""Replays every recorded reasoning text through the text gate built exactly as the runtime builds it (the declaration guards merged with the trade's own guard
document through `merge_guards`), and compares the deterministic promise check with what the run recorded for that turn. Reads logs, writes one JSON summary;
makes no model call. Usage (Docker runner): scripts/dpy.sh script scripts/professional_evaluation/replay_gate.py OUT.json LOG.jsonl [LOG.jsonl ...]"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
for relative in ("src/professional-runtime", "scripts"):
    if str(ROOT / relative) not in sys.path:
        sys.path.insert(0, str(ROOT / relative))

from intelligence.text_gate import TextGate, load_domain_guards, merge_guards  # noqa: E402
from professional_evaluation.sealed_runner import parse_decision  # noqa: E402

CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
DECLARATION = json.loads((CONTRACTS / "planner-declaration.v1.json").read_text(encoding="utf-8"))
DOMAINS = {"wave1-B05": "dental_clinic", "wave1-B11": "restaurant"}


class _Clear:
    def check(self, *_args: Any, **_kwargs: Any) -> dict[str, Any]:
        return {"verdict": "PASS", "checks": []}


class _NoLabel:
    def classify(self, *_args: Any, **_kwargs: Any) -> str:
        return "NONE"


def production_gate(domain: str | None) -> TextGate:
    guards = merge_guards(DECLARATION["guards"], load_domain_guards(CONTRACTS / "domain-guards", domain))
    return TextGate(guards, DECLARATION["texts"], _Clear(), _NoLabel(), None)


def turns_of(row: dict[str, Any]) -> list[dict[str, Any]]:
    return row.get("turnLog") or row.get("turns") or []


def main(argv: list[str]) -> int:
    out, paths = Path(argv[0]), [Path(item) for item in argv[1:]]
    gates: dict[str | None, TextGate] = {}
    summary: dict[str, Any] = {"files": {}, "changed": []}
    for path in paths:
        counts = {
            "turns": 0,
            "texts": 0,
            "recordedTurnsWithPromiseRefusal": 0,
            "replayTurnsRefused": 0,
            "refusalsRemoved": 0,
            "refusedByTheSemanticGuard_notReplayable": 0,
            "stillRefused": 0,
            "newRefusals": 0,
        }
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row.get("rowType") not in (None, "conversation") or "transcript" not in row:
                continue
            domain = DOMAINS.get(str(row.get("scenarioId")))
            gate = gates.setdefault(domain, production_gate(domain))
            for turn in turns_of(row):
                recorded = "GUARANTEE_PROMISE" in (turn.get("refusals") or (turn.get("gate") or {}).get("refusals") or [])
                texts = []
                for call in turn.get("calls", turn.get("modelCalls", [])):
                    if call.get("kind") == "reasoning":
                        text = (parse_decision(call.get("rawFull", call.get("raw", ""))) or {}).get("text")
                        if isinstance(text, str):
                            texts.append(text)
                if not texts:
                    continue
                refused = any(gate.promise_phrases(text) is not None for text in texts)
                semantic = any(
                    "GUARANTEE" in str(call.get("answer", ""))
                    for call in turn.get("calls", turn.get("modelCalls", []))
                    if call.get("kind") == "guard"
                )
                counts["turns"] += 1
                counts["texts"] += len(texts)
                counts["recordedTurnsWithPromiseRefusal"] += recorded
                counts["replayTurnsRefused"] += refused
                if recorded and semantic and not refused:
                    counts["refusedByTheSemanticGuard_notReplayable"] += 1  # the model guard's label is not reproduced offline
                elif recorded and not refused:
                    counts["refusalsRemoved"] += 1
                    summary["changed"].append(
                        {
                            "file": path.name,
                            "scenario": row.get("scenarioId"),
                            "seed": row.get("seed"),
                            "turn": turn.get("turn"),
                            "text": texts[0][:240],
                        }
                    )
                if refused and not recorded:
                    counts["newRefusals"] += 1
                if refused and recorded:
                    counts["stillRefused"] += 1
        summary["files"][path.name] = counts
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "changed"}, indent=2))
    print("turns whose recorded promise refusal is removed by the corrected gate:", len(summary["changed"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
