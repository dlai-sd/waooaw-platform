# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §4 Protected deployment boundary
# Constitutional basis: C-059 (Implementation Traceability)
from __future__ import annotations

from pathlib import Path

from ci_metrics.protected_boundary import differences, snapshot

ENTRIES = (".github/workflows/deploy.yaml", "scripts/goal006_*", "infrastructure")


def tree(root: Path) -> Path:
    (root / ".github/workflows").mkdir(parents=True)
    (root / "scripts").mkdir()
    (root / "infrastructure/stack").mkdir(parents=True)
    (root / ".github/workflows/deploy.yaml").write_text("name: deploy\n")
    (root / "scripts/goal006_one.py").write_text("one\n")
    (root / "infrastructure/stack/main.tf").write_text("resource\n")
    return root


def test_an_unchanged_boundary_verifies(tmp_path: Path) -> None:
    root = tree(tmp_path)
    recorded = snapshot(root, ENTRIES)
    assert differences(recorded, snapshot(root, ENTRIES)) == []


def test_any_change_to_deploy_yaml_or_a_protected_path_fails_closed(tmp_path: Path) -> None:
    root = tree(tmp_path)
    recorded = snapshot(root, ENTRIES)
    (root / ".github/workflows/deploy.yaml").write_text("name: deploy2\n")
    (root / "infrastructure/stack/main.tf").write_text("changed\n")
    found = differences(recorded, snapshot(root, ENTRIES))
    assert "deploy.yaml changed" in found
    assert any(item.startswith("infrastructure changed") for item in found)


def test_an_added_or_removed_protected_file_is_a_difference(tmp_path: Path) -> None:
    root = tree(tmp_path)
    recorded = snapshot(root, ENTRIES)
    (root / "scripts/goal006_two.py").write_text("two\n")
    assert any(item.startswith("scripts/goal006_* changed") for item in differences(recorded, snapshot(root, ENTRIES)))
    (root / "scripts/goal006_two.py").unlink()
    (root / "scripts/goal006_one.py").unlink()
    assert any(item.startswith("scripts/goal006_* changed") for item in differences(recorded, snapshot(root, ENTRIES)))


def test_caches_do_not_count_as_changes(tmp_path: Path) -> None:
    root = tree(tmp_path)
    recorded = snapshot(root, ENTRIES)
    (root / "infrastructure/stack/__pycache__").mkdir()
    (root / "infrastructure/stack/__pycache__/x.pyc").write_text("cache")
    assert differences(recorded, snapshot(root, ENTRIES)) == []
