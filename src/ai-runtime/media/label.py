# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §6, §6.1 and §8 (LabelStamper; WC218-R004, R012)
# Constitutional basis: C-061, C-062; Founder decision FD-19
"""Applies the label plan of the ``ai.label`` rule set in memory. A label that cannot be applied is `label_failed`, and nothing is released."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol

from media import jpeg
from media.rules import LabelPlan


class LabelFailed(Exception):  # noqa: N818
    """The plan could not be applied; the asset is never released (GE-R006)."""


class VisibleLabelRenderer(Protocol):  # pragma: no cover
    """Draws the plan's visible label into the pixels. Needs an imaging library, so it is a port; none is configured by default."""

    def render(self, data: bytes, wording: str, placement: str) -> bytes: ...


class LabelOutcome:
    def __init__(self, data: bytes, visible: bool, metadata: str, rule_set_version: str) -> None:
        self.data = data
        self.visible = visible
        self.metadata = metadata
        self.rule_set_version = rule_set_version


class LabelStamper:
    def __init__(self, plan: LabelPlan, renderer: VisibleLabelRenderer | None = None) -> None:
        self._plan = plan
        self._renderer = renderer

    @property
    def rule_set_version(self) -> str:
        return self._plan.version

    def stamp(
        self,
        data: bytes,
        *,
        kind: str,
        person_like: bool,
        job_id: str,
        vendor: str,
        vendor_output_digest: str,
        now: datetime | None = None,
    ) -> LabelOutcome:
        """Visible label first where the plan requires one, then WAOOAW's metadata last, so no later step can strip it."""
        visible = self._plan.visible_required(kind, person_like)
        if visible:
            if self._renderer is None:
                raise LabelFailed("a visible label is required and no renderer is configured")
            try:
                data = self._renderer.render(data, self._plan.wording, self._plan.placement)
                jpeg.inspect(data)
            except Exception as error:
                raise LabelFailed("the visible label could not be applied") from error
        provenance = jpeg.build_provenance_segment(
            {
                "producer": self._plan.producer,
                "aiGenerated": True,
                "labelRuleSet": self._plan.version,
                "jobId": job_id,
                "vendor": vendor,
                "vendorOutputDigest": vendor_output_digest,
                "visibleLabel": visible,
                "createdAt": (now or datetime.now(UTC)).isoformat(),
            }
        )
        try:
            stamped = jpeg.stamp(data, provenance)
        except jpeg.JpegError as error:
            raise LabelFailed("the provenance metadata could not be embedded") from error
        record = jpeg.read_provenance(stamped)
        if record is None or record.get("aiGenerated") is not True:
            raise LabelFailed("the provenance metadata did not read back")
        return LabelOutcome(stamped, visible, "EMBEDDED", self._plan.version)

    @staticmethod
    def carry_provenance(original: bytes, reencoded: bytes) -> bytes:
        """After any re-encode or resize the vendor's C2PA is gone; WAOOAW's own provenance is copied over (GE-R025)."""
        try:
            return jpeg.carry_provenance(original, reencoded)
        except jpeg.JpegError as error:
            raise LabelFailed("the provenance metadata could not be carried over") from error
