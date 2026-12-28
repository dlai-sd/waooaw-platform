#!/bin/sh
# Implements: validation/evidence/wc229/wc229-reproducibility-procedure.md (IR3-45: one command regenerates and checks every WC-229 artifact from a clean checkout)
# Constitutional basis: C-059 (Implementation Traceability); C-080 (Docker-only execution)
# Usage: scripts/professional_evaluation/wc229_run_all.sh --check | --write
# Runs only inside the Docker test runner image. No network, model or spend. The research archive is committed and checksum-verified.
set -eu
mode="${1:---check}"
case "$mode" in --check | --write) ;; *) echo "usage: $0 --check|--write" >&2; exit 2 ;; esac
image="${WC229_RUNNER_IMAGE:-waooaw-platform-test-runner-python:local}"
root="$(cd "$(dirname "$0")/../.." && pwd)"
run() {
    docker run -i --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONPATH=scripts -v "$root:/workspace" -w /workspace "$image" "$@"
}
failed=0
for module in wc229_traceability wc229_csa_register wc229_cba_model wc229_workstream_map wc229_dependency_graph wc229_strategic_plan wc229_adr_acceptance wc229_founder_package wc229_expertise_index wc229_expertise_coverage wc229_capability_inventory wc229_capability_availability; do
    echo "== $module $mode"
    run python -m "professional_evaluation.$module" "$mode" || failed=1
done
echo "== wc229_contract_simulation $mode"
run python scripts/professional_evaluation/wc229_contract_simulation.py "$mode" || failed=1
echo "== wc229_consistency_check"
run python -m professional_evaluation.wc229_consistency_check || failed=1
echo "== wc229_financial_state"
run python -m professional_evaluation.wc229_financial_state --check || failed=1
for pair in "WC-229:dma-professional-competency-upgrade" "WC-230:employment-lifecycle-pro-rata-conformance" "WC-231:learning-ledger-text-storage-and-erasure"; do
    wc="${pair%%:*}"
    slug="${pair#*:}"
    echo "== ledger $wc"
    run python scripts/validate_requirement_ledger.py --ledger "work-contracts/$wc-requirements.yaml" --contract "work-contracts/$wc-$slug.md" || failed=1
done
if [ "$failed" -ne 0 ]; then
    echo "WC-229 reproducibility: FAIL" >&2
    exit 1
fi
echo "WC-229 reproducibility: PASS"
