"""Supervise the Digital Marketing adapter plain listener and its private mutual-TLS employment listener."""

# Implements: adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md section A.1 and A.8
# Constitutional basis: C-002, C-003, C-005, C-023, C-035, C-059, C-063, C-065

import logging
import os
import signal
import sys
from collections.abc import Mapping
from types import FrameType

from runtime_contract.private_listener import (
    AdapterStartupError,
    private_listener_enabled,
    private_port,
    require_credential_source,
    supervise,
)

logger = logging.getLogger("entrypoint")

PUBLIC_PORT = 8443


def child_commands(environ: Mapping[str, str]) -> list[list[str]]:
    """The plain listener always; the private listener whenever a credential source is configured for it."""
    commands = [
        [
            sys.executable,
            "-m",
            "uvicorn",
            "digital_marketing.service:app",
            "--host",
            "0.0.0.0",  # noqa: S104
            "--port",
            str(PUBLIC_PORT),
            "--no-access-log",
        ]
    ]
    require_credential_source(environ)
    private_port(environ)
    if private_listener_enabled(environ):
        commands.append([sys.executable, "-m", "digital_marketing.private_server"])
    else:
        logger.warning("entrypoint private_listener_disabled reason=no_credential_source_configured")
    return commands


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    requested: list[bool] = []

    def request_termination(_signum: int, _frame: FrameType | None) -> None:
        requested.append(True)

    try:
        commands = child_commands(os.environ)
    except AdapterStartupError as exc:
        logger.error("entrypoint start_refused reason=%s", exc)
        sys.exit(78)
    signal.signal(signal.SIGTERM, request_termination)
    signal.signal(signal.SIGINT, request_termination)
    sys.exit(supervise(commands, terminated=lambda: bool(requested)))


if __name__ == "__main__":
    main()
