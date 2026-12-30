#!/usr/bin/env python3
# Implements: work-contracts/WC-233-cicd-optimization-and-engineering-productivity.md S05 (WC233-R005, R017, R018)
# Constitutional basis: C-059 (Implementation Traceability), C-080 (Docker Test Isolation)
"""Content fingerprint of one release image: everything a Docker build of that member can read.

The fingerprint covers the Dockerfile text (base image digests, build argument defaults, commands), ``.dockerignore``, and
the committed blob of every file the Dockerfile ``COPY``/``ADD`` instructions read from the build context. Source that the
Dockerfile never reads cannot change the image, so it cannot change the fingerprint; a source the Dockerfile reads always
does. Anything that cannot be resolved to committed files broadens (an ``ADD`` of a URL, a variable path, a missing
source), and the fingerprint then is ``None``: the caller must rebuild. Commit identity is deliberately not an input.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

SCHEMA = "waooaw.image-fingerprint/v1"
CATALOG = "validation/engineering-validation.yaml"


class UnresolvableError(ValueError):
    """An input the fingerprint cannot bind to committed files; the member must be rebuilt."""


def _git(root: Path, *arguments: str) -> str:
    executable = shutil.which("git")
    if executable is None:
        raise UnresolvableError("git executable is required")
    completed = subprocess.run(  # noqa: S603
        [executable, "-C", str(root), *arguments], check=False, capture_output=True, text=True
    )
    if completed.returncode != 0:
        raise UnresolvableError(f"git {' '.join(arguments[:2])} failed: {completed.stderr.strip()}")
    return completed.stdout


def tree_entries(root: Path, revision: str) -> dict[str, tuple[str, str]]:
    """Every committed file at the revision: path to (mode, blob id)."""
    entries: dict[str, tuple[str, str]] = {}
    for line in _git(root, "ls-tree", "-r", "-z", revision).split("\0"):
        if not line:
            continue
        meta, path = line.split("\t", 1)
        mode, kind, blob = meta.split()
        if kind in {"blob", "commit"}:
            entries[path] = (mode, blob)
    return entries


def _logical_lines(text: str) -> list[str]:
    lines: list[str] = []
    current = ""
    for raw in text.splitlines():
        stripped = raw.strip()
        if not current and (not stripped or stripped.startswith("#")):
            continue
        if stripped.endswith("\\"):
            current += stripped[:-1] + " "
            continue
        lines.append((current + stripped).strip())
        current = ""
    if current:
        lines.append(current.strip())
    return lines


def copy_sources(dockerfile_text: str) -> list[str]:
    """Context-relative sources of every COPY/ADD that reads the build context (``--from`` stages are not context)."""
    sources: list[str] = []
    for line in _logical_lines(dockerfile_text):
        keyword, _, rest = line.partition(" ")
        if keyword.upper() not in {"COPY", "ADD"}:
            continue
        if "<<" in rest:
            raise UnresolvableError("heredoc COPY is not fingerprinted")
        words = shlex.split(rest)
        flags = [word for word in words if word.startswith("--")]
        if any(flag.startswith("--from") for flag in flags):
            continue
        paths = [word for word in words if not word.startswith("--")]
        if len(paths) < 2:
            raise UnresolvableError(f"unparseable instruction: {line}")
        for source in paths[:-1]:
            if "$" in source or re.match(r"^[a-z]+://", source):
                raise UnresolvableError(f"source is not a committed path: {source}")
            sources.append(source)
    return sources


def _glob_regex(pattern: str) -> re.Pattern[str]:
    """Docker/Go ``filepath.Match`` semantics: ``*`` and ``?`` never cross a path separator."""
    out = ""
    for char in pattern:
        out += "[^/]*" if char == "*" else "[^/]" if char == "?" else re.escape(char)
    return re.compile(f"^{out}(/.*)?$")


def resolve_sources(sources: list[str], context: str, entries: dict[str, tuple[str, str]]) -> dict[str, tuple[str, str]]:
    prefix = "" if context in {"", "."} else context.rstrip("/") + "/"
    selected: dict[str, tuple[str, str]] = {}
    for source in sources:
        normalised = source.removeprefix("./")
        if normalised in {"", "."}:
            matched = {path: value for path, value in entries.items() if path.startswith(prefix)}
        else:
            expression = _glob_regex(prefix + normalised.rstrip("/"))
            matched = {path: value for path, value in entries.items() if expression.match(path)}
        if not matched:
            raise UnresolvableError(f"no committed file matches COPY source: {source}")
        selected.update(matched)
    return selected


def fingerprint(root: Path, revision: str, *, dockerfile: str, context: str) -> str:
    """The fingerprint of one member at a revision. Raises ``UnresolvableError`` when it cannot be bound."""
    entries = tree_entries(root, revision)
    if dockerfile not in entries:
        raise UnresolvableError(f"Dockerfile is not committed: {dockerfile}")
    dockerfile_text = _git(root, "show", f"{revision}:{dockerfile}")
    ignore = entries.get(".dockerignore")
    selected = resolve_sources(copy_sources(dockerfile_text), context, entries)
    payload = {
        "schema": SCHEMA,
        "context": context,
        "dockerfile": {"path": dockerfile, "sha256": hashlib.sha256(dockerfile_text.encode("utf-8")).hexdigest()},
        "dockerignore": ignore[1] if ignore else None,
        "inputs": {path: list(value) for path, value in sorted(selected.items())},
    }
    return "sha256:" + hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def members(root: Path) -> dict[str, dict[str, str]]:
    catalog = yaml.safe_load((root / CATALOG).read_text(encoding="utf-8"))
    return {
        name: {"dockerfile": component["service_dockerfile"], "context": component["service_context"]}
        for name, component in catalog["components"].items()
        if "service_dockerfile" in component
    }


def fingerprints(root: Path, revision: str) -> dict[str, str | None]:
    """Fingerprint of every release member; ``None`` means unresolvable, which forces a rebuild."""
    result: dict[str, str | None] = {}
    for name, definition in sorted(members(root).items()):
        try:
            result[name] = fingerprint(root, revision, dockerfile=definition["dockerfile"], context=definition["context"])
        except UnresolvableError:
            result[name] = None
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--revision", default="HEAD")
    arguments = parser.parse_args()
    document = {"schema": SCHEMA, "fingerprints": fingerprints(arguments.root, arguments.revision)}
    json.dump(document, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
