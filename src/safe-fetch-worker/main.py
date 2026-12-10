"""Starts the fetch worker on port 8080."""

# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §4.1 (App, target port 8080)
# Constitutional basis: C-041
from __future__ import annotations

import uvicorn
from fetch_app import build_from_environment

if __name__ == "__main__":  # pragma: no cover
    uvicorn.run(build_from_environment(), host="0.0.0.0", port=8080, access_log=False)  # noqa: S104
