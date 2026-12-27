import json
import sys
from pathlib import Path

for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    row = json.loads(line)
    log = row.get("turnLog", [])
    print(
        row["condition"][-22:],
        row.get("seed"),
        [(i + 1, t.get("refusals")) for i, t in enumerate(log) if t.get("refusals")],
        "T7:",
        str(row["transcript"][-1].get("reply", ""))[:70],
    )
