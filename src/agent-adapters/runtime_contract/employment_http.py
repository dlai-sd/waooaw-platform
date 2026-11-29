"""The private-listener application of a domain adapter: the employment router and the link probe, and nothing else."""

# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md section A.5 and A.6; adr/ADR-049-agent-runtime-adapter-transport-and-isolation.md
# Constitutional basis: C-002, C-003, C-005, C-023, C-035, C-059, C-063, C-065

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import NoReturn

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .adapter import AdapterContractError
from .employment import EmploymentDomainSemantics
from .employment_channel import (
    SERVICE_LINK_ROUTE,
    TARGET_NAME,
    EmploymentChannelAuthorizer,
    problem_response,
)
from .employment_routes import register_employment_routes
from .runtime_workload_credentials import CredentialHolder
from .workload_identity import ServiceAuthError

LOGGER = logging.getLogger(__name__)
CONTEXT_UNAVAILABLE = "DOMAIN_CONTEXT_UNAVAILABLE"
ANONYMOUS_CORRELATION_ID = "00000000-0000-0000-0000-000000000000"


def context_unavailable(*_arguments: object) -> NoReturn:
    """Relationship context is not held by the adapter; a later step supplies it inside the signed request (ADR-059 A.6)."""
    raise AdapterContractError(CONTEXT_UNAVAILABLE, ANONYMOUS_CORRELATION_ID)


def create_employment_app(
    employment_semantics: EmploymentDomainSemantics,
    holder: CredentialHolder,
    authorizer: EmploymentChannelAuthorizer | None = None,
) -> FastAPI:
    channel = authorizer or EmploymentChannelAuthorizer(holder)

    @asynccontextmanager
    async def lifespan(_application: FastAPI) -> AsyncIterator[None]:
        stop = asyncio.Event()
        refresh = asyncio.create_task(holder.run(stop), name="workload-credential-refresh") if holder.refreshable else None
        try:
            yield
        finally:
            stop.set()
            if refresh is not None:
                await refresh

    app = FastAPI(
        title="WAOOAW Domain Adapter Employment Channel",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
    )
    register_employment_routes(app, employment_semantics, channel)
    app.add_api_route(SERVICE_LINK_ROUTE, channel.probe, methods=["GET"], include_in_schema=False)

    @app.exception_handler(ServiceAuthError)
    async def service_auth_error(request: Request, error: ServiceAuthError) -> JSONResponse:
        LOGGER.warning("service_auth decision=deny target=%s reason_class=%s", TARGET_NAME, error.code)
        return problem_response(error, request.headers.get("X-Correlation-ID", ""))

    @app.exception_handler(AdapterContractError)
    async def contract_error(_request: Request, error: AdapterContractError) -> JSONResponse:
        status = 503 if error.retryable or error.code == CONTEXT_UNAVAILABLE else 409
        return JSONResponse(
            status_code=status,
            media_type="application/problem+json",
            content={
                "type": f"https://waooaw.com/problems/{error.code.lower().replace('_', '-')}",
                "title": "Adapter request could not be completed",
                "status": status,
                "code": error.code,
                "correlationId": error.correlation_id,
                "retryable": error.retryable,
            },
        )

    return app
