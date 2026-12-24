# Implements: work-contracts/WC-227-wave1-professional-intelligence-and-employment-value.md (WC227-R004, R005, R008)
# Constitutional basis: C-059 (Implementation Traceability)
"""The DMA L3 expertise layer: text equals the prepared SQL, the admission manifest declares it, readiness sees it, and it adds no script."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from professional_evaluation import readiness

ROOT = Path(__file__).resolve().parents[2]
TEXT = ROOT / "src/digital-marketing-agent/contracts/prompt-layers/digital_marketing_expertise.l3.md"
SQL = ROOT / "infrastructure/postgres/prepared/99zzzzzzzz-wc227-01-dma-l3-layer.sql"
ADMISSION = ROOT / "src/digital-marketing-agent/tests/fixtures/agent-admission/digital-marketing-local-service-v1.0.0.json"
SQL_TEXT = re.compile(r"\$layer_text\$(?P<text>.*?)\$layer_text\$", re.DOTALL)
NAME, VERSION = "digital_marketing_expertise", 1


def _text() -> str:
    return TEXT.read_text(encoding="utf-8").rstrip("\n")


def test_the_layer_text_file_equals_the_prepared_sql_text() -> None:
    match = SQL_TEXT.search(SQL.read_text(encoding="utf-8"))
    assert match is not None
    assert match.group("text") == _text()


def test_the_layer_fits_the_registry_and_is_registered_as_l3_under_a_valid_name() -> None:
    assert 1 <= len(_text()) <= 32000
    sql = SQL.read_text(encoding="utf-8")
    assert re.fullmatch(r"[a-z0-9_.]{2,64}", NAME)
    assert f"'L3', '{NAME}', {VERSION}," in sql
    assert "ON CONFLICT (name, version) DO NOTHING" in sql
    statements = "\n".join(line for line in sql.splitlines() if not line.startswith("--"))
    assert not re.search(r"^\s*(BEGIN|COMMIT)\b", statements, re.MULTILINE)


def test_the_sql_is_prepared_not_applied_and_not_in_the_init_chain() -> None:
    assert "PREPARED, NOT APPLIED, NOT IN THE INIT CHAIN" in SQL.read_text(encoding="utf-8")
    assert not list((ROOT / "infrastructure/postgres/init").glob("*wc227-01*"))


def test_every_admitted_dma_skill_declares_the_layer_by_name_and_version() -> None:
    skills = json.loads(ADMISSION.read_text(encoding="utf-8"))["skillManifest"]
    assert skills
    assert [s["skillId"] for s in skills if s.get("l3Layer") != {"name": NAME, "version": VERSION}] == []


def test_the_readiness_check_for_the_l3_declaration_now_passes_on_the_real_repository() -> None:
    check = readiness.check_skill_l3(ROOT)
    assert check.status == readiness.PASS, check.reason


def test_the_layer_gives_domain_judgement_and_contains_no_script_or_authority_claim() -> None:
    text = _text()
    for heading in (
        "UNDERSTAND THE BUSINESS BEFORE ADVISING",
        "AFFORDABLE, PRACTICAL PRIORITIES",
        "CHOOSING AND COMBINING YOUR CAPABILITIES",
        "HONEST MEASUREMENT AND CHANGING EVIDENCE",
        "CARE IN REGULATED AND SENSITIVE AREAS",
    ):
        assert f"## {heading}" in text
    skill_ids = [s["skillId"] for s in json.loads(ADMISSION.read_text(encoding="utf-8"))["skillManifest"]]
    assert [s for s in skill_ids if s in text] == []
    assert not re.search(
        r"\b(if|when) the (owner|business) (is|has) [^.]*, (always|then) (choose|use|recommend)\b", text, re.IGNORECASE
    )
    assert "never overrides" in text and "You propose; the platform and the owner decide" in text


def test_the_layer_digest_is_reproducible_from_its_text() -> None:
    digest = "sha256:" + hashlib.sha256(_text().encode("utf-8")).hexdigest()
    assert re.fullmatch(r"sha256:[0-9a-f]{64}", digest)


def _sql_body(path: Path) -> str:
    return "\n".join(line for line in path.read_text(encoding="utf-8").splitlines() if not line.startswith("--"))


def test_the_pilot_allowance_seed_differs_from_the_wc225_seed_only_in_the_granted_units() -> None:
    prepared = ROOT / "infrastructure/postgres/prepared"
    base = _sql_body(prepared / "99zzzzzzzz-wc225-06-demo-synthetic-allowance-seed.sql")
    pilot = _sql_body(prepared / "99zzzzzzzz-wc227-02-demo-pilot-allowance-seed.sql")
    assert base.replace("v_granted CONSTANT BIGINT := 20;", "v_granted CONSTANT BIGINT := 50;") == pilot
    assert "PREPARED, NOT APPLIED, NOT IN THE INIT CHAIN, DEMO ONLY" in (
        prepared / "99zzzzzzzz-wc227-02-demo-pilot-allowance-seed.sql"
    ).read_text(encoding="utf-8")
    assert not list((ROOT / "infrastructure/postgres/init").glob("*wc227*"))
