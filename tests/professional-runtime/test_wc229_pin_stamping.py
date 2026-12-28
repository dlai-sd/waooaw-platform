# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.4 (WC229-R031)
"""Authored with the implementation; executed in the consolidated verification phase."""

from __future__ import annotations

from real_work_gateway import _with_pin


def test_a_proposal_of_a_pinned_kind_carries_the_pin_it_lacks_and_one_that_names_its_own_is_left() -> None:
    pin = {"skillVersion": "1.2.0", "schemaDigest": "sha256:" + "a" * 64}
    assert _with_pin({"kind": "EVENT"}, pin) == {"kind": "EVENT", **pin}
    own = {"kind": "EVENT", "schemaDigest": "sha256:" + "b" * 64}
    assert _with_pin(own, pin)["schemaDigest"] == "sha256:" + "b" * 64
    assert _with_pin({"kind": "EVENT"}, None) == {"kind": "EVENT"}
