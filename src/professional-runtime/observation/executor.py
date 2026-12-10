"""The executor the Constitutional Tool Gateway calls, and a sync bridge to the gateway. No adapter is reachable any other way."""

# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §5 and §8 (GC-R001: observe.read only through the gateway)
# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §6.1 (observe.read through the gateway)
# Constitutional basis: C-041, C-062, C-063
from __future__ import annotations

import asyncio
import concurrent.futures
from collections.abc import Callable, Mapping
from typing import Any, Protocol

from observation.adapters import SourceAdapter, guard
from observation.facts import ObservationRequest
from tool_handlers import ToolContext


class ObservationExecutor:
    """Matches the gateway's ToolExecutor. The gateway has already verified a RESERVED receipt and the Constitutional Engine decision."""

    def __init__(self, adapters: Mapping[str, SourceAdapter]) -> None:
        self._adapters = dict(adapters)

    async def __call__(self, tool_name: str, args: dict[str, Any], token: str | None, config: Any) -> dict[str, Any]:
        adapter = self._adapters.get(args["source"])
        if tool_name != "observe.read" or adapter is None:
            raise RuntimeError("observation source has no adapter")
        request = ObservationRequest(
            source=args["source"],
            target=args["target"],
            question=args["question"],
            purpose=args["purpose"],
            relationship_id=args["relationshipId"],
            window_days=args.get("windowDays"),
            target_class=args.get("targetClass"),
        )
        # Run the blocking port call off the event loop.
        result = await asyncio.get_running_loop().run_in_executor(None, guard, adapter, request)
        return {
            "status": result.status,
            "facts": result.facts,
            "limitations": result.limitations,
            "reads": result.reads,
        }


class GatewayPort(Protocol):  # pragma: no cover
    def call(self, tool_name: str, args: dict[str, Any], context: ToolContext) -> dict[str, Any]: ...


class SyncGateway:
    """Runs the async ConstitutionalToolGateway for the synchronous tool loop. The session is built from the invocation, never from the skill."""

    def __init__(self, gateway: Any, session: Callable[[ToolContext], Any]) -> None:
        self._gateway = gateway
        self._session = session

    def call(self, tool_name: str, args: dict[str, Any], context: ToolContext) -> dict[str, Any]:
        coroutine = self._gateway.call(tool_name, args, self._session(context))
        # A thread of its own, because the loop that calls us may already be running an event loop.
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            result = pool.submit(asyncio.run, coroutine).result()
        if result.error is not None:
            return {"status": "source_unavailable", "facts": [], "limitations": ["The source could not be read"], "reads": 0}
        return dict(result.result or {})
