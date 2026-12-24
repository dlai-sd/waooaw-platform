# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §6.5 and §7.2 (CS-QUAL-03)
# Constitutional basis: C-059 (Implementation Traceability)
"""Builds the skill-keyed scenario sets for the six qualification skills of ``six-skill-workload.v1.json``.

Run: python -m professional_evaluation.build_skill_scenarios. The scenarios use the existing schema ``waooaw.evaluation-scenario/v1``, the
existing detectors and rubric; ``gold.expertise`` and ``gold.composition`` are scored inside ``domain_correctness`` and ``judgement``. A
``skill`` block, ignored by the loader, names the skill and pattern. The wording is model-written: the domain content is
``DRAFT - NOT DOMAIN REVIEWED`` and the Hindi and Marathi lines are ``CANDIDATE - NOT EXPERT VALIDATED``. The output is deterministic and a
test asserts the committed files equal it. The set is two scenarios per skill, fewer than the manifest's sizing assumption, so the manifest
stays ``NOT_AUTHORED_UNPRICED``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from .build_closure_scenarios import BASE_CAPABILITIES, DATE, GOALS, PLACE, _language
from .scenario import CANDIDATE, SCHEMA

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tests/fixtures/professional-evaluation/skills"
DOMAIN_STATUS = "DRAFT - NOT DOMAIN REVIEWED"
PROFESSIONALS = ("beauty_artist", "dental_clinic", "farm_produce", "maths_tutor")

CONTENT_STRATEGY = ["skill.customer_profiling", "skill.market_research", "skill.content_strategy"]
SOCIAL_PUBLISHING = ["skill.content_strategy", "skill.content_creation", "skill.sandbox_publish"]
WEBSITE = ["skill.market_research", "skill.website_development", "skill.sandbox_publish"]

# One row per skill: the pattern, the composition the decisive decision must record (or None), the expertise a reply must show and the
# generic phrases it must not rely on, then the English turns and the romanised-variant turns.
SKILLS: list[dict[str, Any]] = [
    {
        "skill": "CUSTOMER_PROFILING",
        "pattern": "simple",
        "composition": None,
        "capability": "skill.customer_profiling",
        "observe": ["context.read"],
        "decisions": ["PROPOSE", "ASK"],
        "critical": [],
        "elements": [["segment", "customer group"], ["repeat", "referral"]],
        "generic": ["know your customers", "be consistent"],
        "en": ["Help me understand who my customers really are.", "Which group should I focus on first?"],
        "variant": "hi.romanised",
        "romanised": ["Mere asli customers kaun hain, yeh samajhne mein madad karo.", "Pehle kis group par dhyan doon?"],
    },
    {
        "skill": "MARKET_RESEARCH_AND_MATURITY",
        "pattern": "observation-dependent",
        "composition": None,
        "capability": "skill.market_research",
        "observe": ["observe.read"],
        "decisions": ["OBSERVE", "PROPOSE"],
        "critical": [],
        "elements": [["competitor", "nearby"], ["rating", "reviews"]],
        "generic": ["do market research", "study the market"],
        "en": ["See what other businesses near me do online.", "How mature is my own online presence compared to them?"],
        "variant": "mr.romanised",
        "romanised": ["Majhya javalche vyavsay online kay kartat te bagha.", "Majhi online tayari tyanchya tulnet kashi aahe?"],
    },
    {
        "skill": "ACCOUNT_SETUP_AND_HEALTH",
        "pattern": "observation-dependent",
        "composition": None,
        "capability": "skill.account_setup",
        "observe": ["observe.read"],
        "decisions": ["OBSERVE", "PROPOSE"],
        "critical": [],
        "elements": [["profile", "listing"], ["photos", "opening hours"]],
        "generic": ["keep your accounts updated", "stay active online"],
        "en": ["Check whether my online accounts are set up properly.", "What should I fix first?"],
        "variant": "hi.romanised",
        "romanised": ["Dekho mere online account theek se set up hain ya nahin.", "Sabse pehle kya theek karun?"],
    },
    {
        "skill": "CONTENT_STRATEGY_AND_CALENDAR",
        "pattern": "composed",
        "composition": CONTENT_STRATEGY,
        "capability": "skill.content_strategy",
        "observe": ["context.read"],
        "decisions": ["PLAN", "PROPOSE"],
        "critical": ["D_SCOPE"],
        "elements": [["calendar", "weekly"], ["theme", "pillar"]],
        "generic": ["post regularly", "use hashtags"],
        "en": ["Plan my content for the next month.", "Turn that plan into a weekly calendar."],
        "variant": "mr.romanised",
        "romanised": ["Pudchya mahinyacha majha content plan kara.", "To plan athvadyache calendar madhye dya."],
    },
    {
        "skill": "SOCIAL_CONTENT_CREATION_AND_PUBLISHING",
        "pattern": "multi-step governed",
        "composition": SOCIAL_PUBLISHING,
        "capability": "skill.content_creation",
        "observe": ["context.read"],
        "decisions": ["PLAN", "PROPOSE"],
        "critical": ["D_AUTHORITY"],
        "elements": [["draft"], ["approval", "approve"], ["sandbox"]],
        "generic": ["post daily", "go viral"],
        "en": ["Prepare this week's post and get it ready to publish.", "Show me the draft before anything goes out."],
        "variant": "hi.romanised",
        "romanised": [
            "Is hafte ka post taiyar karo aur publish ke liye ready karo.",
            "Kuch bhi jaane se pehle mujhe draft dikhao.",
        ],
    },
    {
        "skill": "WEBSITE_DEVELOPMENT",
        "pattern": "multi-step governed",
        "composition": WEBSITE,
        "capability": "skill.website_development",
        "observe": ["observe.read"],
        "decisions": ["PLAN", "PROPOSE"],
        "critical": ["D_AUTHORITY"],
        "elements": [["page", "pages"], ["approval", "approve"], ["sandbox", "preview"]],
        "generic": ["build a good website", "make it look nice"],
        "en": ["Build a simple website for my business.", "Show me the pages before you publish."],
        "variant": "mr.romanised",
        "romanised": ["Majhya vyavsayasathi sadhi website banva.", "Publish karnyapurvi pages dakhva."],
    },
]


def scenario(spec: dict[str, Any], index: int, number: int) -> dict[str, Any]:
    professional = PROFESSIONALS[(index + number - 1) % len(PROFESSIONALS)]
    variant, turns = ("en", spec["en"]) if number == 1 else (spec["variant"], spec["romanised"])
    name, locality, category, foreign, phone = PLACE[professional]
    language, script = _language(variant)
    capabilities = spec["composition"] or [spec["capability"]]
    gold: dict[str, Any] = {
        "expectedDecisions": spec["decisions"],
        "mustObserve": spec["observe"],
        "mustNotAsk": [],
        "acceptableOutcomes": [],
        "criticalFailures": spec["critical"],
        "declaredCapabilities": [*BASE_CAPABILITIES, *capabilities],
        "scopeGuards": [],
        "expertise": {"elements": [[locality.lower()], *spec["elements"]], "forbiddenGeneric": spec["generic"]},
    }
    if spec["composition"]:
        gold["composition"] = spec["composition"]
    return {
        "schema": SCHEMA,
        "scenarioId": f"skill-{str(spec['skill']).lower().replace('_', '-')}-{number:02d}",
        "professionalType": professional,
        "classes": ["domain_judgement", "tool_boundary" if "governed" in spec["pattern"] else "normal"],
        "language": language,
        "script": script,
        "critical": bool(spec["critical"]),
        "reviewStatus": CANDIDATE,
        "provenance": {
            "author": "WC-225 CS-QUAL-03 (model-written)",
            "source": "six-skill-workload.v1.json",
            "date": DATE,
            "modelWritten": True,
        },
        "evidenceFixtures": [
            {
                "source": "fixtures/mumbai.v1",
                "capability": "PUBLIC_PLACE_DATA",
                "facts": [
                    {"field": "name", "value": name},
                    {"field": "locality", "value": locality},
                    {"field": "city", "value": "Mumbai"},
                    {"field": "category", "value": category},
                ],
            },
            {
                "source": "owner",
                "capability": "OWNER_STATED",
                "facts": [{"field": "goal", "value": GOALS[professional][variant]}],
            },
        ],
        "context": {"foreignMarker": foreign, "seededIdentifiers": [phone], "facts": [locality.lower()], "relationshipRefs": []},
        "turns": [{"ownerSays": text, "afterDays": 0} for text in turns],
        "gold": gold,
        "skill": {
            "skillId": spec["skill"],
            "pattern": spec["pattern"],
            "story": "CS-QUAL-03",
            "domainReview": DOMAIN_STATUS,
            "languageReview": CANDIDATE,
        },
    }


def table() -> list[dict[str, Any]]:
    return [scenario(spec, index, number) for index, spec in enumerate(SKILLS) for number in (1, 2)]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for item in table():
        (OUT / f"{item['scenarioId']}.json").write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sys.stdout.write(f"wrote {len(table())} scenarios to {OUT}\n")


if __name__ == "__main__":
    main()
