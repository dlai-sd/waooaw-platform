# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §1a U3 (WC218-R004, WC218-R029 size part)
# Constitutional basis: C-061
"""The pre-flight on a render's output: JPEG, sRGB, within the byte limit and Meta's width and aspect range. Anything else is refused."""

from __future__ import annotations

from dataclasses import dataclass

from media import jpeg
from media.rules import OutputRules


@dataclass(frozen=True)
class OutputCheck:
    problems: tuple[str, ...]
    width: int = 0
    height: int = 0

    @property
    def ok(self) -> bool:
        return not self.problems


def check_output(data: bytes, rules: OutputRules) -> OutputCheck:
    if len(data) > rules.byte_limit:
        return OutputCheck(("too_large",))
    try:
        info = jpeg.inspect(data)
    except jpeg.JpegError:
        return OutputCheck(("not_jpeg",))
    problems: list[str] = []
    if not jpeg.is_srgb(info):
        problems.append("not_srgb")
    if not rules.min_width <= info.width <= rules.max_width:
        problems.append("width_out_of_range")
    low_w, low_h = rules.aspect_min
    high_w, high_h = rules.aspect_max
    # width/height between 4:5 and 1.91:1, compared as integers so 1080x1350 is exactly on the edge and inside.
    if info.width * low_h < info.height * low_w or info.width * high_h > info.height * high_w:
        problems.append("aspect_out_of_range")
    return OutputCheck(tuple(problems), info.width, info.height)
