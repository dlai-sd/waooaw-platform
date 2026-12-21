"""The observation record, its observation context and the comparability check."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §5 (observation record and context)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R001, WC224-R003, WC224-R007, WC224-R016
# Constitutional basis: C-049, C-059, C-062

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from enum import StrEnum

from .capability import (
    DEFAULT_CAPABILITIES,
    CapabilityError,
    SourceCapability,
    SourceClass,
    VisibilityClass,
    capability_for,
)
from .evidence import (
    OBSERVATION_EVIDENCE_KIND,
    EvidenceError,
    EvidenceKind,
    ObservationKind,
    UntrustedText,
    require_aware,
    require_text,
)
from .target import TargetIdentity

NOT_APPLICABLE = "NOT_APPLICABLE"
_VIEWPORT = re.compile(r"^(?P<width>[1-9]\d{1,4})x(?P<height>[1-9]\d{1,4})$")


class Session(StrEnum):
    ANONYMOUS = "ANONYMOUS"
    AUTHENTICATED = "AUTHENTICATED"


class Origin(StrEnum):
    """Every observation says whether it is synthetic. A synthetic result is never customer outcome proof."""

    SYNTHETIC = "SYNTHETIC"
    LIVE = "LIVE"


class ObservationError(EvidenceError):
    """An observation record is missing a field that applies to it, or carries one that does not."""


def viewport_class(viewport: str) -> str:
    """Desktop, tablet or mobile, from a `WIDTHxHEIGHT` viewport. Pages may show different text on different classes."""
    if viewport == NOT_APPLICABLE:
        return NOT_APPLICABLE
    match = _VIEWPORT.fullmatch(viewport)
    if match is None:
        raise ObservationError("viewport must be WIDTHxHEIGHT or NOT_APPLICABLE")
    width = int(match.group("width"))
    return "DESKTOP" if width >= 1024 else "TABLET" if width >= 600 else "MOBILE"


@dataclass(frozen=True)
class ObservationContext:
    """The conditions of one observation. Baseline and verification must be made under comparable conditions."""

    url: str
    retrieved_at: datetime
    rendering_method: str
    response_status: int
    browser_family: str
    browser_version: str
    viewport: str
    session: Session
    cache_conditions: str
    cache_bypass: bool = False
    cache_stale_suspected: bool = False

    def __post_init__(self) -> None:
        for name in ("url", "rendering_method", "browser_family", "browser_version", "viewport", "cache_conditions"):
            require_text(getattr(self, name), name)
        require_aware(self.retrieved_at, "retrieved_at")
        if not isinstance(self.response_status, int) or not 100 <= self.response_status <= 599:
            raise ObservationError("response_status must be an HTTP status code")
        if not isinstance(self.session, Session):
            raise ObservationError("session must be ANONYMOUS or AUTHENTICATED")
        viewport_class(self.viewport)


def context_differences(baseline: ObservationContext, later: ObservationContext) -> tuple[str, ...]:
    """Why two contexts are not comparable. A forced cache bypass is not an ordinary visitor's view and is never comparable."""
    reasons: list[str] = []
    if baseline.rendering_method != later.rendering_method:
        reasons.append("rendering_method")
    if baseline.browser_family != later.browser_family:
        reasons.append("browser_family")
    if viewport_class(baseline.viewport) != viewport_class(later.viewport):
        reasons.append("viewport_class")
    if baseline.session != later.session:
        reasons.append("session")
    if baseline.cache_bypass or later.cache_bypass:
        reasons.append("cache_bypass")
    return tuple(reasons)


@dataclass(frozen=True)
class Observation:
    """One observation. Content is untrusted data, stored exactly as read."""

    observation_id: str
    kind: ObservationKind
    provider: str
    adapter_version: str
    renderer: str | None
    api_version: str | None
    source_is_api: bool
    field: str
    source_class: SourceClass
    visibility_class: VisibilityClass
    observed_at: datetime
    target: TargetIdentity
    context: ObservationContext
    content: UntrustedText
    origin: Origin
    capabilities: Mapping[tuple[str, ObservationKind], SourceCapability] | None = dataclass_field(
        default=None, compare=False, repr=False
    )

    def __post_init__(self) -> None:
        for name in ("observation_id", "provider", "adapter_version", "field"):
            require_text(getattr(self, name), name)
        require_aware(self.observed_at, "observed_at")
        if not isinstance(self.kind, ObservationKind):
            raise ObservationError("kind must be an ObservationKind")
        if not isinstance(self.origin, Origin):
            raise ObservationError("origin must say SYNTHETIC or LIVE")
        if not isinstance(self.content, UntrustedText):
            raise EvidenceError("observed content must be UntrustedText")
        rendered = self.kind in {ObservationKind.RENDERED_DOM, ObservationKind.ANONYMOUS_PUBLIC_VIEW}
        if rendered:
            require_text(self.renderer, "renderer")
        # A website observation has no API and therefore no API version: one is never invented to satisfy a schema.
        if self.source_is_api:
            require_text(self.api_version, "api_version")
        elif self.api_version is not None:
            raise ObservationError("API_VERSION_NOT_APPLICABLE: the source is not an API")
        if self.kind is ObservationKind.ANONYMOUS_PUBLIC_VIEW and (
            self.context.session is not Session.ANONYMOUS or self.visibility_class is not VisibilityClass.ANONYMOUS_PUBLIC_VIEW
        ):
            raise ObservationError("KIND_CONTEXT_MISMATCH: an anonymous public view needs an anonymous session and visibility")
        capability = capability_for(self.provider, self.kind, self.capabilities or DEFAULT_CAPABILITIES)
        if self.field not in capability.fields:
            raise CapabilityError(f"FIELD_NOT_IN_CAPABILITY: {self.provider} cannot provide {self.field}")
        if capability.is_api != self.source_is_api:
            raise ObservationError("SOURCE_API_MISMATCH: the declaration and the record disagree on whether the source is an API")
        if capability.visibility_class is not self.visibility_class or capability.source_class is not self.source_class:
            raise ObservationError("CLASS_MISMATCH: the record's source or visibility class differs from the declared capability")

    @property
    def evidence_kind(self) -> EvidenceKind:
        return OBSERVATION_EVIDENCE_KIND[self.kind]

    @property
    def text(self) -> str:
        """The observed text, for comparison only."""
        return self.content.as_data()


def ensure_observation_evidence(item: object) -> Observation:
    """A model proposal, an owner claim or anything else is refused as observation evidence."""
    if isinstance(item, Observation):
        return item
    kind = getattr(item, "evidence_kind", None)
    label = kind.value if isinstance(kind, EvidenceKind) else type(item).__name__
    raise EvidenceError(f"NOT_OBSERVATION_EVIDENCE: {label} cannot be offered as an observation")
