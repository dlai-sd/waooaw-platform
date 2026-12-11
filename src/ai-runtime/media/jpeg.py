# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §1a U3 and U4 (WC218-R004, R012)
# Constitutional basis: C-061, C-062
"""A small JPEG reader and writer for what the gateway must check and stamp: size, colour space and the provenance segment.

It reads and writes marker segments only; it never decodes pixels (no imaging library is on the AIR package list). A re-encode or a
resize by any other tool strips the vendor's C2PA signature, so WAOOAW's own provenance segment is added last and can be carried over.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Literal

SOI = b"\xff\xd8"
EOI = b"\xff\xd9"
_SOF_MARKERS = frozenset({0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF})
_STANDALONE = frozenset({0x01, *range(0xD0, 0xD8)})
_APP1, _APP2, _APP11, _APP14, _COM, _SOS = 0xE1, 0xE2, 0xEB, 0xEE, 0xFE, 0xDA
XMP_PREFIX = b"http://ns.adobe.com/xap/1.0/\x00"
PROVENANCE_NAMESPACE = "https://waooaw.com/ns/provenance/1.0/"
_ICC_PREFIX = b"ICC_PROFILE\x00"
_EXIF_PREFIX = b"Exif\x00\x00"
_MAX_SEGMENT = 65533


class JpegError(ValueError):
    """The bytes are not a well-formed JPEG for the gateway's purposes."""


@dataclass(frozen=True)
class Segment:
    marker: int
    start: int
    end: int

    @property
    def payload_range(self) -> tuple[int, int]:
        return self.start + 4, self.end


@dataclass(frozen=True)
class JpegInfo:
    width: int
    height: int
    components: int
    progressive: bool
    icc_profile: bytes | None
    exif_colour_space: int | None
    segments: tuple[Segment, ...]
    scan_offset: int


def _segments(data: bytes) -> tuple[list[Segment], int]:
    if not data.startswith(SOI):
        raise JpegError("not a JPEG")
    if not data.endswith(EOI):
        raise JpegError("truncated JPEG")
    position, found = 2, []
    while True:
        if position + 4 > len(data) or data[position] != 0xFF:
            raise JpegError("malformed marker")
        marker = data[position + 1]
        if marker == 0xFF:  # fill byte
            position += 1
            continue
        if marker in _STANDALONE:
            position += 2
            continue
        length = int.from_bytes(data[position + 2 : position + 4], "big")
        end = position + 2 + length
        if length < 2 or end > len(data):
            raise JpegError("malformed segment")
        found.append(Segment(marker, position, end))
        if marker == _SOS:
            return found, position
        position = end


def _exif_colour_space(payload: bytes) -> int | None:
    """The EXIF ColorSpace tag (0xA001): 1 is sRGB."""
    if not payload.startswith(_EXIF_PREFIX) or len(payload) < 14:
        return None
    tiff = payload[6:]
    order: Literal["little", "big"]
    if tiff[:2] == b"II":
        order = "little"
    elif tiff[:2] == b"MM":
        order = "big"
    else:
        return None
    queue = [int.from_bytes(tiff[4:8], order)]
    seen: set[int] = set()
    while queue:
        at = queue.pop()
        if at in seen or at + 2 > len(tiff):
            continue
        seen.add(at)
        count = int.from_bytes(tiff[at : at + 2], order)
        for index in range(min(count, 64)):
            entry = tiff[at + 2 + index * 12 : at + 14 + index * 12]
            if len(entry) < 12:
                break
            tag = int.from_bytes(entry[0:2], order)
            if tag == 0x8769:  # Exif sub-IFD pointer
                queue.append(int.from_bytes(entry[8:12], order))
            elif tag == 0xA001:
                return int.from_bytes(entry[8:10], order)
    return None


def inspect(data: bytes) -> JpegInfo:
    segments, scan_offset = _segments(data)
    width = height = components = 0
    progressive = False
    icc: bytes | None = None
    exif_space: int | None = None
    for segment in segments:
        begin, end = segment.payload_range
        payload = data[begin:end]
        if segment.marker in _SOF_MARKERS and len(payload) >= 6:
            height = int.from_bytes(payload[1:3], "big")
            width = int.from_bytes(payload[3:5], "big")
            components = payload[5]
            progressive = segment.marker in (0xC2, 0xC6, 0xCA, 0xCE)
        elif segment.marker == _APP2 and payload.startswith(_ICC_PREFIX):
            icc = (icc or b"") + payload[len(_ICC_PREFIX) + 2 :]
        elif segment.marker == _APP1 and exif_space is None:
            exif_space = _exif_colour_space(payload)
    if not (width and height and components):
        raise JpegError("no frame header")
    return JpegInfo(width, height, components, progressive, icc, exif_space, tuple(segments), scan_offset)


def is_srgb(info: JpegInfo) -> bool:
    """sRGB: three components and either no profile (the JPEG default), an sRGB profile or the EXIF sRGB flag. CMYK and any other profile are not."""
    if info.components != 3:
        return False
    if info.icc_profile is not None:
        return b"sRGB" in info.icc_profile[:512]
    return info.exif_colour_space in (None, 1)


def make_segment(marker: int, payload: bytes) -> bytes:
    if len(payload) + 2 > _MAX_SEGMENT:
        raise JpegError("segment too large")
    return bytes([0xFF, marker]) + (len(payload) + 2).to_bytes(2, "big") + payload


_segment = make_segment


def _is_provenance(data: bytes, segment: Segment) -> bool:
    begin, end = segment.payload_range
    return segment.marker == _APP1 and data[begin:end].startswith(XMP_PREFIX) and PROVENANCE_NAMESPACE.encode() in data[begin:end]


def build_provenance_segment(fields: dict[str, str | int | bool]) -> bytes:
    """One XMP segment holding WAOOAW's own provenance as JSON inside a minimal packet: ids, digests and versions, never prompt text."""
    body = json.dumps(fields, sort_keys=True, separators=(",", ":")).replace("]]>", "]] >")
    packet = (
        '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        f'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        f'<rdf:Description xmlns:waooaw="{PROVENANCE_NAMESPACE}"><waooaw:record><![CDATA[{body}]]></waooaw:record>'
        '</rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end="w"?>'
    )
    return _segment(_APP1, XMP_PREFIX + packet.encode("utf-8"))


def read_provenance(data: bytes) -> dict[str, str | int | bool] | None:
    try:
        info = inspect(data)
    except JpegError:
        return None
    for segment in info.segments:
        if _is_provenance(data, segment):
            begin, end = segment.payload_range
            text = data[begin:end].decode("utf-8", "replace")
            start, stop = text.find("<![CDATA["), text.find("]]>")
            if start < 0 or stop < start:
                return None
            try:
                value = json.loads(text[start + 9 : stop])
            except ValueError:
                return None
            return value if isinstance(value, dict) else None
    return None


def has_c2pa(data: bytes) -> bool:
    """The vendor's signed manifest travels in APP11 (JUMBF)."""
    info = inspect(data)
    return any(segment.marker == _APP11 and b"jumb" in data[segment.start + 4 : segment.start + 24] for segment in info.segments)


def stamp(data: bytes, provenance: bytes) -> bytes:
    """Replace any WAOOAW provenance and the vendor's C2PA (which this edit would invalidate anyway) with ``provenance``, placed right after SOI."""
    info = inspect(data)
    first = info.segments[0]
    # JFIF wants its APP0 first; the provenance goes right after it.
    insert_at = first.end if first.marker == 0xE0 else 2
    pieces = [data[:insert_at], provenance]
    cursor = insert_at
    for segment in info.segments:
        if segment.marker == _SOS:
            break
        if segment.start >= insert_at and (_is_provenance(data, segment) or segment.marker == _APP11):
            pieces.append(data[cursor : segment.start])
            cursor = segment.end
    pieces.append(data[cursor:])
    return b"".join(pieces)


def carry_provenance(original: bytes, reencoded: bytes) -> bytes:
    """A re-encode strips markers; copy WAOOAW's provenance segment from ``original`` into ``reencoded`` (GE-R025)."""
    info = inspect(original)
    for segment in info.segments:
        if _is_provenance(original, segment):
            return stamp(reencoded, original[segment.start : segment.end])
    raise JpegError("the original carries no provenance to keep")


def minimal_jpeg(width: int, height: int, *, components: int = 3, icc_profile: bytes | None = None, extra: bytes = b"") -> bytes:
    """A structurally valid JPEG (markers, frame header, empty scan) for fakes and tests. It is not decodable; nothing here decodes."""
    parts = [SOI, _segment(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")]
    if icc_profile is not None:
        parts.append(_segment(_APP2, _ICC_PREFIX + b"\x01\x01" + icc_profile))
    if extra:
        parts.append(extra)
    frame = b"\x08" + height.to_bytes(2, "big") + width.to_bytes(2, "big") + bytes([components])
    frame += b"".join(bytes([n + 1, 0x11, 0]) for n in range(components))
    parts.append(_segment(0xC0, frame))
    parts.append(_segment(_SOS, bytes([components]) + b"".join(bytes([n + 1, 0]) for n in range(components)) + b"\x00\x3f\x00"))
    parts.append(b"\x00" * 16 + EOI)
    return b"".join(parts)
