"""The comparison contract: the Founder-approved normalisation and nothing else."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §7 (comparison contract)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R005, WC224-R006
# Constitutional basis: C-049, C-059

from __future__ import annotations

import unicodedata

# The Unicode White_Space property (not Python's str.isspace, which also treats U+001C to U+001F as space).
UNICODE_WHITE_SPACE = frozenset(
    "\u0009\u000a\u000b\u000c\u000d\u0020\u0085\u00a0\u1680"
    "\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a"
    "\u2028\u2029\u202f\u205f\u3000"
)


def normalise(text: str) -> str:
    """Unicode NFC; CRLF and CR to LF; leading and trailing Unicode White_Space removed. Nothing else is changed.

    Not permitted, and absent by design: NFKC, case folding, internal-whitespace collapsing, fuzzy or semantic matching.
    """
    if not isinstance(text, str):
        raise TypeError("normalise expects text")
    value = unicodedata.normalize("NFC", text)
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    start = 0
    end = len(value)
    while start < end and value[start] in UNICODE_WHITE_SPACE:
        start += 1
    while end > start and value[end - 1] in UNICODE_WHITE_SPACE:
        end -= 1
    return value[start:end]


def texts_equal(left: str, right: str) -> bool:
    """Exact equality after the listed normalisation, and only that."""
    return normalise(left) == normalise(right)
