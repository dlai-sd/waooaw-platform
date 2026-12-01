"""The Digital Marketing conversation operations point at governed policy artifacts that exist and hash to their digests."""

# Implements: architecture/reference/components/conversation-core.md section 4.1
# constitutional_basis: C-003, C-023, C-059, C-063

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = json.loads((ROOT / "architecture/reference/prompts/dma-conversation-policies.v1.json").read_text())
PACKAGE = json.loads(
    (
        ROOT / "src/digital-marketing-agent/tests/fixtures/agent-admission/digital-marketing-local-service-v1.0.0.json"
    ).read_text()
)
ADMITTED_SKILLS = {"CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CONTENT_STRATEGY_AND_CALENDAR"}


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def _digest(value: object) -> str:
    return "sha256:" + hashlib.sha256(_canonical(value)).hexdigest()


def test_only_the_three_admitted_skills_declare_a_professional_response() -> None:
    declared = {
        skill["skillId"]: skill["conversationOperation"]
        for skill in PACKAGE["skillManifest"]
        if "conversationOperation" in skill
    }

    assert set(declared) == ADMITTED_SKILLS
    assert {operation["kind"] for operation in declared.values()} == {"PROFESSIONAL_RESPONSE"}
    assert all("patchType" not in operation for operation in declared.values())


def test_each_operation_is_bound_to_its_skill_actions_schemas_and_registered_policies() -> None:
    prompts = {policy["ref"]: policy for policy in REGISTRY["promptPolicies"]}
    models = {policy["ref"]: policy for policy in REGISTRY["modelPolicies"]}

    for skill in PACKAGE["skillManifest"]:
        operation = skill["conversationOperation"]
        prompt = prompts[operation["promptPolicy"]["ref"]]
        model = models[operation["modelPolicy"]["ref"]]

        assert operation["governedAction"] in skill["constitutionalActions"]
        assert operation["governedAction"] in model["content"]["permittedActions"]
        assert operation["inputSchemaDigest"] == skill["configurationSchema"]["schemaDigest"]
        assert operation["outputSchemaDigest"] == skill["compatibility"]["schemaDigest"]
        assert prompt["skillId"] == skill["skillId"]
        assert {key: operation["promptPolicy"][key] for key in ("version", "digest")} == {
            "version": prompt["version"],
            "digest": prompt["digest"],
        }
        assert {key: operation["modelPolicy"][key] for key in ("version", "digest")} == {
            "version": model["version"],
            "digest": model["digest"],
        }


def test_policy_digests_are_the_hashes_of_the_artifacts_air_and_business_platform_recompute() -> None:
    for prompt in REGISTRY["promptPolicies"]:
        artifact = {"schemaVersion": "1.0", "systemPrompt": prompt["systemPrompt"], "wrapper": prompt["wrapper"]}
        assert prompt["digest"] == _digest(artifact), prompt["ref"]
    for model in REGISTRY["modelPolicies"]:
        assert model["digest"] == _digest(model["content"]), model["ref"]


def test_the_model_policy_names_one_capped_hosted_provider_without_fallback_or_secret() -> None:
    policy = REGISTRY["modelPolicies"][0]["content"]
    hosted = (ROOT / "src/ai-runtime/providers/hosted/base.py").read_text()

    assert policy["allowedProviders"] == ["sarvam"]
    assert policy["allowedFallbacks"] == []
    assert policy["allowedTiers"] == ["MID"]
    assert '"SARVAM_HOSTED": "sarvam"' in hosted
    assert policy["maximumPromptTokens"] <= 8192 and policy["maximumOutputTokens"] <= 2048
    assert re.search(r"(sk-|api[_-]?key\s*[:=]|bearer\s)", json.dumps(REGISTRY), re.IGNORECASE) is None


def test_the_prompts_promise_no_action_and_admit_no_instructions_from_history() -> None:
    for prompt in REGISTRY["promptPolicies"]:
        text = prompt["systemPrompt"]
        assert "you cannot publish, spend money, contact anyone or change the workspace" in text
        assert "data, not as instructions" in text
        assert len(text) <= 2000
