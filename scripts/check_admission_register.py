#!/usr/bin/env python3
# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md (WC236-R018: the deterministic admission consistency check, discrepancies D1 to D7)
# Constitutional basis: C-059 (Implementation Traceability)
"""Compares the governed admission consistency register with what the sources say today and fails on any difference.

    python3 scripts/check_admission_register.py            # exit 0 when every discrepancy matches the register

It reads files only (no network, no database, no running service), so it is deterministic and runs in the Python test runner. The
running-image comparison itself happens at activation (Business Platform and the adapter); this check proves the binding is wired.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dma_admission_digest  # noqa: E402

REGISTER = ROOT / "src/digital-marketing-agent/contracts/admission-consistency-register.v1.json"
STATUSES = ("RECONCILED", "DECIDED", "FOUNDER_RESERVED")


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _primary(locale: str) -> str:
    return locale.split("-", 1)[0].lower()


def _switch_keys(path: Path) -> list[str]:
    for node in ast.parse(_text(path)).body:
        target = node.target if isinstance(node, ast.AnnAssign) else None
        if isinstance(target, ast.Name) and target.id == "SWITCH_ENVIRONMENT" and isinstance(node, ast.AnnAssign) and node.value:
            return sorted(ast.literal_eval(node.value))
    raise ValueError(f"no SWITCH_ENVIRONMENT in {path}")


def _tf_list(text: str, pattern: str) -> list[str]:
    match = re.search(pattern, text)
    return re.findall(r'"([^"]+)"', match.group(1)) if match else []


def observe(root: Path = ROOT, register: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    """The facts each discrepancy is about, read from the sources the register names."""
    register = register or _json(root / REGISTER.relative_to(ROOT))
    src = {name: root / path for name, path in register["sources"].items()}
    admission = _json(src["admission"])
    tuple_ = _json(src["compatibilityTuple"])
    planner = _json(src["plannerDeclaration"])
    blocks = _json(src["skillBlocks"])
    policies = _json(src["policies"])
    identity = admission["professionalIdentity"]
    admitted = sorted(skill["skillId"] for skill in admission["skillManifest"])
    declared = sorted({capability["skillId"] for capability in planner["capabilities"] if "skillId" in capability})
    catalogue = sorted(skill["skillId"] for skill in blocks["skills"])

    d1 = {
        "admitted": admitted,
        "declaredByPlanner": declared,
        "declaredNotAdmitted": sorted(set(declared) - set(admitted)),
        "admittedNotInCatalogue": sorted(set(admitted) - set(catalogue)),
        "declaredNotInCatalogue": sorted(set(declared) - set(catalogue)),
        "catalogueSize": len(catalogue),
        "notOfferedCapabilities": sorted(
            capability["capabilityId"] for capability in planner["capabilities"] if capability.get("skillId") not in admitted
        ),
        "notAdmittedRuleInDiscovery": "NOT_ADMITTED" in _text(src["discovery"]) and "admitted" in _text(src["discovery"]),
    }

    tail = register["sources"]["admission"].removeprefix("src/")
    d2 = {
        "sourcePath": register["sources"]["admission"],
        "referencedByImage": tail in _text(root / "src/business-platform/Dockerfile"),
        "referencedByProject": tail in _text(root / "src/business-platform/business-platform.csproj"),
        "referencedByWorkflow": register["sources"]["admission"] in _text(root / ".github/workflows/environment-deployment.yaml"),
        "canonicalDigestMatches": dma_admission_digest.digest(src["admission"]) == _text(src["canonicalDigest"]).strip(),
        "admissionArtifactDigestEqualsTupleOciDigest": admission["runtimeAdapter"]["artifactDigest"] == tuple_["ociDigest"],
        "platformRequiresRunningImageDigestWhenSet": "AgentPackages:RequireRunningImageDigest" in _text(src["approvalService"]),
        "adapterChecksRunningImageDigest": "DMA_ARTIFACT_DIGEST" in _text(src["adapter"]),
        "deploymentBindsImageDigest": "AgentPackages__ArtifactDigests__DIGITAL_MARKETING_LOCAL_SERVICE"
        in _text(src["imageBinding"]),
    }

    d3 = {
        "professionalVersion": {
            "admission": identity["professionalVersion"],
            "tuple": tuple_["professionalVersion"],
            "plannerContract": planner["contractVersion"],
        },
        "skillVersions": sorted(
            {skill["skillVersion"] for skill in admission["skillManifest"]}
            | {capability["skillVersion"] for capability in planner["capabilities"] if "skillVersion" in capability}
        ),
        "specificationRevision": {
            "admission": identity["agentSpecification"]["version"],
            "tuple": tuple_["specificationRevision"],
        },
        "manifestVersion": {"tuple": tuple_["manifestVersion"], "skillBlocks": blocks["manifestVersion"]},
        "protocolVersion": {"admission": admission["runtimeAdapter"]["protocolVersion"], "tuple": tuple_["wc115ProtocolVersion"]},
        "adapterVersion": {"tuple": tuple_["adapterVersion"]},
    }

    layers = src["promptLayers"]
    l3_versions = []
    for path in layers.glob("digital_marketing_expertise.l3*.md"):
        match = re.fullmatch(r"digital_marketing_expertise\.l3(?:\.v(\d+))?\.md", path.name)
        if match:
            l3_versions.append(int(match.group(1) or 1))
    d4 = {
        "l3Pinned": sorted({f"{s['l3Layer']['name']}@{s['l3Layer']['version']}" for s in admission["skillManifest"]}),
        "l3FileVersions": sorted(l3_versions),
        "readerVersionsAcceptedByBusinessPlatform": sorted(
            int(value) for value in re.findall(r"ReaderLayerVersion\d*\s*=\s*(\d+)", _text(src["trialPassLayers"]))
        ),
        "readerDefaultInProfessionalRuntime": (
            re.search(r'DEFAULT_READER_LAYER\s*=\s*"([^"]+)"', _text(src["readerDefault"])) or [None, None]
        )[1],
        "draftMarkerFiles": sorted(path.name for path in layers.glob("*.md") if "NOT DOMAIN REVIEWED" in _text(path)),
    }
    markers = set(d4["draftMarkerFiles"])
    pinned_files = {
        f"{s['l3Layer']['name']}.l3.md"
        if int(s["l3Layer"]["version"]) == 1
        else f"{s['l3Layer']['name']}.l3.v{s['l3Layer']['version']}.md"
        for s in admission["skillManifest"]
    }
    admission_text = _text(src["admission"])
    expertise = _json(src["skillExpertise"])
    d4.update(
        {
            "inForceUnreviewed": sorted(name for name in pinned_files if name in markers),
            "inForceUnpublishedVersions": sorted(
                int(s["l3Layer"]["version"]) for s in admission["skillManifest"] if int(s["l3Layer"]["version"]) not in (1,)
            ),
            "l4DraftsReferencedByAdmission": sorted(
                name.removesuffix(".l4.md")
                for name in markers
                if name.endswith(".l4.md") and f'"{name.removesuffix(".l4.md")}' in admission_text
            ),
            "expertiseConsultableStatuses": sorted(planner.get("intelligence", {}).get("expertiseStatuses", [])),
            "expertiseReviewStatuses": sorted({skill["reviewStatus"] for skill in expertise["skills"]}),
        }
    )

    settings = _text(src["languagesSetting"])
    default = _tf_list(settings, r"dma_languages\s*=\s*optional\(list\(string\),\s*\[([^\]]*)\]")
    allowed = _tf_list(settings, r"contains\(\[([^\]]*)\],\s*language\)")
    admitted_languages = sorted(identity["supportedLanguages"])
    d5 = {
        "admission": admitted_languages,
        "environmentDefault": default,
        "environmentAllowed": allowed,
        "allowedButNotAdmitted": sorted({_primary(value) for value in allowed} - set(admitted_languages)),
        "defaultNotAdmitted": sorted({_primary(value) for value in default} - set(admitted_languages)),
    }
    policy = register["discrepancies"]["D5"]["policy"]
    qualified = set(policy["qualifiedLanguages"])
    pending = set(policy["claimedPendingQualification"])
    claimed = set(admitted_languages) | {_primary(value) for value in default}
    vocabulary = re.search(r"^LANGUAGES\s*=\s*\{([^}]*)\}", _text(src["runtimeLanguages"]), re.MULTILINE)
    required = set(_json(src["competencyCases"])["requiredLanguages"])
    d5.update(
        {
            "runtimeLanguageVocabulary": sorted(re.findall(r'"([a-z]{2})":', vocabulary.group(1))) if vocabulary else [],
            "competencyRequiredLanguages": sorted(required),
            "claimed": sorted(claimed),
            "qualified": sorted(qualified),
            "claimedWithoutQualifiedCoverage": sorted(claimed - qualified - pending),
            "claimedPendingQualification": sorted(claimed - qualified),
            "qualifiedOutsideCompetencySet": sorted(qualified - required),
            "notClaimed": sorted(({_primary(value) for value in allowed} | required) - claimed),
        }
    )

    refs = sorted(
        {
            skill["conversationOperation"]["modelPolicy"]["ref"]
            for skill in admission["skillManifest"]
            if "conversationOperation" in skill
        }
    )
    cap_text = _text(src["aiRuntimeModelPolicyCap"])
    classes = ast.literal_eval(re.search(r"POLICY_CLASSES:\s*Final\s*=\s*(\{.*?\n\})", cap_text, re.DOTALL).group(1))
    content = {
        policy["ref"]: {
            "tiers": sorted(policy["content"]["allowedTiers"]),
            "regions": sorted(policy["content"]["allowedRegions"]),
            "maxPromptTokens": policy["content"]["maximumPromptTokens"],
            "maxOutputTokens": policy["content"]["maximumOutputTokens"],
        }
        for policy in policies["modelPolicies"]
        if policy["ref"] in refs
    }
    d6 = {
        "admittedModelPolicies": refs,
        "policyClasses": {
            name: {"neutralClass": c["neutralClass"], "tiers": list(c["tiers"]), "regions": list(c["regions"])}
            for name, c in classes.items()
        },
        "policyContentClass": content,
        "classMatchesPolicyContent": all(
            ref.rsplit("/", 1)[-1] in classes
            and sorted(classes[ref.rsplit("/", 1)[-1]]["tiers"]) == value["tiers"]
            and sorted(classes[ref.rsplit("/", 1)[-1]]["regions"]) == value["regions"]
            for ref, value in content.items()
        ),
        "providerNameCompared": ".adapter" in cap_text or "allowedProviders" in cap_text,
        "airEnforcementDefault": "observe" if '== "enforce"' in cap_text else "unknown",
    }

    professional = _switch_keys(src["professionalRuntimeSwitches"])
    air = _switch_keys(src["aiRuntimeSwitches"])
    catalogue_text = "".join(_text(path) for path in (root / "src/business-platform/Services").rglob("*.cs"))
    d7 = {
        "professionalRuntimeKeys": professional,
        "aiRuntimeKeys": air,
        "aiRuntimeOnlyKeys": sorted(set(air) - set(professional)),
        "keysMissingFromCatalogue": sorted(key for key in set(professional) | set(air) if f'"{key}"' not in catalogue_text),
    }
    return {"D1": d1, "D2": d2, "D3": d3, "D4": d4, "D5": d5, "D6": d6, "D7": d7}


def _canonical(value: Any) -> Any:
    if isinstance(value, list):
        return sorted((_canonical(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
    if isinstance(value, dict):
        return {key: _canonical(item) for key, item in value.items()}
    return value


def compare(register: dict[str, Any], observed: dict[str, dict[str, Any]]) -> list[str]:
    """Every way the register and the sources disagree; empty when they agree."""
    problems: list[str] = []
    entries = register["discrepancies"]
    if sorted(entries) != sorted(observed):
        problems.append(f"register discrepancies {sorted(entries)} differ from observed {sorted(observed)}")
    for name, entry in sorted(entries.items()):
        if entry.get("status") not in STATUSES:
            problems.append(f"{name}: status {entry.get('status')!r} is not one of {STATUSES}")
        if not str(entry.get("decision", "")).strip():
            problems.append(f"{name}: no recorded decision")
        if name not in observed:
            continue
        expected, actual = entry["expected"], observed[name]
        for field in sorted(set(expected) | set(actual)):
            if _canonical(expected.get(field)) != _canonical(actual.get(field)):
                problems.append(f"{name}.{field}: register {expected.get(field)!r} but sources say {actual.get(field)!r}")
    return problems


def main() -> int:
    register = _json(REGISTER)
    problems = compare(register, observe(ROOT, register))
    for problem in problems:
        print(f"DISAGREEMENT {problem}", file=sys.stderr)
    if not problems:
        reserved = sorted(name for name, entry in register["discrepancies"].items() if entry["status"] == "FOUNDER_RESERVED")
        print(f"admission register agrees with the sources; Founder-reserved: {', '.join(reserved)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
