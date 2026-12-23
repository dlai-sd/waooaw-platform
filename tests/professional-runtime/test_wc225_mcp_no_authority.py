# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §6 (R041)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R041: a tool that exists (here an MCP tool) but is not declared or admitted is refused before the Constitutional Engine and confers no
authority."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import ERig, propose
from wc225_support import FakeDeclarations, FakeExecutor, TOOLS, synthetic_document

from intelligence.discovery import NOT_ADMITTED, discover, eligible_ids
from intelligence.engagement_policy import EmployedEngagementPolicy
from planner_declaration import PlannerDeclaration

MCP_TOOL = "mcp.search.query"
DECLARED = frozenset(tool for tools in TOOLS.values() for tool in tools)


def declaration_with_mcp() -> PlannerDeclaration:
    document: dict[str, Any] = synthetic_document("ALPHA")
    document["capabilities"].append(
        {
            "capabilityId": "ALPHA_SEARCH",
            "skillId": "SEARCH_SKILL",
            "skillVersion": "1.0.0",
            "operation": "SEARCH",
            "actions": ["PROPOSE"],
            "trialSafe": False,
            "requires": [],
        }
    )
    return PlannerDeclaration.from_document(document, FakeDeclarations({**TOOLS, "SEARCH": {MCP_TOOL: True}}))


def test_a_tool_the_professional_did_not_declare_is_refused_by_the_policy() -> None:
    capability = declaration_with_mcp().capabilities["ALPHA_SEARCH"]
    assert capability.tools == (MCP_TOOL,)
    assert EmployedEngagementPolicy(None, declared_tools=DECLARED).capability_reasons(capability) == ["TOOL_NOT_DECLARED"]
    assert EmployedEngagementPolicy(None, declared_tools=DECLARED | {MCP_TOOL}).capability_reasons(capability) == []


def test_the_model_is_not_told_about_it_and_a_proposal_for_it_is_refused_before_anything_runs() -> None:
    executor = FakeExecutor()
    rig = ERig(
        lambda request: propose("ALPHA_SEARCH"),
        declaration=declaration_with_mcp(),
        declared_tools=DECLARED,
        executor=executor,
    )
    result = rig.run()
    assert "ALPHA_SEARCH" not in [item["capabilityId"] for item in rig.generation.requests[0]["eligibleCapabilities"]]
    assert "TOOL_NOT_DECLARED" in result.refused_reasons
    assert "PROPOSE" not in result.actions and result.proposals == [] and executor.calls == 0


def test_a_capability_the_declaration_does_not_hold_is_refused_whatever_tools_exist() -> None:
    executor = FakeExecutor()
    rig = ERig(lambda request: propose("ALPHA_MCP_ANYTHING"), declared_tools=DECLARED | {MCP_TOOL}, executor=executor)
    result = rig.run()
    assert "CAPABILITY_NOT_DECLARED" in result.refused_reasons and "PROPOSE" not in result.actions and executor.calls == 0


def test_a_declared_capability_whose_skill_is_not_admitted_is_not_eligible() -> None:
    results = discover(declaration_with_mcp(), admitted={"ALPHA_SKILL": "1.0.0"})
    by_id = {item.capability_id: item for item in results}
    assert by_id["ALPHA_SEARCH"].reasons == (NOT_ADMITTED,) and "ALPHA_SEARCH" not in eligible_ids(results)
