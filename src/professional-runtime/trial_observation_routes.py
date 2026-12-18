# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 (WC220-R067)
# Constitutional basis: C-001, C-059, C-101
"""The planner's reads that run in Business Platform: the owner's own Google page facts, a public Google place and a public video channel.

One signed route carries all three. Business Platform holds the Google connection, the Places key and the video key, so none of them is ever
visible here; this module only asks for a closed source for one relationship and turns the closed answer into what the source adapters read.
A missing connection is a state (`ConnectionAbsent`), never a failure; any other trouble is a plain "could not read" with a closed reason.
Everything Google returns is live only: it is shown with attribution and never kept as content (WC220-R058).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from observation.adapters import ConnectionAbsent
from observation.facts import WORKER_DOWN, SourceDownError
from owner_notifications import BusinessPlatformCallError

OBSERVATION_ROUTE = ("/internal/v1/trial-observation/read", "trialObservationRead", "TRIAL_OBSERVATION_READ")
SCHEMA_VERSION = "1.0"
CONNECTION_ABSENT = "CONNECTION_ABSENT"
STATUS_OK = "OK"
SOURCE_GOOGLE_CONNECTED = "google.connected"
SOURCE_PLACE = "google.place_public"
SOURCE_YOUTUBE = "youtube.public"
MAXIMUM_REVIEWS = 5

# (relationship id, request body) -> the closed answer; raises BusinessPlatformCallError when BP refused or could not be reached.
RouteCall = Callable[[str, dict[str, Any]], Mapping[str, Any]]


def request_key(payload: Mapping[str, Any]) -> str:
    """The same call with the same body names the same key, so a replayed call is one call."""
    return str(
        uuid5(NAMESPACE_URL, "waooaw:trial-call:" + json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str))
    )


class BpObservationRoutes:
    """The three source ports over the one signed route, for the relationship a read is for."""

    def __init__(self, call: RouteCall) -> None:
        self._call = call

    def bound(self, relationship_id: str) -> BoundObservationRoutes:
        return BoundObservationRoutes(self, relationship_id)

    def read(self, relationship_id: str, source: str, target: Mapping[str, Any]) -> dict[str, Any]:
        payload = {"schemaVersion": SCHEMA_VERSION, "relationshipId": relationship_id, "source": source, "target": dict(target)}
        try:
            answer = self._call(relationship_id, payload)
        except BusinessPlatformCallError as error:
            # The route answers as if it did not exist while the Founder switch is off, and a refusal is not a fact either.
            raise SourceDownError(WORKER_DOWN) from error
        status = str(answer.get("status", ""))
        if status == CONNECTION_ABSENT:
            raise ConnectionAbsent
        if status != STATUS_OK:
            raise SourceDownError(WORKER_DOWN)
        facts = answer.get("facts")
        if not isinstance(facts, Mapping):
            raise SourceDownError(WORKER_DOWN)
        result: dict[str, Any] = dict(facts)
        if isinstance(answer.get("reviews"), list):
            result["reviews"] = [str(text) for text in answer["reviews"]][:MAXIMUM_REVIEWS]
        if isinstance(answer.get("notReadable"), list):
            result["notReadable"] = [str(item) for item in answer["notReadable"]][:12]
        return result


class BoundObservationRoutes:
    """GoogleConnectedPort, PlacesRoutePort and YouTubePublicPort for one relationship."""

    def __init__(self, routes: BpObservationRoutes, relationship_id: str) -> None:
        self._routes, self._relationship = routes, relationship_id

    def facts(self, relationship_id: str) -> dict[str, Any]:
        return self._routes.read(self._scoped(relationship_id), SOURCE_GOOGLE_CONNECTED, {})

    def place(self, relationship_id: str, place_id: str, target_class: str) -> dict[str, Any]:
        return self._routes.read(self._scoped(relationship_id), SOURCE_PLACE, {"placeId": place_id, "targetClass": target_class})

    def search(self, relationship_id: str, query: str) -> dict[str, Any]:
        # A place search is not part of the trial's source list: it stays refused until its row, its terms check and its route exist.
        raise SourceDownError(WORKER_DOWN)

    def read(self, channel: str) -> dict[str, Any]:
        return self._routes.read(self._relationship, SOURCE_YOUTUBE, {"channel": channel})

    def _scoped(self, relationship_id: str) -> str:
        if relationship_id != self._relationship:
            raise SourceDownError(WORKER_DOWN)
        return relationship_id
