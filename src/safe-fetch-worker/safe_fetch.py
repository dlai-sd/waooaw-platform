"""SafeFetcher: fetches a public https address a customer named, and returns facts. Every control of pack C section 7 is enforced here."""

# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §7 (SafeFetcher, GC-R008, GC-R009, GC-R010, GC-R014)
# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §4.1 (application-level address validation is the primary defence)
# Constitutional basis: C-041, C-062, C-063
from __future__ import annotations

import hashlib
import http.client
import ipaddress
import re
import socket
import ssl
import time
import urllib.robotparser
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Protocol
from urllib.parse import urljoin, urlsplit

from hostile_screen import screen_page

MAX_REDIRECTS = 3
MAX_BYTES = 2 * 1024 * 1024
TOTAL_SECONDS = 10.0
RESOLVE_SECONDS = 2.0
MAX_FACTS = 200
HOST_INTERVAL_SECONDS = 1.0
HOST_BUCKET_CAPACITY = 20
HOST_BUCKET_REFILL_PER_MINUTE = 60.0
MAXIMUM_HOSTS_TRACKED = 5000
USER_AGENT = "WAOOAW-SiteAudit/1.0 (+https://waooaw.com/bot; bot@waooaw.com)"
ALLOWED_TYPES = ("text/html", "text/plain", "application/xml", "text/xml")
REFUSALS = frozenset(
    {
        "target_forbidden",
        "too_large",
        "too_slow",
        "bad_type",
        "robots_disallowed",
        "redirect_limit",
        "tls_failed",
        "target_invalid",
        "hostile_page",
        "host_rate_limited",
    }
)
_NUMERIC_HOST = re.compile(r"^(0x[0-9a-f]+|[0-9]+)(\.(0x[0-9a-f]+|[0-9]+))*$", re.IGNORECASE)
_BLOCKED_V4 = [ipaddress.ip_network(net) for net in ("100.64.0.0/10", "192.0.0.0/24", "198.18.0.0/15", "240.0.0.0/4")]


class RefusedError(Exception):
    """A closed reason; never carries the URL, a query string or any content."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        assert reason in REFUSALS
        self.reason = reason


def is_public(address: str) -> bool:
    """False for private, loopback, link-local (including the 169.254.169.254 metadata address), multicast, reserved and IPv4-mapped forms of any of them."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return is_public(str(ip.ipv4_mapped))
        if ip.sixtofour is not None and not is_public(str(ip.sixtofour)):
            return False
        if ip.teredo is not None:
            return False
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or getattr(ip, "is_site_local", False)
    ):
        return False
    return not (isinstance(ip, ipaddress.IPv4Address) and any(ip in net for net in _BLOCKED_V4))


def validate_url(url: str, blocked_hosts: Sequence[str] = ()) -> tuple[str, str]:
    """https only, port 443 only, no user-info, no IP literal in any notation, not one of the platform's own names. Returns (host, path-and-query)."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower().rstrip(".")
    try:
        port = parts.port
    except ValueError as error:
        raise RefusedError("target_invalid") from error
    if parts.scheme != "https" or not host or parts.username is not None or parts.password is not None or port not in (None, 443):
        raise RefusedError("target_forbidden")
    if _NUMERIC_HOST.fullmatch(host) or ":" in host or host.startswith("[") or "." not in host:
        raise RefusedError("target_forbidden")
    if any(host == name or host.endswith("." + name) for name in blocked_hosts):
        raise RefusedError("target_forbidden")
    return host, (parts.path or "/") + (f"?{parts.query}" if parts.query else "")


class Resolver(Protocol):  # pragma: no cover
    def resolve(self, host: str, timeout: float) -> list[str]: ...


@dataclass
class Response:
    status: int
    headers: dict[str, str]
    body: bytes
    peer: str
    truncated: bool = False


class Transport(Protocol):  # pragma: no cover
    def get(self, ip: str, host: str, path: str, headers: dict[str, str], timeout: float, max_bytes: int) -> Response: ...


class SystemResolver:  # pragma: no cover
    """Azure-provided DNS only. One resolution per hop, no cache, a hard timeout."""

    def resolve(self, host: str, timeout: float) -> list[str]:
        previous = socket.getdefaulttimeout()
        socket.setdefaulttimeout(timeout)
        try:
            return sorted({info[4][0] for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)})
        except OSError as error:
            raise RefusedError("target_forbidden") from error
        finally:
            socket.setdefaulttimeout(previous)


class _PinnedConnection(http.client.HTTPSConnection):  # pragma: no cover
    """Connects to the validated address, but checks the certificate against the hostname (so a second DNS answer cannot be used)."""

    def __init__(self, ip: str, host: str, timeout: float) -> None:
        super().__init__(host, 443, timeout=timeout, context=ssl.create_default_context())
        self._ip = ip

    def connect(self) -> None:
        self.sock = self._context.wrap_socket(socket.create_connection((self._ip, 443), self.timeout), server_hostname=self.host)


class PinnedTransport:  # pragma: no cover
    def get(self, ip: str, host: str, path: str, headers: dict[str, str], timeout: float, max_bytes: int) -> Response:
        connection = _PinnedConnection(ip, host, timeout)
        try:
            connection.request(
                "GET", path, headers={**headers, "Host": host, "Connection": "close", "Accept-Encoding": "identity"}
            )
            peer = connection.sock.getpeername()[0] if connection.sock else ""
            response = connection.getresponse()
            body = response.read(max_bytes + 1)
            return Response(
                response.status,
                {key.lower(): value for key, value in response.getheaders()},
                body[:max_bytes],
                peer,
                len(body) > max_bytes,
            )
        except ssl.SSLError as error:
            raise RefusedError("tls_failed") from error
        except (OSError, http.client.HTTPException) as error:
            raise RefusedError("too_slow") from error
        finally:
            connection.close()


@dataclass
class AuditFacts:
    facts: list[dict[str, object]] = field(default_factory=list)
    robots_blocked: bool = False


class _Extractor(HTMLParser):
    """Counts and checks only. Scripts are never executed and no text is kept."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.has_title = False
        self.viewport = False
        self.description = False
        self.images = 0
        self.images_without_alt = 0
        self.links = 0
        self.tel = False
        self.mailto = False
        self.whatsapp = False
        self.h1 = 0
        self.canonical = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: (value or "") for key, value in attrs}
        if tag == "title":
            self.has_title = True
        elif tag == "meta" and values.get("name", "").lower() == "viewport":
            self.viewport = True
        elif tag == "meta" and values.get("name", "").lower() == "description" and values.get("content", "").strip():
            self.description = True
        elif tag == "img":
            self.images += 1
            self.images_without_alt += 0 if values.get("alt", "").strip() else 1
        elif tag == "h1":
            self.h1 += 1
        elif tag == "link" and values.get("rel", "").lower() == "canonical":
            self.canonical = True
        elif tag == "a":
            self.links += 1
            href = values.get("href", "").lower()
            self.tel |= href.startswith("tel:")
            self.mailto |= href.startswith("mailto:")
            self.whatsapp |= _is_whatsapp_link(href)


def _is_whatsapp_link(href: str) -> bool:
    """A WhatsApp contact link is judged by its host, not by a substring that could sit anywhere in the address."""
    host = (urlsplit(href).hostname or "").lower()
    return host in {"wa.me", "api.whatsapp.com", "www.whatsapp.com", "chat.whatsapp.com"}


def facts_from_html(html: str, status: int, elapsed_ms: int, size: int) -> list[dict[str, object]]:
    parser = _Extractor()
    parser.feed(html)
    raw = {
        "http_status": status,
        "response_ms": elapsed_ms,
        "page_bytes": size,
        "has_title": parser.has_title,
        "has_meta_description": parser.description,
        "mobile_viewport": parser.viewport,
        "heading_h1_count": parser.h1,
        "image_count": parser.images,
        "images_without_alt": parser.images_without_alt,
        "link_count": parser.links,
        "has_canonical": parser.canonical,
        "contact_tel_link": parser.tel,
        "contact_mailto_link": parser.mailto,
        "contact_whatsapp_link": parser.whatsapp,
    }
    return [{"key": key, "value": value} for key, value in raw.items()][:MAX_FACTS]


@dataclass
class TextPage:
    text: str = ""
    title: str = ""
    properties: list[str] = field(default_factory=list)
    last_modified: str | None = None


MAX_TEXT_CHARACTERS = 20000
_SKIPPED_TAGS = {"script", "style", "noscript", "template", "svg", "head", "iframe"}


class _TextReader(HTMLParser):
    """Visible text only: scripts, styles and hidden structure are skipped, and a login form marks the page `login`."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.title: list[str] = []
        self.properties: set[str] = set()
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: (value or "").lower() for key, value in attrs}
        if tag == "title":
            self._in_title = True
        if tag in _SKIPPED_TAGS and tag != "head":
            self._skip += 1
        if tag == "input" and values.get("type") == "password":
            self.properties.add("login_required")
        if any(word in values.get("class", "") + values.get("id", "") for word in ("paywall", "subscribe-wall", "metered")):
            self.properties.add("paywalled")

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag in _SKIPPED_TAGS and tag != "head" and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title.append(data)
        elif not self._skip:
            self.parts.append(data)


def page_text(html: str, last_modified: str | None = None) -> TextPage:
    reader = _TextReader()
    reader.feed(html)
    text = re.sub(r"\s+", " ", " ".join(reader.parts)).strip()[:MAX_TEXT_CHARACTERS]
    return TextPage(text, re.sub(r"\s+", " ", " ".join(reader.title)).strip()[:200], sorted(reader.properties), last_modified)


class HostBucket:
    """One token bucket per host for everything that reaches the worker, whichever relationship asked: one noisy agent cannot get the shared
    WAOOAW reader identity blocked by a site. An empty bucket is a plain refusal (`host_rate_limited`) and nothing is fetched."""

    def __init__(
        self,
        capacity: int = HOST_BUCKET_CAPACITY,
        refill_per_minute: float = HOST_BUCKET_REFILL_PER_MINUTE,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._capacity, self._rate, self._clock = max(0, capacity), max(0.0, refill_per_minute) / 60.0, clock
        self._buckets: dict[str, tuple[float, float]] = {}

    def take(self, host: str) -> bool:
        now = self._clock()
        if host not in self._buckets and len(self._buckets) >= MAXIMUM_HOSTS_TRACKED:
            return False
        tokens, stamp = self._buckets.get(host, (float(self._capacity), now))
        tokens = min(float(self._capacity), tokens + max(0.0, now - stamp) * self._rate)
        if tokens < 1.0:
            self._buckets[host] = (tokens, now)
            return False
        self._buckets[host] = (tokens - 1.0, now)
        return True


class SafeFetcher:
    def __init__(
        self,
        resolver: Resolver | None = None,
        transport: Transport | None = None,
        *,
        blocked_hosts: Sequence[str] = (),
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        max_bytes: int = MAX_BYTES,
        hostile_screen: bool = False,
        host_interval: float = HOST_INTERVAL_SECONDS,
        bucket: HostBucket | None = None,
    ) -> None:
        self._resolver = resolver or SystemResolver()
        self._hostile_screen = hostile_screen
        self._host_interval = max(0.0, host_interval)
        self._bucket = bucket if bucket is not None else HostBucket(clock=clock)
        self._transport = transport or PinnedTransport()
        self._blocked = tuple(name.lower() for name in blocked_hosts)
        self._clock = clock
        self._sleep = sleep
        self._max_bytes = max_bytes
        self._last_by_host: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}

    def _pace(self, host: str) -> None:
        """At most one request per host per interval (one second unless configured)."""
        last = self._last_by_host.get(host)
        if last is not None and self._clock() - last < self._host_interval:
            self._sleep(self._host_interval - (self._clock() - last))
        self._last_by_host[host] = self._clock()

    def _hop(self, url: str, deadline: float) -> Response:
        host, path = validate_url(url, self._blocked)
        remaining = deadline - self._clock()
        if remaining <= 0:
            raise RefusedError("too_slow")
        # One resolution per hop, every answer must be public, and the connection goes to a validated address (no rebinding).
        addresses = self._resolver.resolve(host, min(RESOLVE_SECONDS, remaining))
        if not addresses or not all(is_public(address) for address in addresses):
            raise RefusedError("target_forbidden")
        if self._clock() >= deadline:
            raise RefusedError("too_slow")
        if not self._allowed_by_robots(host, path, addresses[0], deadline):
            raise RefusedError("robots_disallowed")
        if not self._bucket.take(host):
            raise RefusedError("host_rate_limited")
        self._pace(host)
        response = self._transport.get(
            addresses[0],
            host,
            path,
            {"User-Agent": USER_AGENT, "Accept": ", ".join(ALLOWED_TYPES)},
            max(0.1, deadline - self._clock()),
            self._max_bytes,
        )
        if not is_public(response.peer):
            raise RefusedError("target_forbidden")
        if self._clock() > deadline:
            raise RefusedError("too_slow")
        if response.truncated:
            raise RefusedError("too_large")
        return response

    def _allowed_by_robots(self, host: str, path: str, ip: str, deadline: float) -> bool:
        parser = self._robots.get(host)
        if parser is None:
            parser = urllib.robotparser.RobotFileParser()
            try:
                self._pace(host)
                response = self._transport.get(
                    ip, host, "/robots.txt", {"User-Agent": USER_AGENT}, max(0.1, deadline - self._clock()), 512 * 1024
                )
                if not is_public(response.peer):
                    raise RefusedError("target_forbidden")
                if response.status in (401, 403):
                    parser.disallow_all = True
                elif response.status == 200:
                    parser.parse(response.body.decode("utf-8", "replace").splitlines())
                else:
                    parser.allow_all = True
            except RefusedError as refusal:
                if refusal.reason == "target_forbidden":
                    raise
                # A robots.txt that cannot be read is treated as absent, as the standard says.
                parser.allow_all = True
            self._robots[host] = parser
        return parser.can_fetch(USER_AGENT, path)

    def _page(self, url: str, *, screen: bool) -> tuple[str, int, int, int, dict[str, str]]:
        """The text of one public page after every control (address validation, robots, size, type, redirects re-validated). With `screen` the hostile-page
        screen is applied whatever the deployment flag says, because the text is about to be read by a model."""
        deadline = self._clock() + TOTAL_SECONDS
        started = self._clock()
        current = url
        for hop in range(MAX_REDIRECTS + 1):
            response = self._hop(current, deadline)
            if response.status in (301, 302, 303, 307, 308):
                location = response.headers.get("location")
                if not location or hop == MAX_REDIRECTS:
                    raise RefusedError("redirect_limit")
                # Each redirect target is re-validated from the start, including a relative one.
                current = urljoin(current, location)
                continue
            kind = response.headers.get("content-type", "").split(";")[0].strip().lower()
            if kind not in ALLOWED_TYPES:
                raise RefusedError("bad_type")
            elapsed = int((self._clock() - started) * 1000)
            text = response.body.decode("utf-8", "replace") if kind in ("text/html", "text/plain") else ""
            # R019: a page written to steer an assistant is refused whole, so no fact of it reaches the platform.
            if (self._hostile_screen or screen) and text and screen_page(text):
                raise RefusedError("hostile_page")
            return text, response.status, elapsed, len(response.body), dict(response.headers)
        raise RefusedError("redirect_limit")

    def audit(self, url: str) -> AuditFacts:
        text, status, elapsed, size, _headers = self._page(url, screen=False)
        return AuditFacts(facts_from_html(text, status, elapsed, size))

    def read_text(self, url: str) -> TextPage:
        """The visible text of a public page, bounded, for reading and quoting. The page is never executed and nothing is kept by the worker."""
        text, _status, _elapsed, _size, headers = self._page(url, screen=True)
        return page_text(text, headers.get("last-modified"))


def url_digest(url: str) -> str:
    return "sha256:" + hashlib.sha256(url.encode("utf-8")).hexdigest()
