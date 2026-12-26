# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R010 (A10 reproducible baseline from a clean checkout)
# Constitutional basis: C-059
"""The baseline manifest: the digest of every frozen asset and of the evidence it is compared with. Run in the working tree and in a clean checkout of the
same commit, the two manifests must be identical; a difference means the baseline depends on something that is not in the repository."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FREEZE = "validation/evidence/wave1/wc228-candidate-freeze.json"
FIXED = (
    "validation/evidence/wave1/candidate-freeze.json",
    "tests/fixtures/professional-evaluation/guard/wc228-corpus-freeze.json",
    "tests/fixtures/professional-evaluation/guard/wc228-recorded-drafts.v1.json",
    "src/digital-marketing-agent/contracts/planner-declaration.v1.json",
    "validation/evidence/wave1/results/logs/focus-visible-b11-r7-lean4.jsonl",
    "validation/evidence/wave1/results/logs/focus-visible-b05-r5-lean4.jsonl",
)


def digest(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(root: Path) -> dict[str, object]:
    freeze = json.loads((root / FREEZE).read_text(encoding="utf-8"))
    assets = sorted({*FIXED, FREEZE, *freeze["candidates"]})
    old = json.loads((root / "validation/evidence/wave1/candidate-freeze.json").read_text(encoding="utf-8"))
    assets = sorted({*assets, *old["candidates"]})
    return {"schema": "waooaw.baseline-manifest/v1", "assets": {name: digest(root / name) for name in assets}}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--compare", type=Path, help="a manifest file the result must equal")
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    result = manifest(args.root)
    text = json.dumps(result, indent=1, sort_keys=True) + "\n"
    if args.write:
        args.write.write_text(text, encoding="utf-8")
    if args.compare and json.loads(args.compare.read_text(encoding="utf-8")) != result:
        print("MANIFEST DIFFERS from " + str(args.compare), file=sys.stderr)
        return 1
    print(f"{len(result['assets'])} assets")  # type: ignore[arg-type]
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
