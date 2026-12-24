# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.1 (CS-03 digest mismatch)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 CS-03: a prompt whose text is not the text of its pinned digest is refused before it reaches a model."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from conversation_generation import prompt_artifact_digest
from conversation_generation_provider import InstitutionalOllamaProvider

WRAPPER = "RAW_SYSTEM_DOUBLE_NEWLINE"


def _binding(system_prompt: str, digest_of: str) -> SimpleNamespace:
    return SimpleNamespace(
        system_prompt=system_prompt,
        prompt_wrapper=WRAPPER,
        prompt_digest=prompt_artifact_digest(digest_of, WRAPPER),
        conversation_context=None,
    )


def test_a_layer_text_that_differs_from_its_pinned_digest_is_refused_and_the_pinned_text_is_sent() -> None:
    request = SimpleNamespace(input=SimpleNamespace(text="the owner's words"))
    pinned = "# professional_reasoner@1 pinned text"

    sent = InstitutionalOllamaProvider._prompt(_binding(pinned, pinned), request)
    assert sent == pinned + "\n\nthe owner's words"

    with pytest.raises(ValueError, match="does not match its immutable policy artifact"):
        InstitutionalOllamaProvider._prompt(_binding(pinned + " altered", pinned), request)
