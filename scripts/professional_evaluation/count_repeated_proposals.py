import json
import sys
from pathlib import Path

for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    row = json.loads(line)
    replies = [str(t.get("reply", "")).lower() for t in row["transcript"]]
    print(
        row["condition"][-30:],
        row.get("seed"),
        "turns naming customer profiling:",
        [i + 1 for i, r in enumerate(replies) if "customer profiling" in r],
        "of",
        len(replies),
    )
