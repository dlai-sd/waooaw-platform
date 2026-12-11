# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §4 and §10 (the media job route of AI Runtime; WC-219 package W2)
# Constitutional basis: C-058, C-061, C-062, C-063
"""``/api/v1/internal/media``: estimate and render for Professional Runtime's MediaToolHandler, health of the scanner.

The same HS256 service credential as the voice transcription route, with its own scope (``media:render``). Every answer is the job's own
result: a refusal is a normal answer with a plain code, never an error page, and nothing here returns a URL, a path, bytes or a key.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from media import models as m
from transcription import service_authorized

router = APIRouter(prefix="/api/v1/internal/media", tags=["Media Job"])
SCOPE = "media:render"


class Identity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tenantId: str = Field(min_length=1, max_length=64)  # noqa: N815
    relationshipId: str = Field(min_length=1, max_length=64)  # noqa: N815
    invocationId: str = Field(min_length=1, max_length=128)  # noqa: N815
    toolRequestId: str = Field(min_length=1, max_length=128)  # noqa: N815


class ReceiptBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(max_length=32)
    reservationId: str = Field(default="", max_length=128)  # noqa: N815


class JobBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    identity: Identity
    args: dict[str, Any]
    receipt: ReceiptBody | None = None


def _authorized(request: Request, authorization: str | None) -> bool:
    return service_authorized(request, authorization, SCOPE)


def _closed(code: str = m.VENDOR_NOT_ENABLED) -> dict[str, Any]:
    return {"state": m.REFUSED, "errorCode": code, "decision": None}


@router.post("/health")
async def health(request: Request, authorization: str | None = Header(default=None)) -> JSONResponse:
    if not _authorized(request, authorization):
        return JSONResponse({"code": "media_unauthorized"}, status_code=401)
    scanner = getattr(request.app.state, "media_scanner", None)
    return JSONResponse({"healthy": scanner is not None and await scanner.healthy()})


async def _job(request: Request, authorization: str | None, *, render: bool) -> JSONResponse:
    if not _authorized(request, authorization):
        return JSONResponse({"code": "media_unauthorized"}, status_code=401)
    try:
        body = JobBody.model_validate_json(await request.body())
        media_request = m.MediaRequest.from_tool_call(body.identity.model_dump(), body.args)
    except (ValidationError, ValueError, TypeError):
        return JSONResponse({"code": m.INVALID_REQUEST}, status_code=422)
    service = getattr(request.app.state, "media_service", None)
    if service is None:
        return JSONResponse(_closed())
    if not render:
        return JSONResponse(await service.estimate(media_request))
    receipt = None if body.receipt is None else m.Receipt(body.receipt.status, body.receipt.reservationId)
    return JSONResponse(await service.render(media_request, receipt))


@router.post("/estimate")
async def estimate(request: Request, authorization: str | None = Header(default=None)) -> JSONResponse:
    return await _job(request, authorization, render=False)


@router.post("/render")
async def render(request: Request, authorization: str | None = Header(default=None)) -> JSONResponse:
    return await _job(request, authorization, render=True)
