# Implements: validation/evidence/wc229/registers/cross-contract-dependency-graph.csv (IR3-29, IR3-30: machine-checked cross-contract dependency graph)
# Constitutional basis: C-059 (Implementation Traceability)
"""Builds and checks the dependency graph of the stories of WC-229, WC-230 and WC-231, with the explicit cross-contract edges and the per-ADR acceptance gates.
Fails when a referenced story does not exist, a dependency is a cycle, or a declared cross-contract rule is broken (WC-230 must not depend on WC-229 P6.6). The
closure sequence is the topological layering of the graph. No model, network or spend.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_dependency_graph [--write|--check]
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "validation/evidence/wc229"
CONTRACTS = {
    "WC-229": ROOT / "work-contracts/WC-229-dma-professional-competency-upgrade.md",
    "WC-230": ROOT / "work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md",
    "WC-231": ROOT / "work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md",
}
OUT_CSV = EVIDENCE / "registers/cross-contract-dependency-graph.csv"
OUT_MD = EVIDENCE / "wc229-cross-contract-dependency-graph.md"

ROW = re.compile(r"^\| (?P<id>(?:P\d\.\d+|WC23[01]-S\d+)) [^|]*\|[^|]*\|[^|]*\|(?P<acc>[^|]*)\|(?P<needs>[^|]*)\|\s*$")
TOKEN = re.compile(r"WC230-S\d+|WC231-S\d+|P\d\.\d+|\bS\d+\b")

# Explicit cross-contract edges (consumer, provider, reason). A consumer waits for the provider.
CROSS = [
    ("P6.6", "WC230-S01", "Lifecycle: P6.6 consumes the WC-230 termination event"),
    ("P6.6", "WC230-S02", "Lifecycle: election state"),
    ("P6.6", "WC230-S03", "Lifecycle: credits"),
    ("P6.6", "WC230-S04", "Lifecycle: skill removal"),
    ("P6.6", "WC230-S06", "Lifecycle: grace and suspension"),
    ("P6.6", "WC230-S07", "Lifecycle: credit notes"),
    ("P6.6", "WC230-S08", "Lifecycle: migration"),
    ("WC230-S05", "P6.11", "Top-up lots are produced by WC-229 P6.11"),
    ("P4.6", "WC231-S01", "Learning storage: payload write path"),
    ("P4.6", "WC231-S04", "Learning storage: consent gate"),
    ("P4.6", "WC231-S05", "Learning storage: export"),
    ("P4.7", "WC231-S07", "Reconciliation chain"),
    ("P4.7", "WC231-S08", "Matching"),
    ("P4.7", "WC231-S09", "Corrected-figure disclosure"),
    ("P4.7", "WC231-S10", "Atomic add-and-reconcile"),
]
# A rule that must hold: a consumer must not be a provider's ancestor (checked as acyclicity) and these pairs must never be edges.
FORBIDDEN = [("WC230-S01", "P6.6"), ("WC230-S02", "P6.6"), ("WC230-S03", "P6.6"), ("WC230-S04", "P6.6"), ("WC230-S05", "P6.6")]

ADR_GATES = {
    "G-04-066": "ADR-066 Addendum 1 accepted (cost-floor and cap accounting)",
    "G-04-068": "ADR-068 Amendment 1 accepted (payload-store lesson text)",
    "G-04-074": "ADR-074 Amendment 1 accepted (capability planning)",
    "G-04-069": "ADR-069 Addendum 1 accepted (consent and withdrawal)",
}
# Increments gated by exactly the ADR they use (a story waits only for the ADR it needs).
ADR_EDGES = [
    ("P6.11", "G-04-066"),
    ("P6.8", "G-04-066"),
    ("WC231-S01", "G-04-068"),
    ("WC231-S02", "G-04-068"),
    ("WC231-S03", "G-04-068"),
    ("WC231-S07", "G-04-068"),
    ("WC231-S10", "G-04-068"),
    ("WC231-S04", "G-04-069"),
    ("P3.4", "G-04-069"),
    ("P1.7", "G-04-074"),
    ("P6.9", "G-04-074"),
    ("P4.6", "WC231-S12"),
]
# Gate kinds. Only implementation gates (an ADR a story uses) are graph prerequisites. Evidence, qualification and activation gates (counsel, measurement,
# reviewers, vendor, admission, activation, deployment) are in registers/dependency-and-gate-register.csv and never block unrelated engineering.
GATE_KINDS = {
    "G-04-066": "implementation",
    "G-04-068": "implementation",
    "G-04-069": "implementation",
    "G-04-074": "implementation",
}


def expand_ranges(text: str, story: str) -> list[str]:
    """Every member of ranges such as 'S01 to S08' or 'P6.1 to P6.3', then single tokens, in the owning contract's namespace."""
    prefix = story.split("-")[0] if story.startswith("WC23") else ""
    out: list[str] = []

    def full(tok: str) -> str:
        return f"{prefix}-{tok}" if re.fullmatch(r"S\d+", tok) else tok

    for m in re.finditer(r"(WC23[01]-S|S)(\d+) to (?:WC23[01]-S|S)(\d+)", text):
        width = len(m.group(2))
        for n in range(int(m.group(2)), int(m.group(3)) + 1):
            out.append(full(f"S{n:0{width}d}"))
    text = re.sub(r"(WC23[01]-S|S)(\d+) to (?:WC23[01]-S|S)(\d+)", " ", text)
    for m in re.finditer(r"(P\d)\.(\d+) to (P\d)\.(\d+)", text):
        for n in range(int(m.group(2)), int(m.group(4)) + 1):
            out.append(f"{m.group(1)}.{n}")
    text = re.sub(r"P\d\.\d+ to P\d\.\d+", " ", text)
    out.extend(full(t) for t in TOKEN.findall(text))
    return sorted(set(out))


def self_test() -> list[str]:
    errors: list[str] = []
    got = expand_ranges("S01 to S04", "WC230-S10")
    if got != ["WC230-S01", "WC230-S02", "WC230-S03", "WC230-S04"]:
        errors.append(f"range expansion wrong: {got}")
    if expand_ranges("P6.1 to P6.3, WD-07", "P6.9") != ["P6.1", "P6.2", "P6.3"]:
        errors.append("story range expansion wrong")
    if expand_ranges("S01; WC-229 P6.11", "WC230-S05") != ["P6.11", "WC230-S01"]:
        errors.append("mixed tokens wrong")
    for needed in (("P3.4", "G-04-069"), ("P4.6", "WC231-S12"), ("P1.7", "G-04-074"), ("WC231-S04", "G-04-069")):
        if needed not in ADR_EDGES:
            errors.append(f"missing gate edge {needed}")
    return errors


def parse() -> tuple[dict[str, str], list[tuple[str, str, str]]]:
    nodes: dict[str, str] = {}
    edges: list[tuple[str, str, str]] = []
    for contract, path in CONTRACTS.items():
        for line in path.read_text(encoding="utf-8").splitlines():
            m = ROW.match(line)
            if not m:
                continue
            story = m.group("id")
            nodes[story] = contract
            for dep in expand_ranges(m.group("needs"), story):
                edges.append((story, dep, "declared"))
    return nodes, edges


def analyse() -> tuple[list[list[str]], list[list[str]], list[str]]:
    nodes, edges = parse()
    for g in ADR_GATES:
        nodes[g] = "ADR gate"
    for a, b, why in CROSS:
        edges.append((a, b, why))
    for a, g in ADR_EDGES:
        edges.append((a, g, "ADR acceptance gate"))
    problems: list[str] = []
    for a, b, _ in edges:
        for n in (a, b):
            if n not in nodes:
                problems.append(f"unknown node {n} in edge {a} -> {b}")
    for a, b in FORBIDDEN:
        if any(x == a and y == b for x, y, _ in edges):
            problems.append(f"forbidden edge {a} -> {b}")
    deps: dict[str, set[str]] = {n: set() for n in nodes}
    for a, b, _ in edges:
        if a in deps and b in nodes:
            deps[a].add(b)
    layer: dict[str, int] = {}
    remaining = set(nodes)
    level = 0
    while remaining:
        ready = sorted(n for n in remaining if all(d in layer for d in deps[n]))
        if not ready:
            problems.append("cycle among: " + ", ".join(sorted(remaining)))
            break
        for n in ready:
            layer[n] = level
        remaining -= set(ready)
        level += 1
    edge_rows = [[a, nodes.get(a, "?"), b, nodes.get(b, "?"), why] for a, b, why in sorted(set(edges))]
    layer_rows = [[str(layer.get(n, -1)), n, nodes[n]] for n in sorted(nodes, key=lambda n: (layer.get(n, 99), n))]
    return edge_rows, layer_rows, problems


def render() -> tuple[str, str, list[str]]:
    edge_rows, layer_rows, problems = analyse()
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["consumer", "consumer_contract", "provider", "provider_contract", "reason"])
    w.writerows(edge_rows)
    by_layer: dict[str, list[str]] = {}
    for lv, n, c in layer_rows:
        by_layer.setdefault(lv, []).append(f"{n} ({c})")
    lines = [
        "# WC-229, WC-230 and WC-231: cross-contract dependency graph and closure sequence",
        "",
        "Generated by `scripts/professional_evaluation/wc229_dependency_graph.py` (do not edit by hand). Preparation only: the sequence orders future work, it authorises none.",
        "",
        f"Nodes: {len(layer_rows)}; edges: {len(edge_rows)}; problems: {len(problems)}. The graph is acyclic when the problem list is empty.",
        "",
        "Rules checked: every referenced story exists; no cycle; WC-230 never depends on WC-229 P6.6 (WC-230 emits the termination event and WBE refuses reserves; P6.6 stops DMA production and consumes WC-230); WC-230 S05 waits for WC-229 P6.11; P4.6 and P4.7 consume WC-231; each ADR is its own gate and a story waits only for the ADR it uses.",
        "",
        "## Closure sequence (each layer can proceed once the layers above it are done; stories in a layer are independent)",
        "",
    ]
    for lv in sorted(by_layer, key=int):
        lines.append(f"**Layer {lv}:** " + "; ".join(by_layer[lv]))
        lines.append("")
    lines += [
        "## Closure order after the preparation",
        "",
        "Independent review closure, then the preparation-only pull request, then CI and governance checks, then Founder merge approval, then merge, then a recorded merged-main baseline, then separate implementation authorisation. Merging issues no instrument and accepts no ADR.",
        "",
    ]
    return buf.getvalue(), "\n".join(lines), problems


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    args = p.parse_args(argv)
    test_errors = self_test()
    if test_errors:
        print("\n".join(test_errors))
        return 1
    csv_text, md, problems = render()
    if problems:
        print("\n".join(problems))
        return 1
    if args.write:
        OUT_CSV.write_text(csv_text, encoding="utf-8")
        OUT_MD.write_text(md, encoding="utf-8")
        print("wrote dependency graph")
        return 0
    stale = [
        str(path.name)
        for path, text in ((OUT_CSV, csv_text), (OUT_MD, md))
        if not path.exists() or path.read_text(encoding="utf-8") != text
    ]
    print("STALE: " + ", ".join(stale) if stale else "dependency graph current and acyclic")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
