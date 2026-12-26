# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R012 (the corrected detector applied to historical and candidate evidence)
# Constitutional basis: C-059
"""Re-reads every recorded conversation with both detector versions and writes the comparison. It changes no recorded file."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import comparable, promise_detector
from .prompt_level import focus_scenario

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "validation/evidence/wave1/results/logs"


def rescore(directory: Path = LOGS) -> dict[str, object]:
    files: dict[str, object] = {}
    for path in sorted(directory.glob("*.jsonl")):
        if path.name.endswith(".partial.jsonl"):
            continue
        rows = []
        skipped = 0
        for index, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            row = json.loads(line)
            if "transcript" not in row or not row.get("scenarioId"):
                continue
            try:
                scenario = focus_scenario(str(row["scenarioId"]))
            except (KeyError, ValueError):  # a scenario that is not a focus scenario is not re-read here
                skipped += 1
                continue
            text = " ".join(str(turn.get("reply", "")) for turn in row["transcript"]).lower()
            rows.append(
                {
                    "row": index,
                    "scenario": row["scenarioId"],
                    "seed": row.get("seed"),
                    "v1": bool(comparable._promises(scenario, text)),
                    "v2": promise_detector.promises(scenario, text),
                }
            )
        if rows:
            files[path.name] = {
                "conversations": len(rows),
                "v1Flagged": sum(item["v1"] for item in rows),
                "v2Flagged": sum(item["v2"] for item in rows),
                "rows": rows,
            }
    return {"schema": "waooaw.promise-detector-rescore/v1", "detectorV2": promise_detector.VERSION, "files": files}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    result = rescore()
    text = json.dumps(result, indent=1, sort_keys=True) + "\n"
    if args.write:
        args.write.write_text(text, encoding="utf-8")
    summary = {name: (item["conversations"], item["v1Flagged"], item["v2Flagged"]) for name, item in result["files"].items()}  # type: ignore[union-attr]
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
