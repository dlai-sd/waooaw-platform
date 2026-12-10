# Implements: .github/agent-context/office-platform-it-expert.md (engineering map: kept current by every run)
# constitutional_basis: C-059
"""The engineering map is current, small enough to be cheap to read, and every path its guide names exists."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import build_engineering_map as engineering_map  # noqa: E402

GUIDE = ROOT / "architecture/reference/ENGINEERING-MAP.md"
MAXIMUM_GUIDE_BYTES = 8192
MAXIMUM_INDEX_BYTES = 6144


def test_the_committed_map_equals_a_fresh_build() -> None:
    built = engineering_map.build()
    stale = [relative for relative, text in built.items() if not (engineering_map.OUT / relative).is_file() or (engineering_map.OUT / relative).read_text(encoding="utf-8") != text]
    assert not stale, f"Run scripts/run_engineering_map.sh --write and commit the result: {stale[:10]}"


def test_the_guide_and_the_index_stay_small() -> None:
    assert GUIDE.stat().st_size <= MAXIMUM_GUIDE_BYTES
    assert (engineering_map.OUT / "index.json").stat().st_size <= MAXIMUM_INDEX_BYTES


def test_every_slice_in_the_index_has_a_file_with_the_recorded_digest_and_every_file_it_lists_exists() -> None:
    index = json.loads((engineering_map.OUT / "index.json").read_text(encoding="utf-8"))
    for name, summary in index["slices"].items():
        text = (engineering_map.OUT / "slices" / f"{name}.json").read_text(encoding="utf-8")
        assert engineering_map.digest(text.encode()) == summary["digest"], name
        for entry in json.loads(text)["files"]:
            assert (ROOT / entry["path"]).is_file(), entry["path"]


def test_every_repository_path_the_guide_names_exists() -> None:
    names = set(re.findall(r"`((?:src|tests|scripts|infrastructure|architecture)/[\w./{}*,-]+?)`", GUIDE.read_text(encoding="utf-8")))
    missing = []
    for name in sorted(names):
        if "{" in name or "*" in name or "<" in name:
            continue
        if not (ROOT / name.rstrip("/")).exists():
            missing.append(name)
    assert not missing, f"Dead paths in ENGINEERING-MAP.md: {missing}"


def test_the_find_mode_returns_a_known_symbol(capsys) -> None:  # type: ignore[no-untyped-def]
    assert engineering_map.find("ToolLoopOrchestrator") == 0
    assert "src/professional-runtime/tool_loop.py" in capsys.readouterr().out
    assert engineering_map.find("no-such-symbol-anywhere") == 1
