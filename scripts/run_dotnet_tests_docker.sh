#!/bin/sh
# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R010 (A10: the Business Platform suite with the Docker socket, as CI runs it)
# Constitutional basis: C-080
# Usage: scripts/run_dotnet_tests_docker.sh [--filter "FullyQualifiedName~Wc228"]
# Without the socket the Testcontainers (PostgreSQL) tests cannot start a database and fail; this is the one invocation that runs all of them.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
exec scripts/validation_control/run_with_docker_socket.sh docker compose --profile test-dotnet run --rm --pull never \
    -v /var/run/docker.sock:/var/run/docker.sock test-runner-dotnet sh scripts/validation_control/run_wc120_dotnet_test.sh "$@"
