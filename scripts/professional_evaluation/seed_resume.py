# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R012 (A12: top up frozen baselines without editing them)
"""Copy a frozen baseline file into the `.partial.jsonl` of a new run, marked as a saved conversation that still needs judging, so the run pays only for the seeds
it lacks and re-reads the saved baseline conversations with the same judge as the candidate. The frozen file is only read."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main(frozen: str, output: str) -> None:
    rows = [json.loads(line) for line in Path(frozen).read_text(encoding="utf-8").splitlines() if line.strip()]
    kept = [
        {
            k: v
            for k, v in row.items()
            if k not in ("expert", "tone", "criticalFailures", "pilotResult", "toneMetrics", "judgeUsage")
        }
        | {"stage": "conversation"}
        for row in rows
    ]
    target = Path(output).with_suffix(".partial.jsonl")
    target.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in kept), encoding="utf-8")
    print(f"{len(kept)} saved conversations of '{rows[0]['condition']}' seeds {[r['seed'] for r in rows]} -> {target}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
