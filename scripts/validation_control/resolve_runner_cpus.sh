#!/bin/sh
# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md §5 S07 (WC233-R007)
# Constitutional basis: C-059 (Implementation Traceability), C-080 (Docker Test Isolation)
#
# Runner-aware CPU allocation for a heavy catalog gate: the CPU count of the runner the job actually received, never below
# the historical floor and never above an explicit ceiling. The ceiling leaves the sibling PostgreSQL containers and the
# Docker daemon their share of a small runner and keeps the allocation from silently growing on a larger runner.
#
#   scripts/validation_control/resolve_runner_cpus.sh            prints the integer allocation
#
# Inputs (all optional): WAOOAW_AVAILABLE_CPUS (default: nproc), WAOOAW_CPU_FLOOR (default 2), WAOOAW_CPU_CEILING (default 4).
set -eu

available=${WAOOAW_AVAILABLE_CPUS:-$(nproc)}
floor=${WAOOAW_CPU_FLOOR:-2}
ceiling=${WAOOAW_CPU_CEILING:-4}

for value in "$available" "$floor" "$ceiling"; do
    case "$value" in
        ''|*[!0-9]*) printf 'CPU allocation inputs must be positive integers, got: %s\n' "$value" >&2; exit 2 ;;
    esac
done
if [ "$floor" -lt 1 ] || [ "$ceiling" -lt "$floor" ]; then
    printf 'CPU floor must be at least 1 and not above the ceiling (floor=%s ceiling=%s)\n' "$floor" "$ceiling" >&2
    exit 2
fi

allocation=$available
[ "$allocation" -lt "$floor" ] && allocation=$floor
[ "$allocation" -gt "$ceiling" ] && allocation=$ceiling
printf '%s\n' "$allocation"
