# Implements: architecture/reference/components/professional-runtime.md §7
# Implements: adr/ADR-049-agent-runtime-adapter-transport-and-isolation.md §Decision
# Constitutional basis: C-023, C-035, C-059, C-079
"""The production factory of the adapter execution gateway the employed turn uses for verification and proposals.

Off unless EMPLOYED_ADAPTER_GATEWAY_ENABLED is exactly "true". It reaches only the adapters named in EMPLOYED_ADAPTERS, a JSON list of
{"name": <registry target name>, "baseUrl": "https://..."} (the names come from configuration, never from code), with the same private transport
credentials the Trial client uses (PR_SERVICE_JWT_SECRET bearer and the PR workload URI). Unconfigured or invalid means no gateway (None), and the
employed turn then reads every verdict as INDETERMINATE exactly as before. The gateway still verifies each descriptor against the pinned activation
before anything is sent."""

from __future__ import annotations

import json
import logging
import re
import threading
from collections.abc import Mapping
from dataclasses import asdict
from types import SimpleNamespace
from typing import Any

import httpx

from adapter_gateway import AdapterGatewayError, AdapterResolver, AgentRuntimeAdapterGateway, ResolvedAdapter

logger = logging.getLogger(__name__)

ENABLED_ENVIRONMENT = "EMPLOYED_ADAPTER_GATEWAY_ENABLED"
ADAPTERS_ENVIRONMENT = "EMPLOYED_ADAPTERS"
_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


def _camel(name: str) -> str:
    head, *tail = name.split("_")
    return head + "".join(part.title() for part in tail)


def _wire_envelope(envelope: Any) -> dict[str, Any]:
    values = {_camel(key): value for key, value in asdict(envelope).items() if value is not None}
    values["deadline"] = envelope.deadline_utc().isoformat()
    return values


class HttpAdapterClient:
    """AdapterClient over the private adapter transport (synchronous: the employed turn runs on a worker thread)."""

    def __init__(self, base_url: str, bearer: str, workload_uri: str, client: httpx.Client) -> None:
        self._base_url = base_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {bearer}", "X-WAOOAW-Workload-URI": workload_uri}
        self._client = client

    def _send(self, method: str, path: str, body: Mapping[str, Any] | None = None) -> Any:
        try:
            response = self._client.request(method, f"{self._base_url}{path}", json=body, headers=self._headers)
        except httpx.HTTPError as error:
            raise AdapterGatewayError("ADAPTER_UNAVAILABLE", True) from error
        try:
            answer = response.json()
        except ValueError:
            answer = {}
        if response.status_code >= 400:
            code = answer.get("code") if isinstance(answer, dict) else None
            raise AdapterGatewayError(code if isinstance(code, str) else "ADAPTER_UNAVAILABLE", response.status_code >= 500)
        return answer

    def describe(self) -> Any:
        raw = self._send("GET", "/internal/v1/descriptor")
        return SimpleNamespace(
            protocol_version=raw["protocolVersion"],
            compatible_minor_versions=tuple(raw.get("compatibleMinorVersions", ())),
            professional_type_id=raw["professionalTypeId"],
            professional_version=raw["professionalVersion"],
            artifact_digest=raw["artifactDigest"],
            admission_content_digest=raw["admissionContentDigest"],
            pac_digest=raw["pacDigest"],
            skill_versions=dict(raw.get("skillVersions", {})),
            capabilities=tuple(raw.get("capabilities", ())),
        )

    def execute(self, envelope: Any, payload: dict[str, Any]) -> Any:
        started = self._send("POST", "/internal/v1/invocations", {"envelope": _wire_envelope(envelope), "payload": payload})
        if not isinstance(started, dict) or started.get("state") != "SUCCEEDED":
            raise AdapterGatewayError("ADAPTER_UNAVAILABLE")
        return self.result(envelope, envelope.invocation_id)

    def result(self, envelope: Any, invocation_id: str) -> Any:
        return self._send("GET", f"/internal/v1/invocations/{invocation_id}/result", {"envelope": _wire_envelope(envelope)})

    def status(self, envelope: Any, invocation_id: str) -> Any:
        return self._send("GET", f"/internal/v1/invocations/{invocation_id}", {"envelope": _wire_envelope(envelope)})

    def cancel(self, envelope: Any, invocation_id: str) -> Any:
        return self._send("POST", f"/internal/v1/invocations/{invocation_id}:cancel", {"envelope": _wire_envelope(envelope)})

    def emergency_stop(self, envelope: Any, stop_evidence_ref: str) -> dict[str, str]:
        body = {"envelope": _wire_envelope(envelope), "stopEvidenceRef": stop_evidence_ref}
        return dict(self._send("POST", f"/internal/v1/relationships/{envelope.relationship_id}:emergency-stop", body))

    def resume(self, envelope: Any) -> dict[str, str]:
        return dict(
            self._send(
                "POST", f"/internal/v1/relationships/{envelope.relationship_id}:resume", {"envelope": _wire_envelope(envelope)}
            )
        )

    def submit_tool_results(self, envelope: Any, invocation_id: str, request: dict[str, Any]) -> Any:
        return self._send(
            "POST", f"/internal/v1/invocations/{invocation_id}/tool-results", {"envelope": _wire_envelope(envelope), **request}
        )

    def tool_declarations(self) -> dict[str, Any]:
        return dict(self._send("GET", "/internal/v1/tool-declarations"))


class ConfiguredAdapterResolver(AdapterResolver):
    """Resolves an adapter only when its base URL is configured: the descriptor is read once, and its professional, version and artifact digest must
    be exactly the ones asked for. Anything else is ADAPTER_NOT_ACCESSIBLE."""

    def __init__(
        self, adapters: Mapping[str, HttpAdapterClient], target_uris: Mapping[str, str], urls: Mapping[str, str]
    ) -> None:
        super().__init__()
        self._adapters, self._target_uris, self._urls = dict(adapters), dict(target_uris), dict(urls)
        self._cache: dict[tuple[str, str, str, str], ResolvedAdapter] = {}
        self._lock = threading.Lock()

    def resolve(
        self, environment: str, professional_type_id: str, professional_version: str, artifact_digest: str
    ) -> ResolvedAdapter:
        key = (environment, professional_type_id, professional_version, artifact_digest)
        with self._lock:
            if key in self._cache:
                return self._cache[key]
        for name, client in self._adapters.items():
            try:
                descriptor = client.describe()
            except Exception as error:
                logger.debug("adapter describe failed: %s", type(error).__name__)
                continue
            if (descriptor.professional_type_id, descriptor.professional_version, descriptor.artifact_digest) != key[1:]:
                continue
            binding = SimpleNamespace(
                environment=environment,
                activation=None,
                protocol_version=descriptor.protocol_version,
                conformance_digest=descriptor.pac_digest,
                isolation_profile="ONE_ARTIFACT_PER_DEPLOYMENT",
                private_endpoint=self._urls[name],
                workload_uri_san=self._target_uris[name],
                audience=name,
            )
            resolved = ResolvedAdapter(binding=binding, client=client)  # type: ignore[arg-type]
            with self._lock:
                self._cache[key] = resolved
            return resolved
        raise AdapterGatewayError("ADAPTER_NOT_ACCESSIBLE")


def _target_uri(workload_uri: str, target: str) -> str:
    return workload_uri.rsplit("/", 1)[0] + "/" + target


def build_adapter_gateway(
    environ: Mapping[str, str], *, bearer: str | None, workload_uri: str | None, timeout: float = 30.0
) -> AgentRuntimeAdapterGateway | None:
    """The gateway, or None when the switch is off or nothing valid is configured. `EMPLOYED_ADAPTERS` is a JSON list of {"name": <registry target
    name>, "baseUrl": "https://..."}; an entry that is not that shape, or not https, is not registered, and malformed JSON registers nothing."""
    if environ.get(ENABLED_ENVIRONMENT) != "true" or not bearer or not workload_uri:
        return None
    try:
        configured = json.loads(environ.get(ADAPTERS_ENVIRONMENT, "") or "[]")
    except ValueError:
        return None
    if not isinstance(configured, list):
        return None
    adapters: dict[str, HttpAdapterClient] = {}
    uris: dict[str, str] = {}
    urls: dict[str, str] = {}
    http = httpx.Client(timeout=timeout, follow_redirects=False, trust_env=False)
    for entry in configured:
        name = entry.get("name") if isinstance(entry, dict) else None
        url = entry.get("baseUrl") if isinstance(entry, dict) else None
        if not isinstance(name, str) or not _NAME.fullmatch(name) or not isinstance(url, str) or not url.startswith("https://"):
            logger.error("An employed adapter entry is not a name with an https address: it is not registered")
            continue
        adapters[name], uris[name], urls[name] = (
            HttpAdapterClient(url.strip(), bearer, workload_uri, http),
            _target_uri(workload_uri, name),
            url.strip(),
        )
    if not adapters:
        http.close()
        return None
    return AgentRuntimeAdapterGateway(ConfiguredAdapterResolver(adapters, uris, urls))


__all__ = [
    "ADAPTERS_ENVIRONMENT",
    "ENABLED_ENVIRONMENT",
    "ConfiguredAdapterResolver",
    "HttpAdapterClient",
    "build_adapter_gateway",
]
