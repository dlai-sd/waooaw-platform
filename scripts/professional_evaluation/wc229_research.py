# Implements: validation/evidence/wc229/wc229-reproducibility-procedure.md (durable, checksum-verified research input)
# Constitutional basis: C-059 (Implementation Traceability)
"""Durable research input for the WC-229 generators. The bundle `DMA-PIT-Handover-v69.zip` is committed under validation/evidence/wc229/research with its
SHA-256. `verified_research_dir()` verifies the archive checksum, extracts it to a temporary cache and verifies every member against the bundle's own
SHA256SUMS.txt before returning the directory, so a clean checkout regenerates every register without any untracked or temporary path.
No network, model or spend.
"""

from __future__ import annotations

import hashlib
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / "validation/evidence/wc229/research"
ARCHIVE = RESEARCH / "DMA-PIT-Handover-v69.zip"
ARCHIVE_SHA = RESEARCH / "DMA-PIT-Handover-v69.zip.sha256"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_archive() -> str:
    """Return the verified archive digest or raise SystemExit with the reason."""
    expected = ARCHIVE_SHA.read_text(encoding="utf-8").split()[0]
    actual = _sha256(ARCHIVE.read_bytes())
    if actual != expected:
        raise SystemExit(f"research archive checksum mismatch: {actual} != {expected}")
    return actual


def verified_research_dir(explicit: Path | None = None) -> Path:
    """Return a directory holding the verified extracted bundle. An explicit directory is used as given (developer override)."""
    if explicit is not None:
        return explicit
    digest = verify_archive()
    target = Path(tempfile.gettempdir()) / f"wc229-research-{digest[:12]}"
    marker = target / ".verified"
    if marker.exists():
        return target
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ARCHIVE) as archive:
        archive.extractall(target)
    sums = (target / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    for line in sums:
        if not line.strip():
            continue
        expected, name = line.split(None, 1)
        name = name.strip().lstrip("*")
        member = target / name
        if not member.exists() or _sha256(member.read_bytes()) != expected:
            raise SystemExit(f"research member failed verification: {name}")
    marker.write_text(digest, encoding="utf-8")
    return target
