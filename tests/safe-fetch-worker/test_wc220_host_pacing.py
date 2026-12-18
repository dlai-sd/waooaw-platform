# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 (WC220-R067)
# constitutional_basis: C-041, C-062, C-063
"""The fetch worker's polite pacing: a configurable minimum delay per host and one token bucket per host for everything that reaches the worker, so one
noisy agent cannot get the shared WAOOAW reader identity blocked. An empty bucket is a plain refusal and nothing is fetched."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "safe-fetch-worker"))

from safe_fetch import HOST_BUCKET_CAPACITY, REFUSALS, HostBucket, RefusedError, Response, SafeFetcher  # noqa: E402

PAGE = "<html><head><title>Home</title></head><body><h1>Home</h1></body></html>"


class Clock:
    def __init__(self) -> None:
        self.now, self.slept = 0.0, []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


class Resolver:
    def resolve(self, host: str, timeout: float) -> list[str]:
        return ["93.184.216.34"]


class Transport:
    def __init__(self) -> None:
        self.paths: list[str] = []

    def get(self, ip, host, path, headers, timeout, max_bytes):
        self.paths.append(f"{host}{path}")
        if path == "/robots.txt":
            return Response(404, {}, b"", ip)
        return Response(200, {"content-type": "text/html"}, PAGE.encode(), ip)


def test_the_bucket_is_per_host_refills_with_time_and_is_never_unbounded() -> None:
    clock = Clock()
    bucket = HostBucket(capacity=2, refill_per_minute=60.0, clock=clock)
    assert [bucket.take("a.example") for _ in range(3)] == [True, True, False]
    assert bucket.take("b.example") is True
    clock.now += 1.0
    assert bucket.take("a.example") is True and bucket.take("a.example") is False
    clock.now += 600.0
    assert [bucket.take("a.example") for _ in range(3)] == [True, True, False]


def test_a_zero_capacity_bucket_refuses_every_read() -> None:
    assert HostBucket(capacity=0, refill_per_minute=60.0, clock=Clock()).take("a.example") is False


def test_every_relationship_shares_the_fetchers_bucket_and_an_empty_bucket_fetches_nothing() -> None:
    clock, transport = Clock(), Transport()
    fetcher = SafeFetcher(Resolver(), transport, clock=clock, sleep=clock.sleep, host_interval=0.0, bucket=HostBucket(2, 0.0, clock))
    fetcher.audit("https://shared.example/")
    fetcher.audit("https://shared.example/about")
    pages = [path for path in transport.paths if path != "shared.example/robots.txt"]
    with pytest.raises(RefusedError) as refused:
        fetcher.audit("https://shared.example/contact")
    assert refused.value.reason == "host_rate_limited" and "host_rate_limited" in REFUSALS
    assert [path for path in transport.paths if path != "shared.example/robots.txt"] == pages
    fetcher.audit("https://other.example/")


def test_the_minimum_delay_between_reads_of_one_host_is_configurable() -> None:
    clock = Clock()
    fetcher = SafeFetcher(Resolver(), Transport(), clock=clock, sleep=clock.sleep, host_interval=2.5, bucket=HostBucket(50, 60.0, clock))
    fetcher.audit("https://slow.example/")
    clock.slept.clear()
    fetcher.audit("https://slow.example/next")
    assert clock.slept and abs(clock.slept[0] - 2.5) < 1e-6


def test_the_default_bucket_leaves_room_for_an_ordinary_audit() -> None:
    clock = Clock()
    fetcher = SafeFetcher(Resolver(), Transport(), clock=clock, sleep=clock.sleep)
    for index in range(HOST_BUCKET_CAPACITY):
        fetcher.audit(f"https://ordinary.example/{index}")
