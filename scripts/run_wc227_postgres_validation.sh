#!/usr/bin/env bash
# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder direction on H5 (2026-12-25)
# Constitutional basis: C-059 (Implementation Traceability)
#
# Validates the conversation history query and the PREPARED message-references migration against a throwaway local PostgreSQL that has the repository's
# whole init chain applied. Everything runs in Docker; nothing touches a shared environment, and the database is removed at the end. The migration is
# applied only to this throwaway database.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${root}"
network="wc227-validation-net"
database="wc227-validation-pg"
evidence_dir="${root}/test-results/wc227-postgres"
image="${WC227_POSTGRES_IMAGE:-pgvector/pgvector:pg16}"
runner="${WAOOAW_RUNNER_DOTNET_IMAGE:-waooaw-platform-test-runner-dotnet:local}"
password="wc227-local-validation-only"
expected_tests=5

cleanup() {
  docker rm -f "${database}" >/dev/null 2>&1 || true
  docker network rm "${network}" >/dev/null 2>&1 || true
}
trap cleanup EXIT
cleanup

mkdir -p "${evidence_dir}"
rm -f "${evidence_dir}/executed.txt" "${evidence_dir}/init.log"
docker network create "${network}" >/dev/null
docker run -d --name "${database}" --network "${network}" \
  -e POSTGRES_USER=waooaw -e POSTGRES_PASSWORD="${password}" -e POSTGRES_DB=waooaw \
  -v "${root}/infrastructure/postgres/init:/docker-entrypoint-initdb.d:ro" \
  "${image}" >/dev/null

# The init chain restarts the server once; ready means the second start after "init process complete".
for _ in $(seq 1 180); do
  if docker logs "${database}" 2>&1 | grep -q "PostgreSQL init process complete" \
    && docker exec "${database}" pg_isready -U waooaw -d waooaw >/dev/null 2>&1 \
    && [ "$(docker logs "${database}" 2>&1 | grep -c 'database system is ready to accept connections')" -ge 2 ]; then
    break
  fi
  sleep 2
done
docker logs "${database}" > "${evidence_dir}/init.log" 2>&1 || true
if ! docker exec "${database}" psql -U waooaw -d waooaw -tAc "SELECT to_regclass('business.conversation_messages') IS NOT NULL" | grep -q t; then
  echo "the init chain did not create business.conversation_messages; see ${evidence_dir}/init.log" >&2
  exit 1
fi

docker run --rm --network "${network}" --user 1000:1000 --read-only \
  --tmpfs /tmp:size=2g,mode=1777,exec --cap-drop ALL --security-opt no-new-privileges:true \
  -v "${root}:/workspace:ro" -v "${evidence_dir}:/evidence" \
  -e HOME=/tmp -e GITHUB_WORKSPACE=/workspace \
  -e WC227_POSTGRES_CONNECTION="Host=${database};Port=5432;Database=waooaw;Username=waooaw;Password=${password}" \
  -e WC227_POSTGRES_EVIDENCE_FILE=/evidence/executed.txt \
  "${runner}" sh scripts/validation_control/run_wc120_dotnet_test.sh \
  --filter "FullyQualifiedName~Wc227ConversationHistoryPostgres" --logger "console;verbosity=minimal"

executed="$(sort -u "${evidence_dir}/executed.txt" 2>/dev/null | wc -l)"
if [ "${executed}" -ne "${expected_tests}" ]; then
  echo "only ${executed} of ${expected_tests} PostgreSQL tests actually ran; a pass without them is not a pass" >&2
  exit 1
fi
echo "wc227 postgres validation: ${executed} tests ran against a real PostgreSQL with the repository init chain and the prepared migration"
