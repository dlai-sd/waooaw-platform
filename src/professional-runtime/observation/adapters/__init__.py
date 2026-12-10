"""Source adapters: one per source, each a read through a port and a list of tagged facts. None holds a credential."""

# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §4, §6 and §8 (SourceAdapter, GC-R004, GC-R011, GC-R015, GC-R016)
# Constitutional basis: C-041, C-062, C-063
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

from observation.facts import AdapterResult, Fact, ObservationRequest, SourceDownError, normalise
from observation.registry import PLACE_SEARCH_LABEL, GOOGLE_DERIVED

INSTAGRAM_SCOPE = "instagram_basic"
MAX_POSTING_DATES = 50


class SourceAdapter(Protocol):  # pragma: no cover
    def read(self, request: ObservationRequest) -> AdapterResult: ...


class YouTubePublicPort(Protocol):  # pragma: no cover
    """Business Platform's existing YouTubePublicReadService, reached over a signed internal route. Public counts only."""

    def read(self, channel: str) -> dict[str, Any]: ...


class ConnectedMediaPort(Protocol):  # pragma: no cover
    """Business Platform's connected Instagram media read (InstagramAdapter.ReadLatestAsync) for the owner's own connection only."""

    def read(self, relationship_id: str, window_days: int | None) -> dict[str, Any]: ...


class PlacesRoutePort(Protocol):  # pragma: no cover
    """The Places call runs in Business Platform (ADR-063); the key is a registry row there and never visible here."""

    def place(self, relationship_id: str, place_id: str, target_class: str) -> dict[str, Any]: ...

    def search(self, relationship_id: str, query: str) -> dict[str, Any]: ...


class FetchWorkerPort(Protocol):  # pragma: no cover
    """The safe-fetch worker behind its private endpoint. It returns facts only, never a page body."""

    def audit(self, url: str) -> dict[str, Any]: ...


class YouTubePublicAdapter:
    def __init__(self, port: YouTubePublicPort) -> None:
        self._port = port

    def read(self, request: ObservationRequest) -> AdapterResult:
        channel = str(request.target.get("channel", ""))
        data = self._port.read(channel)
        evidence = f"youtube:{channel}"
        facts = [
            Fact(key, data[key], f"{evidence}#{key}") for key in ("subscriber_count", "video_count", "view_count") if key in data
        ]
        return AdapterResult(
            "ok" if facts else "partial", facts, [] if facts else ["No public counts were returned for this channel"]
        )


class InstagramConnectedMediaAdapter:
    """Reads only the owner's own connected account. Without a connection the rhythm is "not observed", never guessed."""

    def __init__(self, port: ConnectedMediaPort, clock: Any = None) -> None:
        self._port = port
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def read(self, request: ObservationRequest) -> AdapterResult:
        data = self._port.read(request.relationship_id, request.window_days)
        if not data.get("connected"):
            return AdapterResult("needs_connection", [], ["Instagram is not connected; the posting rhythm is not observed"], 0)
        if INSTAGRAM_SCOPE not in data.get("scopes", []):
            return AdapterResult(
                "scope_missing", [], ["The connection does not carry instagram_basic; the scope step comes first"], 0
            )
        days = request.window_days or 90
        since = self._clock() - timedelta(days=days)
        stamps = sorted(
            {
                datetime.fromisoformat(str(item["timestamp"]).replace("Z", "+00:00")).astimezone(timezone.utc)
                for item in data.get("media", [])
                if "timestamp" in item
            }
        )
        recent = [stamp for stamp in stamps if stamp >= since]
        facts = [
            Fact("posts_in_window", len(recent), "instagram:connected#posts_in_window"),
            Fact("window_days", days, "instagram:connected#window"),
        ]
        if stamps:
            facts.append(Fact("last_post_at", stamps[-1].date().isoformat(), "instagram:connected#last_post_at"))
        facts.extend(
            Fact(f"post_date_{index + 1}", stamp.date().isoformat(), "instagram:connected#post_dates")
            for index, stamp in enumerate(recent[-MAX_POSTING_DATES:])
        )
        return AdapterResult("ok", facts, [])


class PlacesAdapter:
    def __init__(self, port: PlacesRoutePort) -> None:
        self._port = port

    def read(self, request: ObservationRequest) -> AdapterResult:
        if request.source == "google.place_search":
            return self._search(request)
        place_id = str(request.target.get("placeId", ""))
        data = self._port.place(request.relationship_id, place_id, request.target_class or "")
        evidence = f"places:{place_id}"
        facts = [
            Fact(key, data[key], f"{evidence}#{key}", tags=(GOOGLE_DERIVED,))
            for key in ("rating", "review_count", "hours_present", "service_area_present")
            if key in data
        ]
        facts.extend(
            Fact(f"review_{index + 1}", str(text)[:200], f"{evidence}#review_{index + 1}", tags=(GOOGLE_DERIVED,), quoted=True)
            for index, text in enumerate(data.get("reviews", [])[:5])
        )
        limitations = ["Reviews beyond the latest five are not returned"] if data.get("reviews") else []
        return AdapterResult("ok" if facts else "partial", facts, limitations)

    def _search(self, request: ObservationRequest) -> AdapterResult:
        data = self._port.search(request.relationship_id, str(request.target.get("query", "")))
        facts = [
            Fact(
                f"search_rank_{index + 1}",
                str(name)[:200],
                f"places:search#{index + 1}",
                tags=(GOOGLE_DERIVED,),
                label=PLACE_SEARCH_LABEL,
                quoted=True,
            )
            for index, name in enumerate(data.get("results", []))
        ]
        return AdapterResult("ok" if facts else "partial", facts, [PLACE_SEARCH_LABEL])


class SiteAuditAdapter:
    """Facts only: speed, pages, mobile, contact path. The worker never returns page text and nothing here keeps it."""

    def __init__(self, port: FetchWorkerPort) -> None:
        self._port = port

    def read(self, request: ObservationRequest) -> AdapterResult:
        url = str(request.target.get("url", ""))
        data = self._port.audit(url)
        raw = data.get("facts", [])
        limitations: list[str] = []
        facts = [
            Fact(
                str(item.get("key", "")), item.get("value"), f"site:{url}#{item.get('key', '')}", quoted=bool(item.get("quoted"))
            )
            for item in raw
            if isinstance(item, dict)
        ]
        facts = normalise(facts, limitations)
        if data.get("robots_blocked"):
            return AdapterResult("partial", facts, [*limitations, "The site's robots rules did not allow every page"])
        return AdapterResult("ok" if facts else "partial", facts, limitations)


def guard(adapter: SourceAdapter, request: ObservationRequest) -> AdapterResult:
    """A down source returns what was read plus a limitation and never an invented fact."""
    try:
        return adapter.read(request)
    except SourceDownError as down:
        return AdapterResult("source_unavailable", [], [f"The source could not be read ({down.reason})"], 0)
    except (OSError, TimeoutError, KeyError, ValueError):
        return AdapterResult("source_unavailable", [], ["The source could not be read"], 0)
