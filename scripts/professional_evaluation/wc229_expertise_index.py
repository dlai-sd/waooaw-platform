# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.9 (expertise packs, archetypes and business-type appendices: one declarative table, digests derived)
# Constitutional basis: C-059 (Implementation Traceability)
"""Keeps the pack part of the DMA expertise index in step with the authored files.

The table below is the one place that says which archetype or appendix pack exists, which business-type ids it applies to, which skills it travels with, which
sources it cites and which claims it refuses. `--write` merges it into `skill-expertise.v1.json` (existing hand-edited entries are kept; the entries named here
are created or refreshed) and recomputes every file-backed digest; `--check` fails when the committed index differs. It sets no review status beyond
DRAFT_NOT_REVIEWED: authoring never reviews, qualifies, admits or activates anything.

Run (Docker runner): PYTHONPATH=scripts:src/professional-runtime python -m professional_evaluation.wc229_expertise_index [--write|--check]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/professional-runtime"))

from intelligence.skill_expertise import digest_of, section_text  # noqa: E402

CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
INDEX = CONTRACTS / "skill-expertise.v1.json"
LAYERS = CONTRACTS / "prompt-layers"
REVIEW_BY = "2027-06-30"

# The skills a business-type pack travels with: the ones whose work changes with the kind of business.
WORK_SKILLS = [
    "CUSTOMER_PROFILING",
    "LEAD_MANAGEMENT",
    "CONTENT_STRATEGY_AND_CALENDAR",
    "SOCIAL_CONTENT_CREATION_AND_PUBLISHING",
    "OFFER_AND_PRICING_ADVISOR",
    "CAMPAIGN_MANAGER",
    "PAID_MEDIA_MANAGEMENT",
    "REPUTATION_AND_RESPONSE",
    "CUSTOMER_LIFECYCLE",
    "BOOKING_PAYMENT_AND_CATALOGUE",
    "WHATSAPP_BUSINESS_ENGAGEMENT",
    "CONVERSION_OPTIMISATION",
    "REVENUE_ATTRIBUTION",
]
CONVERSATION_SKILLS = [
    "LEAD_MANAGEMENT",
    "WHATSAPP_BUSINESS_ENGAGEMENT",
    "REPUTATION_AND_RESPONSE",
    "BOOKING_PAYMENT_AND_CATALOGUE",
    "CUSTOMER_LIFECYCLE",
]

ARCHETYPES: dict[str, dict[str, Any]] = {
    "ARCH-APPOINTMENT-SERVICES": {
        "file": "expertise_arch_appointment_services.md",
        "types": ["beauty_artist", "dental_clinic", "photographer", "appliance_repair", "pest_control"],
        "sources": ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
    },
    "ARCH-MEMBERSHIP-EDUCATION": {
        "file": "expertise_arch_membership_education.md",
        "types": ["coaching_institute", "yoga_studio", "fitness_chain"],
        "sources": ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
    },
    "ARCH-RETAIL-CRAFT": {
        "file": "expertise_arch_retail_craft.md",
        "types": ["online_retailer", "boutique", "bicycle_shop", "craft_seller"],
        "sources": ["SRC-DMA-RESEARCH", "SRC-ECOM-RULES-2020", "SRC-AUTHORING"],
    },
    "ARCH-FOOD-HOSPITALITY": {
        "file": "expertise_arch_food_hospitality.md",
        "types": ["restaurant", "sweet_shop"],
        "sources": ["SRC-DMA-RESEARCH", "SRC-FSSAI-DISPLAY", "SRC-AUTHORING"],
    },
    "ARCH-HIGH-CONSIDERATION-B2B": {
        "file": "expertise_arch_high_consideration_b2b.md",
        "types": ["manufacturer", "furniture_store", "jewellery", "water_purifier", "real_estate"],
        "sources": ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
    },
    "ARCH-PLATFORM": {
        "file": "expertise_arch_platform.md",
        "types": ["waooaw_platform"],
        "sources": ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
    },
}

# pack id: (file, business type id, regulated, sources, refused phrases). Regulated appendices carry a compliance scope and a review-by date.
APPENDICES: dict[str, tuple[str, str, bool, list[str], list[str]]] = {
    "APX-DENTAL-CLINIC": (
        "expertise_apx_dental_clinic.md",
        "dental_clinic",
        True,
        ["SRC-DCI-ETHICS-2014", "SRC-CCPA-2022", "SRC-DMA-RESEARCH"],
        [
            "before and after",
            "before after",
            "transformation photos",
            "best dentist",
            "number one dentist",
            "no 1 dentist",
            "painless treatment guaranteed",
            "guaranteed painless",
            "100 percent painless",
            "cure guaranteed",
        ],
    ),
    "APX-BEAUTY-ARTIST": ("expertise_apx_beauty_artist.md", "beauty_artist", False, ["SRC-DMA-RESEARCH", "SRC-AUTHORING"], []),
    "APX-RESTAURANT": (
        "expertise_apx_restaurant.md",
        "restaurant",
        True,
        ["SRC-FSSAI-DISPLAY", "SRC-DMA-RESEARCH"],
        ["detox dish", "immunity booster", "guaranteed fresh"],
    ),
    "APX-SWEETS": (
        "expertise_apx_sweets.md",
        "sweet_shop",
        True,
        ["SRC-FSSAI-DISPLAY", "SRC-DMA-RESEARCH"],
        ["immunity booster", "detox sweet"],
    ),
    "APX-REAL-ESTATE": (
        "expertise_apx_real_estate.md",
        "real_estate",
        True,
        ["SRC-RERA-2016", "SRC-CCPA-2022", "SRC-DMA-RESEARCH"],
        ["guaranteed returns", "assured returns", "guaranteed appreciation"],
    ),
    "APX-JEWELLERY": (
        "expertise_apx_jewellery.md",
        "jewellery",
        True,
        ["SRC-BIS-HUID-PIB", "SRC-CCPA-2022", "SRC-DMA-RESEARCH"],
        ["lowest price guaranteed", "guaranteed buyback"],
    ),
    "APX-PEST-CONTROL": (
        "expertise_apx_pest_control.md",
        "pest_control",
        True,
        ["SRC-INSECTICIDES-1968", "SRC-CCPA-2022", "SRC-DMA-RESEARCH"],
        ["100 percent safe", "completely safe", "non toxic", "chemical free", "pests never come back", "100 percent elimination"],
    ),
    "APX-COACHING": (
        "expertise_apx_coaching.md",
        "coaching_institute",
        True,
        ["SRC-CCPA-COACHING-2024", "SRC-CCPA-2022", "SRC-DMA-RESEARCH"],
        ["guaranteed selection", "100 percent selection", "guaranteed rank", "guaranteed success", "guaranteed job"],
    ),
    "APX-PURIFIER": (
        "expertise_apx_purifier.md",
        "water_purifier",
        True,
        ["SRC-CCPA-2022", "SRC-DMA-RESEARCH"],
        ["removes all impurities", "100 percent pure", "removes all germs", "prevents disease"],
    ),
    "APX-MANUFACTURER": ("expertise_apx_manufacturer.md", "manufacturer", False, ["SRC-DMA-RESEARCH", "SRC-AUTHORING"], []),
    "APX-ONLINE-RETAILER": (
        "expertise_apx_online_retailer.md",
        "online_retailer",
        False,
        ["SRC-ECOM-RULES-2020", "SRC-DMA-RESEARCH"],
        [],
    ),
    "APX-WAOOAW-PLATFORM": (
        "expertise_apx_waooaw_platform.md",
        "waooaw_platform",
        False,
        ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
        [],
    ),
    "APX-YOGA": ("expertise_apx_yoga.md", "yoga_studio", False, ["SRC-DMA-RESEARCH", "SRC-AUTHORING"], []),
    "APX-FITNESS-CHAIN": (
        "expertise_apx_fitness_chain.md",
        "fitness_chain",
        False,
        ["SRC-ASCI-CODE", "SRC-DMA-RESEARCH"],
        ["guaranteed weight loss", "guaranteed results"],
    ),
    "APX-PHOTOGRAPHER": ("expertise_apx_photographer.md", "photographer", False, ["SRC-DMA-RESEARCH", "SRC-AUTHORING"], []),
    "APX-BOUTIQUE": ("expertise_apx_boutique.md", "boutique", False, ["SRC-DMA-RESEARCH", "SRC-AUTHORING"], []),
    "APX-FURNITURE": ("expertise_apx_furniture.md", "furniture_store", False, ["SRC-DMA-RESEARCH", "SRC-AUTHORING"], []),
    "APX-APPLIANCE-REPAIR": (
        "expertise_apx_appliance_repair.md",
        "appliance_repair",
        False,
        ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
        [],
    ),
    "APX-BICYCLE": ("expertise_apx_bicycle.md", "bicycle_shop", False, ["SRC-DMA-RESEARCH", "SRC-AUTHORING"], []),
    "APX-CRAFT": ("expertise_apx_craft.md", "craft_seller", False, ["SRC-ECOM-RULES-2020", "SRC-DMA-RESEARCH"], []),
}
SHARED: dict[str, tuple[str, list[str], list[str]]] = {
    "SH-CONVERSATION": (
        "expertise_sh_conversation.md",
        ["SRC-AUTHORING", "SRC-WA-PRICING", "SRC-TRAI-ADVICE"],
        CONVERSATION_SKILLS,
    ),
}
SHARED_SOURCES = {
    "SH-COMPLIANCE-IN": [
        "SRC-CCPA-2022",
        "SRC-ASCI-CODE",
        "SRC-ASCI-INFLUENCER",
        "SRC-DPDP-PIB",
        "SRC-WA-PRICING",
        "SRC-TRAI-ADVICE",
        "SRC-AUTHORING",
    ],
    "SH-STRATEGY": ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
    "SH-CREATIVE": ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
    "SH-MEASURE": ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
    "SH-PRESENCE": ["SRC-DMA-RESEARCH", "SRC-GBP-GUIDELINES", "SRC-AUTHORING"],
    "SH-RETENTION": ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
}
# The six WC-228 entries predate the in-file source statement; their provenance is declared here and their pinned layer files are not touched.
ORIGINAL_SOURCES = {
    "CUSTOMER_PROFILING": ["SRC-DMA-RESEARCH", "SRC-AUTHORING"],
    "LISTINGS_AND_CITATIONS": ["SRC-GBP-GUIDELINES", "SRC-AUTHORING"],
    "WEBSITE_DEVELOPMENT": ["SRC-ECOM-RULES-2020", "SRC-AUTHORING"],
    "PAID_MEDIA_MANAGEMENT": ["SRC-META-ADS", "SRC-CCPA-2022", "SRC-ASCI-CODE", "SRC-AUTHORING"],
    "ACCOUNT_SETUP_AND_HEALTH": ["SRC-GBP-GUIDELINES", "SRC-META-ADS", "SRC-AUTHORING"],
    "LOCAL_LEAD_SOURCES": ["SRC-AUTHORING"],
}


# What owners call each kind of business, as the start of the words they use (matched at the start of a word). A text that matches none, or more than one
# kind, resolves to nothing and so gets no business-type pack: an unclear business is never guessed.
BUSINESS_TYPE_TERMS: dict[str, list[str]] = {
    "beauty_artist": ["salon", "beauty", "makeup", "make up", "hair", "parlour", "parlor", "bridal"],
    "dental_clinic": ["dental", "dentist", "orthodont"],
    "restaurant": ["restaurant", "cafe", "dhaba", "eatery", "cloud kitchen", "food court"],
    "sweet_shop": ["sweet", "mithai", "bakery", "confection"],
    "photographer": ["photograph", "videograph", "photo studio"],
    "yoga_studio": ["yoga"],
    "fitness_chain": ["gym", "fitness"],
    "coaching_institute": ["coaching", "tutor", "tuition", "academy", "classes"],
    "manufacturer": ["manufactur", "factory", "fabricat", "industrial unit"],
    "online_retailer": ["online store", "online shop", "ecommerce", "e commerce", "online retail", "d2c"],
    "boutique": ["boutique", "clothing", "garment", "saree", "apparel", "fashion"],
    "furniture_store": ["furniture", "carpenter", "modular kitchen"],
    "appliance_repair": ["appliance", "repair", "washing machine", "ac service"],
    "pest_control": ["pest", "termite", "fumigation"],
    "jewellery": ["jewel", "gold shop", "ornament"],
    "bicycle_shop": ["bicycle", "cycle shop", "bike shop", "cycles"],
    "water_purifier": ["purifier", "water filter", "ro service"],
    "craft_seller": ["craft", "handmade", "handicraft", "artisan"],
    "real_estate": ["real estate", "realtor", "property dealer", "builder", "developer"],
    "waooaw_platform": ["waooaw"],
}


def _digest(file: str) -> str:
    body = section_text((LAYERS / file).read_text(encoding="utf-8"), "EXPERTISE")
    if body is None:
        raise SystemExit(f"{file}: no EXPERTISE section")
    return digest_of(body)


def _provenance(sources: list[str], basis: str) -> dict[str, Any]:
    return {"basis": basis, "sources": list(sources)}


def _pack(pack_id: str, file: str, **extra: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "packId": pack_id,
        "layer": f"{file.removesuffix('.md')}@1",
        "file": file,
        "section": "EXPERTISE",
        "reviewStatus": "DRAFT_NOT_REVIEWED",
        "sha256": _digest(file),
    }
    entry.update({k: v for k, v in extra.items() if v})
    return entry


def build() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(INDEX.read_text(encoding="utf-8"))
    for skill in document["skills"]:
        if "file" in skill:
            skill["sha256"] = _digest(skill["file"])
        if skill["skillId"] in ORIGINAL_SOURCES:
            skill["provenance"] = _provenance(ORIGINAL_SOURCES[skill["skillId"]], "AUTHORING_AND_CITED_SOURCES")
    packs = {item["packId"]: item for item in document["sharedPacks"]}
    for pack_id, sources in SHARED_SOURCES.items():
        packs[pack_id]["sha256"] = _digest(packs[pack_id]["file"])
        if pack_id != "SH-COMPLIANCE-IN":
            packs[pack_id]["provenance"] = _provenance(sources, "AUTHORING_AND_CITED_SOURCES")
        else:
            packs[pack_id]["provenance"] = _provenance(sources, "SOURCED_PUBLIC_RULES_AND_AUTHORING_JUDGEMENT")
    for pack_id, (file, sources, attach) in SHARED.items():
        packs[pack_id] = _pack(pack_id, file, attachTo=attach, provenance=_provenance(sources, "AUTHORING_AND_CITED_SOURCES"))
    for pack_id, spec in ARCHETYPES.items():
        packs[pack_id] = _pack(
            pack_id,
            spec["file"],
            applicability={"level": "ARCHETYPE", "topic": pack_id, "position": "v1", "businessTypes": spec["types"]},
            attachTo=WORK_SKILLS,
            provenance=_provenance(spec["sources"], "AUTHORING_AND_RESEARCH_HYPOTHESES"),
        )
    for pack_id, (file, business_type, regulated, sources, refused) in APPENDICES.items():
        applicability: dict[str, Any] = {
            "level": "COMPLIANCE" if regulated else "APPENDIX",
            "topic": pack_id,
            "position": "v1",
            "businessTypes": [business_type],
        }
        if regulated:
            applicability.update({"regulated": True, "reviewBy": REVIEW_BY})
        packs[pack_id] = _pack(
            pack_id,
            file,
            applicability=applicability,
            attachTo=WORK_SKILLS,
            provenance=_provenance(
                sources, "SOURCED_REGULATION_SUMMARY_AND_AUTHORING" if regulated else "AUTHORING_AND_RESEARCH_HYPOTHESES"
            ),
            gate={"refusePhrases": refused},
        )
    document["sharedPacks"] = list(packs.values())
    document["businessTypes"] = {key: {"terms": terms} for key, terms in BUSINESS_TYPE_TERMS.items()}
    return document


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    if args.write:
        INDEX.write_text(text, encoding="utf-8")
        print(f"wrote {INDEX.relative_to(ROOT)}")
        return 0
    if INDEX.read_text(encoding="utf-8") != text:
        print("expertise index is stale: run --write", file=sys.stderr)
        return 1
    print("expertise index: current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
