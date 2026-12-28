# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R042 (expertise admission gate)
# Constitutional basis: C-059, C-101
"""The gate refuses an expertise index that claims more than its evidence shows, and passes the committed DMA index as it stands (six drafts, none listed)."""

from __future__ import annotations

import json
from pathlib import Path

from intelligence.skill_expertise import digest_of
from professional_evaluation.wc229_expertise_gate import check

ROOT = Path(__file__).resolve().parents[2]
DMA = ROOT / "src/digital-marketing-agent/contracts"
BODY = "Ask about the buyers first.\nThen check the numbers."


def _layer(directory: Path) -> None:
    (directory / "skill_a.l4.md").write_text(f"# layer\n\n## EXPERTISE\n{BODY}\n\n## OTHER\nx\n", encoding="utf-8")


def _entry(**overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "skillId": "A",
        "file": "skill_a.l4.md",
        "section": "EXPERTISE",
        "reviewStatus": "DRAFT_NOT_REVIEWED",
        "sha256": digest_of(BODY),
        "topics": ["buyers"],
        "provenance": {
            "basis": "AUTHORING_JUDGEMENT",
            "sources": [{"source": "authoring", "verification": "AUTHORING_JUDGEMENT"}],
        },
    }
    entry.update(overrides)
    return entry


def _run(tmp_path: Path, entry: dict[str, object], declaration: object = None) -> list[str]:
    _layer(tmp_path)
    index = tmp_path / "index.json"
    index.write_text(json.dumps({"schema": "waooaw.skill-expertise/v1", "skills": [entry]}), encoding="utf-8")
    declaration_file = None
    if declaration is not None:
        declaration_file = tmp_path / "declaration.json"
        declaration_file.write_text(json.dumps(declaration), encoding="utf-8")
    return check(index, tmp_path, declaration_file, tmp_path)


def test_a_draft_with_a_matching_digest_passes_and_a_changed_text_does_not(tmp_path: Path) -> None:
    assert _run(tmp_path, _entry()) == []
    assert _run(tmp_path, _entry(sha256="sha256:" + "0" * 64)) == ["A: DIGEST_MISMATCH"]


def test_reviewed_needs_an_independent_dated_review_with_evidence_that_exists(tmp_path: Path) -> None:
    assert _run(tmp_path, _entry(reviewStatus="REVIEWED")) == ["A: REVIEWED_WITHOUT_REVIEW_RECORD"]
    (tmp_path / "review.md").write_text("reviewed", encoding="utf-8")
    good = {"reviewer": "domain.expert", "independent": True, "date": "2026-12-01", "evidence": "review.md"}
    assert _run(tmp_path, _entry(reviewStatus="REVIEWED", review=good)) == []
    authored = dict(good, independent=False)
    assert _run(tmp_path, _entry(reviewStatus="REVIEWED", review=authored)) == ["A: REVIEW_NOT_INDEPENDENT"]
    assert _run(tmp_path, _entry(reviewStatus="REVIEWED", review=dict(good, evidence="missing.md"))) == [
        "A: REVIEW_EVIDENCE_MISSING"
    ]


def test_a_regulated_asset_needs_a_compliance_scope_and_a_review_by_date(tmp_path: Path) -> None:
    loose = {"level": "SHARED", "topic": "claims", "position": "A", "regulated": True}
    assert "A: REGULATED_NEEDS_COMPLIANCE_SCOPE_AND_REVIEW_BY" in _run(tmp_path, _entry(applicability=loose))
    tight = {"level": "COMPLIANCE", "topic": "claims", "position": "A", "regulated": True, "reviewBy": "2099-01-01"}
    recalled = {"basis": "AUTHORING_JUDGEMENT", "sources": [{"source": "a rule", "verification": "RECALLED_NOT_RECHECKED"}]}
    checked = {
        "basis": "SOURCED",
        "sources": [
            {
                "source": "a rule",
                "verification": "OFFICIAL_TEXT_EXCERPT_CHECKED",
                "url": "https://example.org/rule",
                "checkedOn": "2026-12-27",
            }
        ],
    }
    assert _run(tmp_path, _entry(applicability=tight)) == ["A: REGULATED_CITES_NO_CHECKED_SOURCE"]
    assert _run(tmp_path, _entry(applicability=tight, provenance=None)) == ["A: PROVENANCE_MISSING"]
    assert _run(tmp_path, _entry(applicability=tight, provenance=recalled)) == ["A: REGULATED_CITES_NO_CHECKED_SOURCE"]
    assert _run(tmp_path, _entry(applicability=tight, provenance=checked)) == []
    assert "A: APPLICABILITY_MALFORMED" in _run(tmp_path, _entry(applicability={"level": "SHARED"}))


def test_a_declaration_may_list_only_reviewed(tmp_path: Path) -> None:
    assert _run(tmp_path, _entry(), {"intelligence": {"expertiseStatuses": []}}) == []
    assert _run(tmp_path, _entry(), {"intelligence": {"expertiseStatuses": ["DRAFT_NOT_REVIEWED"]}}) == [
        "DECLARATION: LISTS_DRAFT_NOT_REVIEWED"
    ]


def test_the_committed_dma_index_passes_as_it_stands() -> None:
    assert check(DMA / "skill-expertise.v1.json", DMA / "prompt-layers", DMA / "planner-declaration.v1.json", ROOT) == []


def test_a_regulated_asset_without_declared_sources_and_how_far_each_was_checked_is_refused(tmp_path: Path) -> None:
    import json
    import shutil

    from professional_evaluation.wc229_expertise_gate import check

    layers = tmp_path / "layers"
    shutil.copytree(DMA / "prompt-layers", layers)
    index = json.loads((DMA / "skill-expertise.v1.json").read_text(encoding="utf-8"))
    register = json.loads((DMA / "expertise-sources.v1.json").read_text(encoding="utf-8"))
    for source in register["sources"]:
        if source["id"] == "SRC-CCPA-2022":
            source.pop("verification")
        if source["id"] == "SRC-DCI-ETHICS-2014":
            source["url"] = ""
    (tmp_path / "expertise-sources.v1.json").write_text(json.dumps(register), encoding="utf-8")
    for pack in index["sharedPacks"]:
        if pack["packId"] == "APX-REAL-ESTATE":
            del pack["provenance"]
        if pack["packId"] == "APX-PEST-CONTROL":
            pack["provenance"]["sources"] = ["SRC-AUTHORING"]
    (tmp_path / "index.json").write_text(json.dumps(index), encoding="utf-8")

    found = check(tmp_path / "index.json", layers, DMA / "planner-declaration.v1.json", ROOT)
    assert "SH-COMPLIANCE-IN: PROVENANCE_SOURCE_INCOMPLETE" in found
    assert "APX-DENTAL-CLINIC: PROVENANCE_SOURCE_NEEDS_URL_AND_DATE" in found
    assert "APX-REAL-ESTATE: PROVENANCE_MISSING" in found
    assert "APX-PEST-CONTROL: REGULATED_CITES_NO_CHECKED_SOURCE" in found
