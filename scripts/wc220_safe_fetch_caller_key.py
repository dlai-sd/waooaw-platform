#!/usr/bin/env python3
"""Create the DMA safe-fetch caller key pair once, keep the private half in the Key Vault and publish only the public half (WC220-R067).

Implements: work-contracts/WC-220 amendment A4, requirement R067 (the Demo page-reading worker). Constitutional basis: C-059, C-063.

Where it runs: only on the private deployment runner, which reaches the private Key Vault through its own private endpoint (ADR-047), after the
deployment workflow has logged in as the environment deployment identity (Key Vault Secrets Officer). It needs only `az` and `openssl`, both in the
runner image. It never runs in Terraform, which holds no key value, and no key file is ever committed.

What it does, idempotently:
  * secret `safe-fetch-caller-private-key` absent: make an Ed25519 pair with openssl, write the private PEM to that secret (through a 0600 file in a
    private temporary directory removed afterwards, never on a command line), read it back and check it derives the same public key;
  * secret present: change nothing and derive the public key from it (so the Founder can always get the public half again). A present secret that is
    not an Ed25519 private key is an error: the script never overwrites it.

What it prints: one status line and the SHA-256 of the public key, and it writes the public key PEM to --public-key-file (and a short note to
--summary-file). No private material is ever printed, logged or written outside the vault; Azure CLI output that could hold a value is discarded.

What the Founder does with the public key: it is public configuration, not a secret. Put it in infrastructure/platform-settings/demo.json as
safe_fetch_worker.caller_public_key_pem (the PEM with its newlines as \\n), together with safe_fetch_worker.private_key_in_vault = true (there is no
image setting: the worker runs from the Digital Marketing adapter's release image), then set safe_fetch_worker.enabled = true and
dma_fetch_worker_enabled = true in the same pull request. The
Professional Runtime reads the private half from the vault as SAFE_FETCH_CALLER_PRIVATE_KEY_PEM; the worker reads the public half as
SAFE_FETCH_CALLER_PUBLIC_KEY_PEM. To rotate, the Founder deletes the secret in the vault and runs this again, then replaces the public key.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

from cli_errors import fail_cli

SECRET_NAME = "safe-fetch-caller-private-key"  # noqa: S105 name of the vault secret, not a credential
VAULT_NAME = re.compile(r"[a-z0-9][a-z0-9-]{1,22}[a-z0-9]")
SECRET_NAME_PATTERN = re.compile(r"[A-Za-z0-9-]{1,127}")
# The DER of an Ed25519 public key is a fixed 12-byte header and 32 key bytes, so its base64 always starts and ends this way.
ED25519_PUBLIC_KEY = re.compile(r"-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEA[A-Za-z0-9+/]{43}=\n-----END PUBLIC KEY-----\n")

Run = Callable[[list[str], bytes | None], "subprocess.CompletedProcess[bytes]"]


def run_command(command: list[str], stdin: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(command, input=stdin, capture_output=True, check=False)  # noqa: S603 fixed argument lists, no shell


def failure(action: str, result: subprocess.CompletedProcess[bytes]) -> RuntimeError:
    # Only the tool's own error text, which never carries a key; the first line keeps the log short.
    lines = result.stderr.decode("utf-8", "replace").strip().splitlines()
    return RuntimeError(f"{action} failed: {lines[0][:300] if lines else 'no error text'}")


def public_key_from(private_pem: bytes, run: Run) -> str | None:
    result = run(["openssl", "pkey", "-pubout"], private_pem)
    public = result.stdout.decode("ascii", "replace")
    return public if result.returncode == 0 and ED25519_PUBLIC_KEY.fullmatch(public) else None


def read_secret(run: Run, vault: str, name: str) -> bytes | None:
    command = ["az", "keyvault", "secret", "show", "--vault-name", vault, "--name", name, "--query", "value", "--output", "json"]
    result = run(command, None)
    if result.returncode != 0:
        if b"SecretNotFound" in result.stderr:
            return None
        raise failure("reading the caller key secret", result)
    value = json.loads(result.stdout)
    if not isinstance(value, str) or not value:
        raise RuntimeError("the caller key secret exists but is empty")
    return value.encode("ascii")


def write_secret(run: Run, vault: str, name: str, private_pem: bytes) -> None:
    with tempfile.TemporaryDirectory(prefix="safe-fetch-key-") as directory:
        path = Path(directory) / "caller-private-key.pem"
        path.touch(mode=0o600)
        path.write_bytes(private_pem)
        command = ["az", "keyvault", "secret", "set", "--vault-name", vault, "--name", name, "--file", str(path)]
        command += ["--encoding", "ascii", "--content-type", "application/x-pem-file"]
        command += ["--tags", "purpose=safe-fetch-caller-private-key", "work-contract=WC-220", "--output", "none"]
        result = run(command, None)
    if result.returncode != 0:
        raise failure("writing the caller key secret", result)


def ensure_caller_key(run: Run, vault: str, name: str = SECRET_NAME) -> tuple[str, str]:
    """Return (status, public key PEM): created when this call made the pair, present when the secret already held one."""
    existing = read_secret(run, vault, name)
    if existing is not None:
        public = public_key_from(existing, run)
        if public is None:
            raise RuntimeError("the caller key secret exists but is not an Ed25519 private key; it is left untouched")
        return "present", public
    generated = run(["openssl", "genpkey", "-algorithm", "ed25519"], None)
    if generated.returncode != 0:
        raise failure("generating the Ed25519 key", generated)
    public = public_key_from(generated.stdout, run)
    if public is None:
        raise RuntimeError("the generated key is not an Ed25519 key")
    write_secret(run, vault, name, generated.stdout)
    stored = read_secret(run, vault, name)
    if stored is None or public_key_from(stored, run) != public:
        raise RuntimeError("the stored caller key does not read back as the key that was written")
    return "created", public


def main(argv: list[str] | None = None, run: Run = run_command) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--vault-name", required=True)
    parser.add_argument("--secret-name", default=SECRET_NAME)
    parser.add_argument("--public-key-file", required=True, type=Path)
    parser.add_argument("--summary-file", type=Path)
    arguments = parser.parse_args(argv)
    if VAULT_NAME.fullmatch(arguments.vault_name) is None or SECRET_NAME_PATTERN.fullmatch(arguments.secret_name) is None:
        fail_cli(parser, "the vault name or the secret name is malformed")
    try:
        status, public = ensure_caller_key(run, arguments.vault_name, arguments.secret_name)
    except (RuntimeError, ValueError, OSError) as error:
        fail_cli(parser, str(error), cause=error)
    fingerprint = hashlib.sha256(public.encode("ascii")).hexdigest()
    arguments.public_key_file.write_text(public, encoding="ascii")
    if arguments.summary_file is not None:
        with arguments.summary_file.open("a", encoding="utf-8") as summary:
            summary.write(
                f"## Safe-fetch caller public key ({status})\n\n"
                "Public configuration, not a secret. Put it in `infrastructure/platform-settings/demo.json` as "
                "`safe_fetch_worker.caller_public_key_pem`; the private half stays in the Key Vault.\n\n"
                f"```\n{public}```\n\nSHA-256 of the PEM: `{fingerprint}`\n"
            )
    print(f"safe_fetch_caller_key status={status} public_key_sha256={fingerprint}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
