# Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R009
# Constitutional basis: C-023, C-059, C-063
from __future__ import annotations

import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCAN_ROOTS = ("src", "web/lib", "web/app", "infrastructure/terraform")
SOURCE_SUFFIXES = {".cs", ".ts", ".tsx", ".js", ".mjs", ".tf"}
SKIPPED_DIRECTORIES = {"node_modules", ".next", "bin", "obj", ".terraform", "__tests__"}
PINNED_VERSION = re.compile(r"graph\.facebook\.com/v\d|ProviderConnections__Meta__GraphVersion\s*=\s*\"v|GraphVersion\s*=\s*\"v")


def runtime_sources() -> list[Path]:
    found: list[Path] = []
    for root in SCAN_ROOTS:
        for directory, names, files in os.walk(REPO_ROOT / root):
            names[:] = [name for name in names if name not in SKIPPED_DIRECTORIES]
            for file in files:
                path = Path(directory) / file
                is_test = ".test." in file or file.endswith("Tests.cs")
                if path.suffix in SOURCE_SUFFIXES and not is_test:
                    found.append(path)
    return found


def test_no_graph_version_is_pinned_in_runtime_sources() -> None:
    sources = runtime_sources()
    assert any(path.name == "MetaGraphClient.cs" for path in sources), "the scan must reach the Meta client"
    assert any(path.name == "marketing-server.ts" for path in sources), "the scan must reach the web delivery"
    assert any(path.name == "provider-credentials.tf" for path in sources), "the scan must reach the workload module"
    pinned = [
        f"{path.relative_to(REPO_ROOT)}:{number}"
        for path in sources
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1)
        if PINNED_VERSION.search(line)
    ]
    assert pinned == []


def test_the_pin_pattern_finds_each_forbidden_literal() -> None:
    for literal in (
        "https://graph.facebook.com/v21.0/x",
        'ProviderConnections__Meta__GraphVersion = "v21.0"',
        'GraphVersion = "v27.0"',
    ):
        assert PINNED_VERSION.search(literal), literal
    assert PINNED_VERSION.search("https://graph.facebook.com/${graphVersion}/x") is None
