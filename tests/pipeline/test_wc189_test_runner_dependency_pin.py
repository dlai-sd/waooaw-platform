"""WC-189: the test runner must not resolve a sentry-sdk that deepeval cannot import with."""

from pathlib import Path

REQUIREMENTS = Path(__file__).resolve().parents[2] / "requirements-test.txt"


def _requirement_lines() -> list[str]:
    return [
        line.split("#", 1)[0].strip().lower()
        for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines()
    ]


def test_sentry_sdk_stays_below_three_while_deepeval_is_installed() -> None:
    lines = _requirement_lines()

    assert any(line.startswith("deepeval") for line in lines)
    assert "sentry-sdk<3" in lines
