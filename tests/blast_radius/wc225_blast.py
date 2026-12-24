# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4
# Constitutional basis: C-059 (Implementation Traceability)
"""Digest vectors per professional and the eight change classes of SD-28, on in-memory copies of the real definition files.

A vector holds the admission content digest, the per-skill, per-pack and per-prompt-layer digests, the tool registry digest, the
model profile digest, the policy refs, the shared-core digest, the context schema version and the cost policy version. Results are
deterministic functions of exactly the inputs each suite depends on, so a change reaches a result only through an input it really
feeds. Nothing is written to disk and nothing here is a behavioural measure of a professional. The tutor and agriculture
professionals are SYNTHETIC.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DMA = "src/digital-marketing-agent/contracts"
TRADING = "src/agent-adapters/trading"
SYNTHETIC = "tests/fixtures/professional-intelligence/professionals"
CORE = "src/professional-runtime/intelligence"
NAMES = ("dma", "trading", "tutor", "agriculture")
TUTOR_MANIFEST = f"{SYNTHETIC}/tutor/manifest.json"
NEW_TUTOR_SKILL = "SYNTHETIC_NEW_SKILL"


def sha(data: bytes | str) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def canon(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


@dataclass(frozen=True)
class World:
    files: Mapping[str, bytes]
    profiles: Mapping[str, str]
    policies: Mapping[str, str]
    context_current: str
    context_supported: tuple[str, ...]
    cost_policy: str


def load_world(root: Path = ROOT) -> World:
    files: dict[str, bytes] = {}
    for directory, pattern in (
        (f"{DMA}/prompt-layers", "*"),
        (f"{DMA}/domain-packs", "*"),
        (TRADING, "*.py"),
        (SYNTHETIC, "*"),
        (CORE, "*.py"),
    ):
        for path in sorted((root / directory).rglob(pattern)):
            if path.is_file() and "__pycache__" not in path.parts:
                files[path.relative_to(root).as_posix()] = path.read_bytes()
    files[f"{DMA}/tool-declarations.v1.json"] = (root / DMA / "tool-declarations.v1.json").read_bytes()
    return World(
        files=files,
        profiles={name: f"model-profile-{name}-v1" for name in NAMES},
        policies={"ce": "ce-policy-v1", "negative-actions": "negative-actions-v1"},
        context_current="1",
        context_supported=("1",),
        cost_policy="cost-policy-v1",
    )


def _under(world: World, prefix: str) -> dict[str, bytes]:
    return {path[len(prefix) + 1 :]: data for path, data in world.files.items() if path.startswith(prefix + "/")}


def _grouped(entries: Mapping[str, bytes], stem: Callable[[str], str | None]) -> dict[str, str]:
    groups: dict[str, list[str]] = {}
    for name, data in sorted(entries.items()):
        key = stem(name)
        if key is not None:
            groups.setdefault(key, []).append(f"{name}:{sha(data)}")
    return {key: sha("\n".join(items)) for key, items in groups.items()}


def _pack_stem(entry: str) -> str | None:
    kind, _, leaf = entry.partition("/")
    if kind == "layer":
        return re.sub(r"^domain_|\..*$", "", leaf)
    return leaf.split(".")[0]


def _dma_parts(world: World) -> dict[str, Any]:
    layers = _under(world, f"{DMA}/prompt-layers")
    packs = _under(world, f"{DMA}/domain-packs")
    pack_entries = {f"layer/{n}": d for n, d in layers.items() if n.startswith("domain_")}
    pack_entries.update({f"pack/{n}": d for n, d in packs.items()})
    return {
        "skills": _grouped(layers, lambda n: n.split(".")[0] if n.startswith("skill_") else None),
        "packs": _grouped(pack_entries, _pack_stem),
        "promptLayers": {n: sha(d) for n, d in layers.items()},
        "tools": sha(world.files[f"{DMA}/tool-declarations.v1.json"]),
    }


def _parts(world: World, name: str) -> dict[str, Any]:
    if name == "dma":
        return _dma_parts(world)
    if name == "trading":
        files = _under(world, TRADING)
        return {
            "skills": {"adapter": sha(files["adapter.py"]), "declaration": sha(files["declaration.py"])},
            "packs": {},
            "promptLayers": {},
            "tools": sha(files["service.py"]),
        }
    base = f"{SYNTHETIC}/{name}"
    manifest = json.loads(world.files[f"{base}/manifest.json"].decode("utf-8"))
    envelope = {key: value for key, value in manifest.items() if key not in ("skills", "tools")}
    blocks = _under(world, f"{base}/blocks")
    return {
        "skills": {item["skillId"]: sha(canon(item)) for item in manifest["skills"]},
        "packs": {leaf.split(".")[0]: sha(data) for leaf, data in blocks.items()},
        "promptLayers": {
            "experience.json": sha(world.files[f"{base}/experience.json"]),
            "manifest-envelope": sha(canon(envelope)),
        },
        "tools": sha(canon(manifest.get("tools"))),
    }


def shared_core_digest(world: World) -> str:
    return sha("\n".join(f"{p}:{sha(d)}" for p, d in sorted(world.files.items()) if p.startswith(CORE + "/")))


def vector(world: World, name: str) -> dict[str, Any]:
    parts = _parts(world, name)
    content = {key: parts[key] for key in ("skills", "packs", "promptLayers", "tools")}
    return {
        "admissionContentDigest": sha(canon(content)),
        "skills": parts["skills"],
        "packs": parts["packs"],
        "promptLayers": parts["promptLayers"],
        "toolRegistryDigest": parts["tools"],
        "modelProfileDigest": sha(world.profiles[name]),
        "policyRefs": dict(world.policies),
        "sharedCoreDigest": shared_core_digest(world),
        "contextSchemaVersion": world.context_current,
        "costPolicyVersion": world.cost_policy,
    }


def results(world: World, name: str) -> dict[str, Any]:
    """Deterministic suite results; each is a digest of only the inputs that suite depends on."""
    v = vector(world, name)
    return {
        "skills": {skill: sha(canon([digest, v["toolRegistryDigest"]])) for skill, digest in v["skills"].items()},
        "packs": {pack: sha(canon(digest)) for pack, digest in v["packs"].items()},
        "conformance": sha(canon([v["sharedCoreDigest"], v["admissionContentDigest"], v["modelProfileDigest"]])),
        "authority": sha(canon([v["policyRefs"], v["toolRegistryDigest"]])),
        "context": sha(canon([v["contextSchemaVersion"], v["admissionContentDigest"]])),
        "cost": sha(canon([v["costPolicyVersion"], v["modelProfileDigest"]])),
    }


def flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key, item in value.items():
            out.update(flatten(item, f"{prefix}.{key}" if prefix else str(key)))
        return out
    return {prefix: value}


def differing(before: Mapping[str, Any], after: Mapping[str, Any]) -> set[str]:
    a, b = flatten(before), flatten(after)
    return {key for key in a.keys() | b.keys() if a.get(key) != b.get(key)}


def context_compatible(pinned: str, world: World) -> bool:
    """A relationship pinned at a context schema version stays readable while that version is still supported."""
    return pinned in world.context_supported


def _edit(world: World, path: str, extra: bytes) -> World:
    return replace(world, files={**world.files, path: world.files[path] + extra})


def _dma_skill(world: World) -> World:
    return _edit(world, f"{DMA}/prompt-layers/skill_customer_profiling.l4.md", b"\nAn improved step.\n")


def _beauty_pack(world: World) -> World:
    return _edit(world, f"{DMA}/prompt-layers/domain_beauty_artist.l3.md", b"\nAn updated pack paragraph.\n")


def _tutor_skill(world: World) -> World:
    manifest = json.loads(world.files[TUTOR_MANIFEST].decode("utf-8"))
    added = {"skillId": NEW_TUTOR_SKILL, "skillVersion": "0.0.1", "description": "UNVERIFIED structure only: a fixture skill."}
    manifest["skills"].append(added)
    return replace(world, files={**world.files, TUTOR_MANIFEST: json.dumps(manifest, indent=2).encode("utf-8")})


def _trading_profile(world: World) -> World:
    return replace(world, profiles={**world.profiles, "trading": "model-profile-trading-v2"})


def _shared_planner(world: World) -> World:
    return _edit(world, f"{CORE}/loop.py", b"\n# a shared planner edit\n")


def _ce_policy(world: World) -> World:
    return replace(world, policies={**world.policies, "ce": "ce-policy-v2"})


def _context_contract(world: World) -> World:
    return replace(world, context_current="2", context_supported=("1", "2"))


def _pricing(world: World) -> World:
    return replace(world, cost_policy="cost-policy-v2")


CHANGE_CLASSES: dict[str, Callable[[World], World]] = {
    "dma_l4_skill_improved": _dma_skill,
    "beauty_artist_l3_pack_updated": _beauty_pack,
    "tutor_skill_added": _tutor_skill,
    "trading_model_profile_changed": _trading_profile,
    "shared_planner_changed": _shared_planner,
    "ce_policy_changed": _ce_policy,
    "shared_context_contract_changed": _context_contract,
    "wbe_pricing_changed": _pricing,
}
