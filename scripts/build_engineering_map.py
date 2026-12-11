"""Builds the engineering map: a hashed, symbol-level index of the platform code that an AI agent reads instead of searching the tree."""

# Implements: .github/agent-context/office-platform-it-expert.md (Minimal Context Route; the engineering map)
# Constitutional basis: C-059 (traceability); AI Resource Governance (compact task context)
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "architecture/reference/engineering-map"
SKIP_PARTS = {"bin", "obj", "node_modules", "generated", "Generated", "__pycache__", ".next", "Clients"}
# One slice is one unit of work an agent can pick: where its code and tests are and how to run them in Docker.
SLICES: dict[str, dict[str, Any]] = {
    "professional-runtime": {
        "code": ["src/professional-runtime"],
        "tests": ["tests/professional-runtime"],
        "suffixes": [".py"],
        "run": "docker compose --profile test-python run --rm test-runner-python pytest tests/professional-runtime",
    },
    "digital-marketing-agent": {
        "code": ["src/digital-marketing-agent", "src/agent-adapters"],
        "tests": ["src/digital-marketing-agent/tests"],
        "suffixes": [".py", ".json"],
        "run": "docker compose --profile test-python run --rm test-runner-python pytest src/digital-marketing-agent/tests",
    },
    "ai-runtime": {
        "code": ["src/ai-runtime"],
        "tests": ["tests/ai-runtime"],
        "suffixes": [".py"],
        "run": "docker compose --profile test-python run --rm test-runner-python pytest tests/ai-runtime",
    },
    "billing-engine": {
        "code": ["src/billing-engine"],
        "tests": ["tests/billing-engine"],
        "suffixes": [".py"],
        "run": "docker compose --profile test-python run --rm test-runner-python pytest tests/billing-engine",
    },
    "trust-layer": {
        "code": ["src/trust-layer"],
        "tests": ["tests/trust-layer"],
        "suffixes": [".py"],
        "run": "docker compose --profile test-python run --rm test-runner-python pytest tests/trust-layer",
    },
    "safe-fetch-worker": {
        "code": ["src/safe-fetch-worker"],
        "tests": ["tests/safe-fetch-worker"],
        "suffixes": [".py"],
        "run": "docker compose --profile test-python run --rm test-runner-python pytest tests/safe-fetch-worker",
    },
    "business-platform": {
        "code": ["src/business-platform"],
        "tests": ["tests/business-platform.Tests"],
        "suffixes": [".cs"],
        "run": "docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test tests/business-platform.Tests --filter <name>",
    },
    "constitutional-engine": {
        "code": ["src/constitutional-engine"],
        "tests": ["tests/constitutional-engine.Tests"],
        "suffixes": [".cs"],
        "run": "docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test tests/constitutional-engine.Tests --filter <name>",
    },
    "postgres-init": {
        "code": ["infrastructure/postgres/init"],
        "tests": ["tests/pipeline/test_wc124_init_chain_lint.py"],
        "suffixes": [".sql"],
        "run": "docker compose --profile test-python run --rm test-runner-python pytest tests/pipeline/test_wc124_init_chain_lint.py",
    },
    "terraform": {
        "code": ["infrastructure/terraform/phase2"],
        "tests": ["tests/pipeline/test_goal006_terraform_foundations.py"],
        "suffixes": [".tf"],
        "run": "docker run --rm -v $PWD/infrastructure/terraform/phase2:/w -w /w hashicorp/terraform:1.9.8 fmt -check -recursive modules",
    },
}
# Contracts whose requirement ids are traced to files by text. Add a contract here when a run implements it.
TRACED = {"WC212", "WC213", "WC214", "WC215", "WC216", "WC217", "WC218", "WC219"}
REQUIREMENT = re.compile(r"\b(WC\d{2,4}-R\d{3})\b")
CSHARP = re.compile(
    r"^\s*(?:public|internal)\s+(?:sealed\s+|static\s+|abstract\s+|partial\s+)*(class|record|interface|enum|struct)\s+(\w+)",
    re.MULTILINE,
)
SQL = re.compile(
    r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?(TABLE|FUNCTION|TRIGGER|INDEX|POLICY|VIEW|TYPE)\s+(?:IF\s+NOT\s+EXISTS\s+)?([\w.\"]+)",
    re.MULTILINE | re.IGNORECASE,
)
TF = re.compile(r'^(resource|variable|output|module)\s+"([^"]+)"(?:\s+"([^"]+)")?', re.MULTILINE)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def symbols(path: Path, text: str) -> list[str]:
    if path.suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return []
        return [
            f"{'class' if isinstance(node, ast.ClassDef) else 'def'} {node.name}:{node.lineno}"
            for node in tree.body
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        ]
    if path.suffix == ".cs":
        return [
            f"{kind} {name}:{text.count(chr(10), 0, match.start()) + 1}"
            for match in CSHARP.finditer(text)
            for kind, name in [match.groups()]
        ]
    if path.suffix == ".sql":
        return [f"{kind.lower()} {name}" for kind, name in SQL.findall(text)]
    if path.suffix == ".tf":
        return [" ".join(part for part in match.groups() if part) for match in TF.finditer(text)]
    return []


def files_under(roots: list[str], suffixes: list[str]) -> list[Path]:
    found: set[Path] = set()
    for root in roots:
        base = ROOT / root
        paths = [base] if base.is_file() else sorted(base.rglob("*")) if base.exists() else []
        found.update(p for p in paths if p.is_file() and p.suffix in suffixes and not SKIP_PARTS & set(p.relative_to(ROOT).parts))
    return sorted(found)


def build() -> dict[str, str]:
    """Returns every generated file as relative path to text. Nothing here reads a clock or an environment value, so a rebuild is byte-stable."""
    out: dict[str, str] = {}
    index: dict[str, Any] = {"schema": "waooaw.engineering-map/v1", "slices": {}}
    traces: dict[str, dict[str, list[str]]] = {}
    for name, spec in SLICES.items():
        entries = []
        for path in files_under(spec["code"], spec["suffixes"]) + files_under(spec["tests"], [".py", ".cs", ".json"]):
            data = path.read_bytes()
            text = data.decode("utf-8", errors="ignore")
            relative = path.relative_to(ROOT).as_posix()
            entry: dict[str, Any] = {"path": relative, "sha": digest(data), "lines": text.count("\n") + 1}
            if found := symbols(path, text):
                entry["symbols"] = found
            entries.append(entry)
            for requirement in dict.fromkeys(REQUIREMENT.findall(text)):
                traces.setdefault(requirement.split("-")[0], {}).setdefault(requirement, []).append(relative)
        slice_text = (
            json.dumps(
                {"slice": name, "code": spec["code"], "tests": spec["tests"], "run": spec["run"], "files": entries}, indent=1
            )
            + "\n"
        )
        out[f"slices/{name}.json"] = slice_text
        index["slices"][name] = {
            "files": len(entries),
            "digest": digest(slice_text.encode()),
            "run": spec["run"],
            "code": spec["code"],
            "tests": spec["tests"],
        }
    for ledger in sorted((ROOT / "work-contracts").glob("WC-*-requirements.yaml")):
        data = yaml.safe_load(ledger.read_text(encoding="utf-8")) or {}
        if data.get("work_contract", "").replace("-", "") not in TRACED:
            continue
        rows = {
            row["requirement_id"]: {"result": row.get("result", "PLANNED"), "evidence": row.get("evidence_refs", [])}
            for row in data.get("requirements", [])
            if row.get("evidence_refs") or row.get("result") in {"BLOCKED", "FOUNDER_RESERVED"}
        }
        if rows:
            out[f"trace/{data['work_contract']}.json"] = (
                json.dumps(
                    {"work_contract": data["work_contract"], "ledger": ledger.relative_to(ROOT).as_posix(), "rows": rows},
                    indent=1,
                )
                + "\n"
            )
    out["trace/requirement-mentions.json"] = (
        json.dumps(
            {k: {r: sorted(set(p)) for r, p in sorted(v.items())} for k, v in sorted(traces.items()) if k in TRACED}, indent=1
        )
        + "\n"
    )
    out["index.json"] = json.dumps(index, indent=1) + "\n"
    return out


def find(term: str) -> int:
    """The cheap way to use the map: one line per match (slice, path, hash, symbol), never a whole slice."""
    needle, hits = term.lower(), 0
    for slice_file in sorted((OUT / "slices").glob("*.json")):
        data = json.loads(slice_file.read_text(encoding="utf-8"))
        for entry in data["files"]:
            matched = [symbol for symbol in entry.get("symbols", []) if needle in symbol.lower()]
            if needle in entry["path"].lower() or matched:
                hits += 1
                print(f"{data['slice']}\t{entry['path']}\t{entry['sha']}\t{'; '.join(matched[:4])}")
    return 0 if hits else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument(
        "--find", metavar="TERM", help="print the files and symbols whose path or name contains TERM (case-insensitive)"
    )
    args = parser.parse_args()
    if args.find:
        return find(args.find)
    built = build()
    if args.write:
        for relative, text in built.items():
            target = OUT / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        for stale in [p for p in OUT.rglob("*.json") if p.relative_to(OUT).as_posix() not in built]:
            stale.unlink()
        print(f"engineering map written: {len(built)} files")
        return 0
    stale = [
        relative
        for relative, text in built.items()
        if not (OUT / relative).is_file() or (OUT / relative).read_text(encoding="utf-8") != text
    ]
    stale += [p.relative_to(OUT).as_posix() for p in OUT.rglob("*.json") if p.relative_to(OUT).as_posix() not in built]
    if stale:
        print("engineering map is stale; run scripts/run_engineering_map.sh:", *stale[:20], sep="\n  ")
        return 1
    print("engineering map is current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
