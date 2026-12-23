"""Trading expertise declaration: data only, paper only, no order path."""

# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §4 SD-14
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

from typing import Any

DECISION_SPACE_REF = "architecture/reference/agents/trading-agent.md#414-skill-runtime-configuration-standard"

# Declaration only: nothing here places, routes or sizes an order. TRADE_PROPOSAL stays PAPER_ONLY in a trial.
DECLARATION: dict[str, Any] = {
    "professionalTypeId": "TRADING_FO_CRYPTO",
    "executionModel": "APPROVAL_GATE",
    "decisionSpaceRef": DECISION_SPACE_REF,
    "proposalKinds": {"TRADE_PROPOSAL": "PAPER_ONLY"},
    "orderPath": None,
    "skills": [
        {
            "skillId": "MARKET_SIGNAL_ANALYSIS",
            "skillVersion": "1.8.0",
            "description": (
                "Reads a market event the platform provides and writes a trade idea as a proposal for the owner to "
                "review. In a trial the proposal is paper only: it is never sent to a market."
            ),
            "whenToUse": "the owner asks what a market event may mean, or wants a trade idea to review on paper.",
        }
    ],
    "experience": {
        "status": "STUB",
        "languages": [{"code": "en", "scripts": ["native"]}],
        "regulatedConstraints": [
            {
                "constraintId": "TRADING_NO_RETURN_PROMISE",
                "text": "UNVERIFIED - NOT DOMAIN REVIEWED: never promise or imply a return on a trade.",
                "status": "UNVERIFIED",
            },
            {
                "constraintId": "TRADING_LICENSED_ADVICE_BOUNDARY",
                "text": (
                    "UNVERIFIED - NOT DOMAIN REVIEWED: what counts as regulated investment advice has not been "
                    "checked against any rule; treat every idea as information for the owner, not as advice."
                ),
                "status": "UNVERIFIED",
            },
        ],
    },
}


def declaration() -> dict[str, Any]:
    """Return a copy of the Trading declaration so a caller cannot change the shared one."""
    return {key: (value.copy() if isinstance(value, (dict, list)) else value) for key, value in DECLARATION.items()}
