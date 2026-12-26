import json
import sys
from pathlib import Path

rows = [json.loads(line) for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if line.strip()]
for row in rows[:6]:
    if row.get("seed") not in (0,):
        continue
    print("\n=====", row["condition"][-30:], "seed", row.get("seed"))
    for index, turn in enumerate(row["transcript"], 1):
        print(f"T{index} OWNER: {turn.get('owner', turn.get('ownerSays', ''))[:120]}")
        print(f"   PRO: {str(turn.get('reply', ''))[:420]}")
    print("refusals per turn:", [t.get("refusals") for t in row.get("turnLog", [])])
    print("fallbacks:", [t.get("fallback") for t in row.get("turnLog", [])])
