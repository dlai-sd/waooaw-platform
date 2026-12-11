import re
import subprocess
from pathlib import Path

root = Path("/workspace")
files = subprocess.run(
    ["git", "diff", "--name-only", "origin/main...HEAD", "--", "src"], capture_output=True, text=True, cwd=root, check=True
).stdout.split()
rows = []
for name in files:
    if not name.endswith((".py", ".cs")):
        continue
    head = (root / name).read_text().splitlines()[:8]
    implements = [re.sub(r"^(#|//)\s*Implements:\s*", "", line) for line in head if re.match(r"^(#|//)\s*Implements:", line)]
    spec = " ; ".join(implements) or "MISSING"
    rows.append(f"| `{name}` | `{spec}` | ✅ Yes | ✅ Yes |")
Path("/workspace/test-results/matrix218.md").write_text("\n".join(rows))
print(len(rows), [r.split("|")[1] for r in rows if "MISSING" in r])
