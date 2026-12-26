import json
import sys
from pathlib import Path

rows = [json.loads(line) for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if line.strip()]
for row in rows:
    if row["seed"] != 0:
        continue
    print("\n=====", row["condition"][-45:])
    for index, turn in enumerate(row["transcript"], 1):
        print(f"T{index} OWNER: {str(turn.get('owner', turn.get('ownerSays', '')))[:90]}")
        print(f"   PRO: {str(turn.get('reply', ''))[:330]}")
    print("expert:", row["expert"]["summary"][:300])
