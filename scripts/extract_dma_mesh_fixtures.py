#!/usr/bin/env python3
"""Extract the DMA mesh replay fixtures from the brainstorm pages into tests/fixtures/dma-mesh/.

Implements: architecture/reference/components/dma-mesh-implementation-start-here.md section 7
Constitutional basis: C-059 (Implementation Traceability), C-071 (Quality Obligation)

The pages hold their scenario data as JavaScript object literals. This module reads exactly that data, writes
one JSON file per scenario, and `--check` fails when a committed file differs from the page it came from.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

PAGES = Path("strategy/dma-brainstorm")
FIXTURES = Path("tests/fixtures/dma-mesh")
LEVEL_PAGES = {
    "mesh-contracts-level-1": 1,
    "mesh-contracts-level-2": 2,
    "mesh-contracts-level-3": 3,
}
# Pure-data constants of each walkthrough page; derived values (state, f, totals) are code, not data.
WALKTHROUGHS = {
    "profiling-walkthrough": ("KEYS", "STEPS", "SUMMARY"),
    "campaign-walkthrough": ("CAP", "P", "LAB", "R", "chk", "G"),
    "content-studio-walkthrough": ("P", "LAB", "S", "GAPS"),
    "google-reputation-walkthrough": ("R", "P", "LAB", "G"),
    "lead-handling-walkthrough": ("FIELDS", "S", "P", "LAB", "G"),
}
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}
_NUMBER = re.compile(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")
_IDENTIFIER = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")


class JsLiteralError(ValueError):
    """The text is not a plain JavaScript data literal."""


class _Parser:
    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0

    def parse(self) -> Any:
        value = self._value()
        self._skip()
        if self.pos != len(self.text):
            raise JsLiteralError(f"unexpected text at {self.pos}: {self.text[self.pos : self.pos + 30]!r}")
        return value

    def _skip(self) -> None:
        while self.pos < len(self.text):
            if self.text[self.pos].isspace():
                self.pos += 1
            elif self.text.startswith("//", self.pos):
                end = self.text.find("\n", self.pos)
                self.pos = len(self.text) if end < 0 else end + 1
            elif self.text.startswith("/*", self.pos):
                end = self.text.find("*/", self.pos)
                if end < 0:
                    raise JsLiteralError("unterminated comment")
                self.pos = end + 2
            else:
                return

    def _value(self) -> Any:
        self._skip()
        if self.pos >= len(self.text):
            raise JsLiteralError("unexpected end of literal")
        char = self.text[self.pos]
        if char == "{":
            return self._object()
        if char == "[":
            return self._array()
        if char in "'\"":
            return self._string()
        number = _NUMBER.match(self.text, self.pos)
        if number:
            self.pos = number.end()
            raw = number.group(0)
            return float(raw) if re.search(r"[.eE]", raw) else int(raw)
        word = _IDENTIFIER.match(self.text, self.pos)
        if word and word.group(0) in ("true", "false", "null"):
            self.pos = word.end()
            return {"true": True, "false": False, "null": None}[word.group(0)]
        raise JsLiteralError(f"unsupported syntax at {self.pos}: {self.text[self.pos : self.pos + 30]!r}")

    def _string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out: list[str] = []
        while self.pos < len(self.text):
            char = self.text[self.pos]
            if char == quote:
                self.pos += 1
                return "".join(out)
            if char == "\\":
                self.pos += 1
                code = self.text[self.pos]
                if code == "u":
                    out.append(chr(int(self.text[self.pos + 1 : self.pos + 5], 16)))
                    self.pos += 5
                    continue
                if code == "x":
                    out.append(chr(int(self.text[self.pos + 1 : self.pos + 3], 16)))
                    self.pos += 3
                    continue
                out.append(_ESCAPES.get(code, code))
                self.pos += 1
                continue
            out.append(char)
            self.pos += 1
        raise JsLiteralError("unterminated string")

    def _key(self) -> str:
        self._skip()
        if self.text[self.pos] in "'\"":
            return self._string()
        word = _IDENTIFIER.match(self.text, self.pos)
        if not word:
            number = _NUMBER.match(self.text, self.pos)
            if not number:
                raise JsLiteralError(f"bad key at {self.pos}")
            self.pos = number.end()
            return number.group(0)
        self.pos = word.end()
        return word.group(0)

    def _object(self) -> dict[str, Any]:
        self.pos += 1
        result: dict[str, Any] = {}
        while True:
            self._skip()
            if self.text[self.pos] == "}":
                self.pos += 1
                return result
            key = self._key()
            self._skip()
            if self.text[self.pos] != ":":
                raise JsLiteralError(f"expected ':' after key {key!r}")
            self.pos += 1
            if key in result:
                raise JsLiteralError(f"duplicate key {key!r}")
            result[key] = self._value()
            self._skip()
            if self.text[self.pos] == ",":
                self.pos += 1
            elif self.text[self.pos] != "}":
                raise JsLiteralError(f"expected ',' or '}}' at {self.pos}")

    def _array(self) -> list[Any]:
        self.pos += 1
        result: list[Any] = []
        while True:
            self._skip()
            if self.text[self.pos] == "]":
                self.pos += 1
                return result
            result.append(self._value())
            self._skip()
            if self.text[self.pos] == ",":
                self.pos += 1
            elif self.text[self.pos] != "]":
                raise JsLiteralError(f"expected ',' or ']' at {self.pos}")


def parse_js_literal(text: str) -> Any:
    """Parse a plain JavaScript data literal; anything that is code is refused."""
    return _Parser(text.strip().rstrip(";")).parse()


def _page_script(root: Path, page: str) -> str:
    html = (root / PAGES / f"{page}.html").read_text(encoding="utf-8")
    match = re.search(r"<script>(.*?)</script\s*>", html, re.DOTALL | re.IGNORECASE)
    if match is None:
        raise JsLiteralError(f"{page} has no inline script")
    return match.group(1)


def _balanced(text: str) -> bool:
    depth, quote, index = 0, None, 0
    while index < len(text):
        char = text[index]
        if quote:
            if char == "\\":
                index += 1
            elif char == quote:
                quote = None
        elif char in "'\"`":
            quote = char
        elif char in "[{(":
            depth += 1
        elif char in "]})":
            depth -= 1
        index += 1
    return depth <= 0


def _constant(script: str, name: str) -> Any:
    lines = script.split("\n")
    for index, line in enumerate(lines):
        if line.startswith(f"const {name}="):
            text = line[len(f"const {name}=") :]
            while not _balanced(text) and index + 1 < len(lines):
                index += 1
                text += "\n" + lines[index]
            return parse_js_literal(text)
    raise JsLiteralError(f"constant {name} not found")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def build_fixture_set(root: Path) -> dict[str, Any]:
    """Return {path relative to FIXTURES: JSON value} for every fixture, read from the pages."""
    fixtures: dict[str, Any] = {}
    for page, level in LEVEL_PAGES.items():
        script = _page_script(root, page)
        scenarios = _constant(script, "S")
        for number, scenario in enumerate(scenarios, 1):
            name = f"scenarios/level-{level}-{number:02d}-{_slug(scenario['n'])}.json"
            fixtures[name] = {"source": f"{PAGES}/{page}.html", "level": level, "number": number, "scenario": scenario}
    for page, names in WALKTHROUGHS.items():
        script = _page_script(root, page)
        fixtures[f"walkthroughs/{page}.json"] = {
            "source": f"{PAGES}/{page}.html",
            "constants": {name: _constant(script, name) for name in names},
        }
    return fixtures


def load_scenario(root: Path, level: int, number: int) -> dict[str, Any]:
    """Read one committed conformance scenario; replay tests use this and never copy scenario text."""
    base = root / FIXTURES / "scenarios"
    matches = sorted(base.glob(f"level-{level}-{number:02d}-*.json"))
    if len(matches) != 1:
        raise FileNotFoundError(f"no single fixture for level {level} scenario {number}")
    return json.loads(matches[0].read_text(encoding="utf-8"))["scenario"]


def load_walkthrough(root: Path, page: str) -> dict[str, Any]:
    """Read the committed data constants of one walkthrough page."""
    return json.loads((root / FIXTURES / "walkthroughs" / f"{page}.json").read_text(encoding="utf-8"))["constants"]


HAND_AUTHORED_PREFIX = "skill-"
# The trial planner replay paths (WC-220) are synthetic and authored by hand: they have no page to come from.
HAND_AUTHORED_DIRECTORY = "trial"


def is_hand_authored(base: Path, path: Path) -> bool:
    return path.name.startswith(HAND_AUTHORED_PREFIX) or path.relative_to(base).parts[0] == HAND_AUTHORED_DIRECTORY


def _render(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


def check(root: Path) -> list[str]:
    expected = build_fixture_set(root)
    problems: list[str] = []
    base = root / FIXTURES
    for name, value in expected.items():
        path = base / name
        if not path.is_file():
            problems.append(f"missing {name}")
        elif json.loads(path.read_text(encoding="utf-8")) != value:
            problems.append(f"differs from its page: {name}")
    # Skill replay fixtures (skill-*.json) are authored by hand beside the page extracts; only the extracts are checked against the pages.
    on_disk = (
        {p.relative_to(base).as_posix() for p in base.rglob("*.json") if not is_hand_authored(base, p)}
        if base.is_dir()
        else set()
    )
    problems.extend(f"not from any page: {name}" for name in sorted(on_disk - set(expected)))
    return problems


def write(root: Path) -> int:
    expected = build_fixture_set(root)
    base = root / FIXTURES
    for stale in base.rglob("*.json") if base.is_dir() else []:
        if not is_hand_authored(base, stale):
            stale.unlink()
    for name, value in expected.items():
        path = base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_render(value), encoding="utf-8")
    return len(expected)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository-root", type=Path, default=Path.cwd())
    parser.add_argument("--write", action="store_true", help="rewrite tests/fixtures/dma-mesh from the pages")
    args = parser.parse_args(argv)
    if args.write:
        print(f"wrote {write(args.repository_root)} fixture files")
        return 0
    problems = check(args.repository_root)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
