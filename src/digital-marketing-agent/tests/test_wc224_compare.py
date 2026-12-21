"""WC-224 Milestone A: the comparison contract. The Founder-approved normalisation and nothing else."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §7 (comparison contract)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R006
# Constitutional basis: C-049, C-059

from __future__ import annotations

import ast
import unicodedata
from pathlib import Path

import pytest

from digital_marketing.outcome_proof import normalise, texts_equal
from digital_marketing.outcome_proof.compare import UNICODE_WHITE_SPACE

PACKAGE = Path(__file__).resolve().parents[1] / "digital_marketing" / "outcome_proof"
TEXT = "Rupali Bridal Studio, 12 Lake Road, Pune."

# The Unicode White_Space property, written out independently of the implementation.
WHITE_SPACE = [
    "\u0009", "\u000a", "\u000b", "\u000c", "\u000d", "\u0020", "\u0085", "\u00a0", "\u1680",
    "\u2000", "\u2001", "\u2002", "\u2003", "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009", "\u200a",
    "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]  # fmt: skip


def test_nfc_is_applied() -> None:
    decomposed = "Cafe\u0301 Rupali"
    composed = "Caf\u00e9 Rupali"
    assert decomposed != composed and texts_equal(decomposed, composed)
    assert normalise(decomposed) == unicodedata.normalize("NFC", decomposed)


@pytest.mark.parametrize("ending", ["\r\n", "\r", "\n"])
def test_line_endings_are_converted_to_lf(ending: str) -> None:
    assert normalise(f"First{ending}Second") == "First\nSecond"
    assert texts_equal(f"First{ending}Second", "First\nSecond")


@pytest.mark.parametrize("space", WHITE_SPACE)
def test_leading_and_trailing_unicode_white_space_is_removed(space: str) -> None:
    assert normalise(f"{space}{TEXT}{space}") == TEXT
    assert normalise(f"{space}{space}{TEXT}{space}") == TEXT


def test_the_white_space_set_is_exactly_the_unicode_property() -> None:
    assert UNICODE_WHITE_SPACE == frozenset("".join(WHITE_SPACE))


@pytest.mark.parametrize("char", ["\u001c", "\u001d", "\u001e", "\u001f", "\u200b", "\ufeff", "\u2060", "\u180e"])
def test_characters_that_are_not_white_space_are_not_stripped(char: str) -> None:
    # Python's str.isspace treats U+001C to U+001F as space; the Unicode White_Space property does not.
    assert normalise(f"{char}{TEXT}{char}") == f"{char}{TEXT}{char}"
    assert not texts_equal(f"{char}{TEXT}", TEXT)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        (TEXT, TEXT.upper()),
        (TEXT, TEXT.lower()),
        (TEXT, TEXT.replace(", ", ",  ")),
        (TEXT, TEXT.replace(", ", ",\n")),
        (TEXT, TEXT.replace(".", "!")),
        (TEXT, TEXT.replace("Pune", "Pume")),
        (TEXT, TEXT[:-1]),
        ("\ufb01nd us", "find us"),
        ("Ｒupali", "Rupali"),
        ("a\u00a0b", "a b"),
        ("a\tb", "a b"),
    ],
)
def test_nothing_beyond_the_listed_normalisation_is_applied(left: str, right: str) -> None:
    assert not texts_equal(left, right)


def test_internal_whitespace_and_line_breaks_are_preserved() -> None:
    value = "one  two\n\nthree"
    assert normalise(f"  {value}\r\n") == value


def test_normalisation_is_idempotent() -> None:
    value = normalise(" \u00a0Cafe\u0301\r\nbar\r ")
    assert normalise(value) == value


def test_only_text_is_accepted() -> None:
    with pytest.raises(TypeError):
        normalise(b"bytes")  # type: ignore[arg-type]


def test_no_fuzzy_or_semantic_matching_exists_in_the_package() -> None:
    banned = {"difflib", "rapidfuzz", "fuzzywuzzy", "Levenshtein", "jellyfish", "sentence_transformers", "sklearn", "numpy"}
    for path in PACKAGE.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            modules = (
                [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else []
            )
            assert not {module.split(".")[0] for module in modules} & banned, path.name
