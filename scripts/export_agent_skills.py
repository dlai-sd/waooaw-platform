# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-15
# Constitutional basis: C-059 (Implementation Traceability)
"""Export each deployable DMA skill as an Agent Skills directory: `<name>/SKILL.md` and `<name>/references/`.

Deterministic and read-only over the repository: the same inputs give byte-identical output. Run it only in the repository's Docker python
runner (never on the host):

    python scripts/export_agent_skills.py --check                # validate, lint and compare the committed index
    python scripts/export_agent_skills.py --index-write          # regenerate the committed export index
    python scripts/export_agent_skills.py --out build/skills     # write the skill directories

Mapping (SD-15): name = stable skill id lower-cased with `_` as `-`; description = description + " Use when " + whenToUse; the body is the skill's
repository instruction layer (L4) text when it exists, else a body generated from the manifest and headed GENERATED - DO NOT EDIT; references are the
domain packs, the tool declarations of the skill, its proposal payload schemas and its prerequisites. `allowed-tools` is never written and no
model provider or model name appears anywhere. Structural validity here is not competence: the export says nothing about how well a skill behaves.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agent_skills_validator as validator

ROOT = Path(__file__).resolve().parents[1]
DMA = Path("src/digital-marketing-agent")
BLOCKS = DMA / "contracts/skill-blocks.v1.json"
TOOLS = DMA / "contracts/tool-declarations.v1.json"
PACKS = DMA / "contracts/domain-packs"
PAYLOADS = DMA / "contracts/proposal-payloads"
LAYERS = DMA / "contracts/prompt-layers"
MODULES = DMA / "digital_marketing"
INDEX_PATH = Path("architecture/reference/ai-native/agent-skills-export-index.v1.json")
INDEX_SCHEMA = "waooaw.agent-skills-export-index/v1"
GENERATED_HEADING = "GENERATED - DO NOT EDIT"
COMPATIBILITY = (
    "Written for the WAOOAW Digital Professional runtime. The instructions do not depend on a model provider. "
    "Proposal-only: the skill prepares work for the owner to approve and never publishes, sends or pays by itself."
)
DESCRIBE_MAX = 400
PRESENT, ABSENT = "PRESENT", "ABSENT"
LAYER_MAX_LINES = validator.BODY_MAX_LINES - 20

# Model provider and model family names that must not appear in a portable definition (R040).
PROVIDER_NAMES = re.compile(
    r"\b(openai|open\s?ai|anthropic|claude|chatgpt|gpt[-\s]?\d\w*|gemini|llama[-\s]?\d?|mistral|cohere|deepseek|grok|qwen|"
    r"bedrock|vertex\s?ai|azure\s?openai)\b",
    re.IGNORECASE,
)


class ExportError(Exception):
    """The export cannot be produced; `errors` carry the skill id and a closed code each."""

    def __init__(self, errors: Sequence[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = list(errors)


@dataclass
class ExportResult:
    files: dict[str, bytes] = field(default_factory=dict)
    index: dict[str, Any] = field(default_factory=dict)
    absent: list[str] = field(default_factory=list)


def provider_hits(text: str) -> list[str]:
    """The model provider or model names found in a text, lower-cased and sorted."""
    return sorted({match.group(0).lower() for match in PROVIDER_NAMES.finditer(text)})


def skill_name(skill_id: str) -> str:
    return skill_id.lower().replace("_", "-")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(document: Any) -> bytes:
    return (json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _text(path: Path) -> str:
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def _quote(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def lint_sources(root: Path = ROOT) -> dict[str, list[str]]:
    """Provider names found in the source documents of a skill (R040): the skill blocks, the tool declarations and the domain packs."""
    sources = [root / BLOCKS, root / TOOLS, *sorted((root / PACKS).glob("*"))]
    found = {str(path.relative_to(root)): provider_hits(_text(path)) for path in sources if path.is_file()}
    return {path: hits for path, hits in found.items() if hits}


def layer_map(root: Path = ROOT) -> dict[str, list[str]]:
    """Skill id to the instruction layer names of the skill, read from the skill modules (`SKILL_ID` and `L4_LAYER`), in file order."""
    mapping: dict[str, list[str]] = {}
    for module in sorted((root / MODULES).glob("skill_*.py")):
        source = module.read_text(encoding="utf-8")
        skill = re.search(r'^SKILL_ID\s*=\s*"([A-Z0-9_]+)"', source, re.MULTILINE)
        layer = re.search(r'^L4_LAYER\s*=\s*"([a-z0-9_]+)@', source, re.MULTILINE)
        if skill and layer:
            mapping.setdefault(skill.group(1), []).append(layer.group(1))
    return mapping


def _instruction_text(root: Path, layers: Sequence[str]) -> str | None:
    """The layer texts of a skill; several layers are joined in file-name order, each under its own heading."""
    paths = sorted((p for p in (root / LAYERS / f"{layer}.l4.md" for layer in layers) if p.is_file()), key=lambda p: p.name)
    if len(paths) <= 1:
        return "".join(_text(p).strip("\n") + "\n" for p in paths) or None
    return (
        "\n\n".join(f"## Instruction layer: {p.name.removesuffix('.l4.md')}\n\n{_text(p).strip(chr(10))}" for p in paths) + "\n"
    )


def export_skill(skill_id: str, dest: Path, root: Path = ROOT) -> Path:
    """Write the directory of one skill under `dest` and return its path. Raises ExportError when the export is defective."""
    result = build_export(root)
    name = skill_name(skill_id)
    files = {path: data for path, data in result.files.items() if path.startswith(f"{name}/")}
    if not files:
        raise ExportError([f"{skill_id}: SKILL_UNKNOWN"])
    write_tree(ExportResult(files=files), dest)
    return dest / name


def _skill_version(declarations: Sequence[Mapping[str, Any]]) -> str | None:
    versions = sorted({str(item["skillVersion"]) for item in declarations})
    return versions[-1] if versions else None


def _generated_body(block: Mapping[str, Any], declarations: Sequence[Mapping[str, Any]]) -> str:
    needs = ", ".join(block["prerequisites"].get("needs", ())) or "none"
    any_of = "; ".join(" or ".join(group) for group in block["prerequisites"].get("anyOf", ())) or "none"
    kinds = sorted({f"{item['kind']} ({item['payloadType']})" for item in block["proposalTypes"]})
    operations = sorted({str(item["operation"]) for item in declarations})
    lines = [
        f"# {block['skillId']}",
        "",
        f"<!-- {GENERATED_HEADING}: built from the skill manifest; no instruction layer is written for this skill yet. -->",
        "",
        block["description"],
        "",
        f"Use when {block['whenToUse']}",
        "",
        "## Before this skill",
        f"- Needs: {needs}",
        f"- Needs at least one of: {any_of}",
        "",
        "## What it prepares",
        *[f"- {kind}" for kind in kinds],
        "",
        "## Operations",
        *[f"- {operation}" for operation in operations],
        "",
        "## Limits",
        "- It only proposes work for the owner to approve; it never publishes, sends, pays or stores by itself.",
        "- Its instruction layer is absent, so read the references before relying on it; this is not a competence claim.",
        "",
        "## References",
        "See references/ for the prerequisites, the tool declarations, the proposal payload schemas and the domain packs.",
        "",
    ]
    return "\n".join(lines)


def _skill_md(block: Mapping[str, Any], name: str, version: str, digest: str, layer: str, body: str) -> str:
    description = f"{block['description'].strip()} Use when {block['whenToUse'].strip()}"
    front = [
        "---",
        f"name: {name}",
        f"description: {_quote(description)}",
        f"compatibility: {_quote(COMPATIBILITY)}",
        "metadata:",
        f"  wao-skill-id: {_quote(block['skillId'])}",
        f"  wao-skill-version: {_quote(version)}",
        f"  wao-manifest-digest: {_quote(digest)}",
        '  wao-generated: "true"',
        f"  wao-instruction-layer: {_quote(layer)}",
        "---",
    ]
    return "\n".join(front) + "\n" + body


def _describe_errors(block: Mapping[str, Any]) -> list[str]:
    skill = str(block.get("skillId"))
    errors: list[str] = []
    for key in ("description", "whenToUse"):
        value = block.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{skill}: MISSING_DESCRIPTION ({key})")
        elif len(value) > DESCRIBE_MAX:
            errors.append(f"{skill}: DESCRIPTION_TOO_LONG ({key})")
    return errors


def build_export(root: Path = ROOT, blocks: Mapping[str, Any] | None = None) -> ExportResult:
    """The whole export in memory: relative path to bytes, plus the index. Raises ExportError listing every defect found."""
    blocks_bytes = (root / BLOCKS).read_bytes()
    document = json.loads(blocks_bytes) if blocks is None else blocks
    digest = "sha256:" + _sha256(blocks_bytes)
    tools = json.loads((root / TOOLS).read_bytes())["declarations"]
    layers = layer_map(root)
    pack_files = sorted((root / PACKS).glob("*"))
    result, errors, seen = ExportResult(), [], {}
    for block in document["skills"]:
        skill_id = str(block["skillId"])
        name = skill_name(skill_id)
        errors.extend(f"{skill_id}: {code}" for code in validator.name_errors(name))
        if name in seen:
            errors.append(f"{skill_id}: NAME_COLLISION with {seen[name]}")
        seen[name] = skill_id
        errors.extend(_describe_errors(block))
        declarations = [item for item in tools if item["skillId"] == skill_id]
        version = _skill_version(declarations)
        if version is None:
            errors.append(f"{skill_id}: MISSING_SKILL_VERSION")
        if errors and any(error.startswith(f"{skill_id}:") for error in errors):
            continue
        assert version is not None
        instruction = _instruction_text(root, layers.get(skill_id, ()))
        references: dict[str, bytes] = {}
        if instruction is None:
            body = _generated_body(block, declarations)
            state = ABSENT
            result.absent.append(skill_id)
        else:
            state = PRESENT
            body = instruction
            if len(body.split("\n")) > LAYER_MAX_LINES:
                references["references/instruction-layer.md"] = instruction.encode("utf-8")
                body = f"# {skill_id}\n\nThe full instruction text is long; read references/instruction-layer.md.\n"
        skill_md = _skill_md(block, name, version, digest, state, body)
        references["references/prerequisites.json"] = _json_bytes(block["prerequisites"])
        references["references/proposal-types.json"] = _json_bytes(block["proposalTypes"])
        references["references/tool-declarations.json"] = _json_bytes(declarations)
        for payload_type in sorted({str(item["payloadType"]) for item in block["proposalTypes"]}):
            path = root / PAYLOADS / f"{payload_type}.schema.json"
            if not path.is_file():
                errors.append(f"{skill_id}: PAYLOAD_SCHEMA_MISSING ({payload_type})")
                continue
            references[f"references/proposal-payloads/{path.name}"] = path.read_bytes()
        for path in pack_files:
            references[f"references/domain-packs/{path.name}"] = path.read_bytes()
        result.files[f"{name}/SKILL.md"] = skill_md.encode("utf-8")
        for relative, data in references.items():
            result.files[f"{name}/{relative}"] = data
        result.index.setdefault("skills", []).append(
            {
                "name": name,
                "skillId": skill_id,
                "skillVersion": version,
                "manifestDigest": digest,
                "skillMdSha256": _sha256(skill_md.encode("utf-8")),
                "instructionLayer": state,
            }
        )
    if errors:
        raise ExportError(errors)
    result.index["skills"].sort(key=lambda item: item["name"])
    result.index = {
        "schema": INDEX_SCHEMA,
        "manifestDigest": digest,
        "skillCount": len(result.index["skills"]),
        "instructionLayerAbsentCount": len(result.absent),
        "skills": result.index["skills"],
    }
    result.absent.sort()
    return result


def output_lint(result: ExportResult) -> dict[str, list[str]]:
    """Provider names found in the generated text files, by relative path."""
    found: dict[str, list[str]] = {}
    for path, data in sorted(result.files.items()):
        hits = provider_hits(data.decode("utf-8"))
        if hits:
            found[path] = hits
    return found


def index_bytes(result: ExportResult) -> bytes:
    return _json_bytes(result.index)


def write_tree(result: ExportResult, out: Path) -> None:
    """Write the skill directories under `out`, replacing each one wholly so a stale file cannot survive."""
    for name in sorted({path.split("/", 1)[0] for path in result.files}):
        shutil.rmtree(out / name, ignore_errors=True)
    for path, data in sorted(result.files.items()):
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export the DMA skills as Agent Skills directories.")
    parser.add_argument("--out", type=Path, help="write the skill directories here")
    parser.add_argument("--index-write", action="store_true", help="regenerate the committed export index")
    parser.add_argument("--check", action="store_true", help="validate, lint and compare with the committed index")
    args = parser.parse_args(argv)
    try:
        result = build_export(ROOT)
    except ExportError as error:
        print("EXPORT FAILED")
        for line in error.errors:
            print(f"  {line}")
        return 1
    problems = [f"PROVIDER_NAME {path}: {hits}" for path, hits in output_lint(result).items()]
    problems += [f"PROVIDER_NAME {path}: {hits}" for path, hits in lint_sources(ROOT).items()]
    for path, data in sorted(result.files.items()):
        if path.endswith("/SKILL.md"):
            problems += [f"{path}: {code}" for code in validator.check_text(data.decode("utf-8"), path.split("/", 1)[0])]
    if args.out:
        write_tree(result, args.out)
        report = validator.validate_tree(args.out)
        problems += [f"{name}: {codes}" for name, codes in report.errors.items()]
        print(f"validator: {report.validator}")
    if args.index_write:
        (ROOT / INDEX_PATH).write_bytes(index_bytes(result))
    if args.check and (ROOT / INDEX_PATH).read_bytes() != index_bytes(result):
        problems.append(f"INDEX_DRIFT {INDEX_PATH} (run --index-write)")
    print(f"skills exported: {result.index['skillCount']}; instruction layer ABSENT: {len(result.absent)}")
    for line in problems:
        print(f"  {line}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
