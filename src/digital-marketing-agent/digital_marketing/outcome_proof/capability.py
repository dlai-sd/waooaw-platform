"""Source capability declarations: what each observation source can establish, and the check that a result stays inside it."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §5 and §12 (source capability)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R001, WC224-R002
# Constitutional basis: C-049, C-059

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from .evidence import EvidenceError, ObservationKind


class SourceClass(StrEnum):
    MERCHANT_PROVIDED = "MERCHANT_PROVIDED"
    CONSUMER_FACING = "CONSUMER_FACING"
    PUBLIC_PLACE_DATA = "PUBLIC_PLACE_DATA"
    OWNER_STATED = "OWNER_STATED"


class VisibilityClass(StrEnum):
    OWNER_AUTHORISED_VIEW = "OWNER_AUTHORISED_VIEW"
    ANONYMOUS_PUBLIC_VIEW = "ANONYMOUS_PUBLIC_VIEW"


DECLARED = "DECLARED"
UNVERIFIED_DECLARATION = "UNVERIFIED_DECLARATION"

WEBSITE_TARGET_FIELD = "website.target_text"


class CapabilityError(EvidenceError):
    """An observation names a source that is not declared, or a field its source cannot provide."""


@dataclass(frozen=True)
class SourceCapability:
    """What one source can establish. A field outside `fields` can never appear in a valid observation or fixture."""

    provider: str
    kind: ObservationKind
    fields: frozenset[str]
    source_class: SourceClass
    visibility_class: VisibilityClass
    is_api: bool
    status: str = DECLARED
    note: str = ""


def _website(provider: str, kind: ObservationKind, visibility: VisibilityClass, source_class: SourceClass) -> SourceCapability:
    return SourceCapability(
        provider=provider,
        kind=kind,
        fields=frozenset({WEBSITE_TARGET_FIELD, "http.status"}),
        source_class=source_class,
        visibility_class=visibility,
        is_api=False,
    )


# The three website observations (specification section 6). Only the anonymous public view can support VERIFIED.
WEBSITE_RAW_HTTP = _website(
    "site.raw_http", ObservationKind.RAW_HTTP_RESPONSE, VisibilityClass.ANONYMOUS_PUBLIC_VIEW, SourceClass.CONSUMER_FACING
)
WEBSITE_RENDERED_DOM = _website(
    "site.rendered_dom", ObservationKind.RENDERED_DOM, VisibilityClass.OWNER_AUTHORISED_VIEW, SourceClass.CONSUMER_FACING
)
WEBSITE_ANONYMOUS_VIEW = _website(
    "site.anonymous_public_view",
    ObservationKind.ANONYMOUS_PUBLIC_VIEW,
    VisibilityClass.ANONYMOUS_PUBLIC_VIEW,
    SourceClass.CONSUMER_FACING,
)

# A declaration only, for the finding about an existing fixture. Google is out of scope for this proof and the Places note is a
# secondary-source claim, so the declaration is not operative: verify it against Google's own field list before any use.
GOOGLE_PLACE_PUBLIC = SourceCapability(
    provider="google.place_public",
    kind=ObservationKind.PUBLIC_API_RESULT,
    fields=frozenset({"name", "category", "phone", "address", "hours", "website"}),
    source_class=SourceClass.PUBLIC_PLACE_DATA,
    visibility_class=VisibilityClass.ANONYMOUS_PUBLIC_VIEW,
    is_api=True,
    status=UNVERIFIED_DECLARATION,
    note="Secondary-source claim: the Places API returns Google's own editorial summary, not the owner-written description.",
)

DEFAULT_CAPABILITIES: Mapping[tuple[str, ObservationKind], SourceCapability] = {
    (item.provider, item.kind): item
    for item in (WEBSITE_RAW_HTTP, WEBSITE_RENDERED_DOM, WEBSITE_ANONYMOUS_VIEW, GOOGLE_PLACE_PUBLIC)
}


def capability_for(
    provider: str, kind: ObservationKind, registry: Mapping[tuple[str, ObservationKind], SourceCapability] | None = None
) -> SourceCapability:
    found = (registry or DEFAULT_CAPABILITIES).get((provider, kind))
    if found is None:
        raise CapabilityError(f"SOURCE_NOT_DECLARED: {provider} as {kind.value}")
    return found


def unsupported_fields(capability: SourceCapability, fields: Iterable[str]) -> tuple[str, ...]:
    """The fields a result carries that its declared source cannot provide."""
    return tuple(field for field in fields if field not in capability.fields)


@dataclass(frozen=True)
class FixtureFinding:
    """The result of evaluating an existing fixture against a declared capability. A finding, never an edit."""

    fixture: str
    provider: str
    unsupported: tuple[str, ...]
    declaration_status: str

    @property
    def operative(self) -> bool:
        """A finding rests on a verified declaration only when the declaration itself is verified."""
        return self.declaration_status == DECLARED


def evaluate_replay_fixture(path: Path, provider: str, capability: SourceCapability) -> FixtureFinding:
    """Read one existing replay fixture (read-only) and compare the facts its observation returns with the capability."""
    document = json.loads(path.read_text(encoding="utf-8"))
    result = document["toolResults"][f"observe.read:{provider}"]["data"]
    keys = [fact["key"] for fact in result.get("facts", [])]
    return FixtureFinding(
        fixture=path.name,
        provider=provider,
        unsupported=unsupported_fields(capability, keys),
        declaration_status=capability.status,
    )
