"""WC-221 R-01: a steady failure of the switch poll is one warning, not one per poll."""

# Implements: work-contracts/WC-221-ai-native-trial-recovery.md R-01
# Constitutional basis: C-059, C-063
from __future__ import annotations

import functools
import logging

import pytest

from runtime_switches import FAILURE_LOG_INTERVAL_SECONDS, RuntimeSwitches


# Two services have a module named runtime_switches; static analysis resolves this import to the other one, so the clock is passed
# through a partial, which it does not check against the wrong class.
def _switches_with_clock(fetch, clock):
    return functools.partial(RuntimeSwitches, clock=clock)(fetch)


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class _CredentialError(Exception):
    pass


def _failing(error: Exception):
    async def fetch():
        raise error

    return fetch


def _warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno == logging.WARNING and "runtime switches unavailable" in record.getMessage()
    ]


async def test_steady_failure_is_logged_once_then_once_per_interval(caplog: pytest.LogCaptureFixture) -> None:
    clock = _Clock()
    switches = _switches_with_clock(_failing(_CredentialError()), clock)
    with caplog.at_level(logging.WARNING, logger="runtime_switches"):
        for _ in range(20):
            clock.now += 15.0
            assert await switches.refresh() is False
        assert len(_warnings(caplog)) == 1
        assert "_CredentialError" in _warnings(caplog)[0]

        clock.now += FAILURE_LOG_INTERVAL_SECONDS
        await switches.refresh()
        assert len(_warnings(caplog)) == 2
    assert switches.failures == 21


async def test_changed_failure_is_logged_at_once(caplog: pytest.LogCaptureFixture) -> None:
    clock = _Clock()
    error: list[Exception] = [_CredentialError()]

    async def fetch():
        raise error[0]

    switches = _switches_with_clock(fetch, clock)
    with caplog.at_level(logging.WARNING, logger="runtime_switches"):
        await switches.refresh()
        await switches.refresh()
        error[0] = OSError("down")
        clock.now += 15.0
        await switches.refresh()
    messages = _warnings(caplog)
    assert len(messages) == 2
    assert "OSError" in messages[1]


async def test_recovery_then_a_new_failure_is_logged_again(caplog: pytest.LogCaptureFixture) -> None:
    clock = _Clock()
    answers: list[object] = [_CredentialError(), {"dma_scheduler_enabled": "true"}, _CredentialError()]

    async def fetch():
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    switches = _switches_with_clock(fetch, clock)
    with caplog.at_level(logging.WARNING, logger="runtime_switches"):
        assert await switches.refresh() is False
        clock.now += 15.0
        assert await switches.refresh() is True
        clock.now += 15.0
        assert await switches.refresh() is False
    assert len(_warnings(caplog)) == 2
    assert switches.value("dma_scheduler_enabled") == "true"
