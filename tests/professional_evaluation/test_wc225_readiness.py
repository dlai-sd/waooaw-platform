# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-01), §8 and §10
# Constitutional basis: C-059 (Implementation Traceability)
"""Every readiness check has a PASS, a FAIL and a NOT_ATTESTED path; a live run is refused on any non-PASS; no value is echoed."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from professional_evaluation import readiness
from professional_evaluation.budget import OPENING_KIND, OPENING_NOTE

REASONER = "# professional_reasoner@1 synthetic text"
GUARD = "# professional_guard@1 synthetic text"
TERRAFORM = """
employed_adapter_gateway_enabled = optional(bool, false)
employed_adapters = optional(list(object({
  name = string
  baseUrl = string
})), [])
offering_usage_estimate_enabled = optional(bool, false)
"""
LAYER_SQL = (
    "INSERT INTO t SELECT 'L4', 'professional_reasoner', 1, body.text FROM (SELECT $layer_text${reasoner}$layer_text$::text AS text) AS body;\n"
    "INSERT INTO t SELECT 'L4', 'professional_guard', 1, body.text FROM (SELECT $layer_text${guard}$layer_text$::text AS text) AS body;\n"
)


def _write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _build(root: Path) -> None:
    _write(root, f"{readiness.LAYER_DIR}/professional_reasoner.l4.md", REASONER + "\n")
    _write(root, f"{readiness.LAYER_DIR}/professional_guard.l4.md", GUARD + "\n")
    _write(root, readiness.LAYERS_SQL, LAYER_SQL.format(reasoner=REASONER, guard=GUARD))
    _write(root, readiness.CATALOGUE_SQL, "-- unit professional_reasoning_turn PENDING_FOUNDER_AUTH\n")
    _write(root, readiness.SEED_SQL, "-- unit professional_reasoning_turn\n")
    _write(root, readiness.SETTINGS_TF, TERRAFORM)
    settings = {
        "feature_settings": {
            "employed_adapter_gateway_enabled": False,
            "employed_adapters": [],
            "offering_usage_estimate_enabled": False,
        }
    }
    _write(root, readiness.DEMO_SETTINGS, json.dumps(settings))
    _write(root, "src/pro/contracts/compatibility-tuple.v1.json", json.dumps({"manifestVersion": "1.4.0"}))
    _write(root, "src/pro/contracts/employment-interface-manifest.v1.json", json.dumps({"manifestVersion": "1.4.0"}))
    admission = {"skillManifest": [{"skillId": "S", "l3Layer": {"name": "domain_x", "version": 1}}]}
    _write(root, "tests/fixtures/agent-admission/one.json", json.dumps(admission))
    opening = {"kind": OPENING_KIND, "note": OPENING_NOTE, "date": "2026-12-24", "costPaise": 0}
    _write(root, readiness.LEDGER, json.dumps({"openingBalance": 0, "entries": [opening]}))


BINDING = {"candidateSha": "a" * 40, "snapshotDigest": "b" * 64, "bindingDigest": "c" * 64}


def _status() -> dict[str, Any]:
    return {
        "attestedBy": "synthetic attester",
        "attestedAt": "2026-12-24T00:00:00Z",
        **BINDING,
        "layers": [
            {
                "name": "professional_reasoner",
                "version": 1,
                "status": "PUBLISHED",
                "textDigest": readiness.layer_digest(REASONER),
            },
            {"name": "professional_guard", "version": 1, "status": "PUBLISHED", "textDigest": readiness.layer_digest(GUARD)},
        ],
        "catalogue": {"threadId": readiness.UNIT, "status": "ACTIVE"},
        "allocations": [{"componentId": readiness.UNIT, "fenced": False, "grantedUnits": 20}],
        "providers": [
            {"provider": "provider-one", "model": "m1", "ratesConfigured": True, "credentialResolvable": True},
            {"provider": "provider-two", "model": "m2", "ratesConfigured": True, "credentialResolvable": True},
        ],
        "switches": {name: False for name in readiness.OFF_SWITCHES},
    }


@pytest.fixture
def root(tmp_path: Path) -> Path:
    _build(tmp_path)
    return tmp_path


def _by_name(
    root: Path, status: dict[str, Any] | None = None, binding: dict[str, str] | None = BINDING
) -> dict[str, readiness.Check]:
    return {check.name: check for check in readiness.evaluate(root, status, binding)}


def test_a_fully_ready_synthetic_configuration_is_allowed_to_run_live(root: Path) -> None:
    results = readiness.evaluate(root, _status(), BINDING)
    assert [c for c in results if c.status != readiness.PASS] == []
    assert readiness.live_run_allowed(results)
    readiness.assert_live_run_allowed(results)


@pytest.mark.parametrize(
    ("label", "break_it", "blocked"),
    [
        (
            "balance pending",
            lambda r, s: _write(
                r, readiness.LEDGER, json.dumps({"openingBalance": "PENDING_FOUNDER_CONFIRMATION", "entries": []})
            ),
            "spend_ledger_opening_balance_confirmed=FAIL",
        ),
        (
            "no l3 layer",
            lambda r, s: _write(r, "tests/fixtures/agent-admission/one.json", json.dumps({"skillManifest": [{}]})),
            "skill_manifest_declares_l3_layer=FAIL",
        ),
        ("provider two missing", lambda r, s: s["providers"].pop(), "second_provider_profile_declared_in_repository=FAIL"),
        (
            "providers identical",
            lambda r, s: s["providers"][1].update(provider="Provider-One"),
            "second_provider_profile_declared_in_repository=FAIL",
        ),
        (
            "credential absent",
            lambda r, s: s["providers"][1].update(credentialResolvable=False),
            "second_provider_profile_declared_in_repository=FAIL",
        ),
        (
            "profile incomplete",
            lambda r, s: s["providers"][1].update(model=""),
            "second_provider_profile_declared_in_repository=FAIL",
        ),
        (
            "secret-like value",
            lambda r, s: s["providers"][1].update(model="sk-" + "y" * 12),
            "second_provider_profile_declared_in_repository=FAIL",
        ),
        ("candidate differs", lambda r, s: s.update(candidateSha="d" * 40), "status_bound_to_evaluated_configuration=FAIL"),
        ("snapshot differs", lambda r, s: s.update(snapshotDigest="d" * 64), "status_bound_to_evaluated_configuration=FAIL"),
        ("binding differs", lambda r, s: s.update(bindingDigest="d" * 64), "status_bound_to_evaluated_configuration=FAIL"),
        ("binding absent", lambda r, s: s.pop("bindingDigest"), "status_bound_to_evaluated_configuration=FAIL"),
    ],
)
def test_the_ready_configuration_is_refused_under_each_single_missing_or_incorrect_item(
    root: Path, label: str, break_it: Callable[[Path, dict[str, Any]], None], blocked: str
) -> None:
    status = _status()
    break_it(root, status)
    results = readiness.evaluate(root, status, BINDING)
    assert not readiness.live_run_allowed(results), label
    with pytest.raises(readiness.LiveRunRefusedError, match=blocked):
        readiness.assert_live_run_allowed(results)


def test_a_layer_digest_that_is_not_the_evaluated_layer_fails_the_binding(root: Path) -> None:
    status = _status()
    status["layers"][0]["textDigest"] = "sha256:0"
    check = _by_name(root, status)["status_bound_to_evaluated_configuration"]
    assert check.status == readiness.FAIL and "professional_reasoner@1" in check.reason


def test_without_the_evaluated_configuration_the_binding_is_not_attested(root: Path) -> None:
    check = _by_name(root, _status(), None)["status_bound_to_evaluated_configuration"]
    assert check.status == readiness.NOT_ATTESTED and "candidateSha" in check.reason


def test_the_cli_binding_options_reach_the_check(root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    file = tmp_path / "status.json"
    file.write_text(json.dumps(_status()), encoding="utf-8")
    args = ["--status", str(file), "--candidate", BINDING["candidateSha"], "--snapshot-digest", BINDING["snapshotDigest"]]
    assert readiness.main([*args, "--binding-digest", BINDING["bindingDigest"], "--json"], root) == 0
    assert json.loads(capsys.readouterr().out)["liveRunAllowed"] is True
    assert readiness.main([*args, "--binding-digest", "e" * 64, "--json"], root) == 1


def test_no_status_leaves_every_demo_check_not_attested_and_never_passes(root: Path) -> None:
    results = readiness.evaluate(root, None)
    demo = [c for c in results if c.name in readiness.DEMO_NAMES]
    assert len(demo) == len(readiness.DEMO_NAMES) and {c.status for c in demo} == {readiness.NOT_ATTESTED}
    assert not readiness.live_run_allowed(results)
    with pytest.raises(readiness.LiveRunRefusedError, match="demo_catalogue_row_active=NOT_ATTESTED"):
        readiness.assert_live_run_allowed(results)


def test_a_status_without_an_attester_is_not_attested(root: Path) -> None:
    status = _status()
    del status["attestedBy"]
    assert {c.status for c in readiness.evaluate(root, status) if c.name in readiness.DEMO_NAMES} == {readiness.NOT_ATTESTED}


def test_an_empty_repository_never_passes_anything_even_with_a_good_status(tmp_path: Path) -> None:
    checks = readiness.evaluate(tmp_path, _status())
    repository = [c for c in checks if c.source == "REPOSITORY"]
    assert all(c.status in (readiness.FAIL, readiness.NOT_ATTESTED) for c in repository)
    assert next(c for c in checks if c.name == "demo_layers_published_with_matching_digests").status == readiness.FAIL
    assert not readiness.live_run_allowed(checks)


def _drop(relative: str) -> Callable[[Path], None]:
    return lambda root: (root / relative).unlink()


def _rewrite(relative: str, text: str) -> Callable[[Path], None]:
    return lambda root: _write(root, relative, text)


@pytest.mark.parametrize(
    ("check", "break_it", "reason"),
    [
        (
            "layer_text_files_equal_prepared_sql",
            _rewrite(f"{readiness.LAYER_DIR}/professional_guard.l4.md", "changed"),
            "professional_guard",
        ),
        ("layer_text_files_equal_prepared_sql", _drop(f"{readiness.LAYER_DIR}/professional_reasoner.l4.md"), "absent"),
        ("layer_text_files_equal_prepared_sql", _drop(readiness.LAYERS_SQL), "no layer text"),
        ("catalogue_and_seed_sql_present", _drop(readiness.SEED_SQL), readiness.SEED_SQL),
        ("catalogue_and_seed_sql_present", _rewrite(readiness.CATALOGUE_SQL, "-- nothing"), "PENDING_FOUNDER_AUTH"),
        ("employed_settings_exist_and_default_off", _rewrite(readiness.SETTINGS_TF, "# none"), "Terraform"),
        (
            "employed_settings_exist_and_default_off",
            _rewrite(readiness.DEMO_SETTINGS, json.dumps({"feature_settings": {"employed_adapter_gateway_enabled": True}})),
            "employed_adapter_gateway_enabled is not set to false",
        ),
        (
            "manifest_tuple_and_manifest_at_1_4_0",
            _rewrite("src/pro/contracts/compatibility-tuple.v1.json", json.dumps({"manifestVersion": "1.3.0"})),
            "1.3.0",
        ),
        (
            "manifest_tuple_and_manifest_at_1_4_0",
            _drop("src/pro/contracts/employment-interface-manifest.v1.json"),
            "no employment",
        ),
        (
            "skill_manifest_declares_l3_layer",
            _rewrite("tests/fixtures/agent-admission/one.json", json.dumps({"skillManifest": [{}]})),
            "none of 1",
        ),
        ("skill_manifest_declares_l3_layer", _drop("tests/fixtures/agent-admission/one.json"), "no admitted"),
        (
            "spend_ledger_opening_balance_confirmed",
            _rewrite(readiness.LEDGER, json.dumps({"openingBalance": "PENDING_FOUNDER_CONFIRMATION", "entries": []})),
            "outstanding",
        ),
        (
            "spend_ledger_opening_balance_confirmed",
            _rewrite(readiness.LEDGER, json.dumps({"openingBalance": 0, "entries": []})),
            "no dated first entry",
        ),
        ("spend_ledger_opening_balance_confirmed", _drop(readiness.LEDGER), "absent or malformed"),
    ],
)
def test_each_repository_check_fails_with_its_exact_reason(
    root: Path, check: str, break_it: Callable[[Path], None], reason: str
) -> None:
    assert _by_name(root)[check].status == readiness.PASS
    break_it(root)
    result = _by_name(root)[check]
    assert result.status == readiness.FAIL and reason in result.reason


def test_the_second_provider_is_not_attested_without_a_status_and_is_not_a_repository_fact(root: Path) -> None:
    check = _by_name(root)["second_provider_profile_declared_in_repository"]
    assert check.status == readiness.NOT_ATTESTED and "FD-C" in check.reason and check.source == "ATTESTED"


def _mutate(path: str, value: Any) -> Callable[[dict[str, Any]], None]:
    def apply(status: dict[str, Any]) -> None:
        if value is None:
            del status[path]
        else:
            status[path] = value

    return apply


@pytest.mark.parametrize(
    ("check", "section", "bad", "outcome", "reason"),
    [
        ("demo_layers_published_with_matching_digests", "layers", None, readiness.NOT_ATTESTED, "does not report"),
        ("demo_layers_published_with_matching_digests", "layers", [], readiness.FAIL, "is not reported"),
        (
            "demo_layers_published_with_matching_digests",
            "layers",
            [{"name": "professional_reasoner", "version": 1, "status": "PUBLISHED", "textDigest": "sha256:0"}],
            readiness.FAIL,
            "differs from the file",
        ),
        ("demo_catalogue_row_active", "catalogue", None, readiness.NOT_ATTESTED, "does not report"),
        (
            "demo_catalogue_row_active",
            "catalogue",
            {"threadId": readiness.UNIT, "status": "PENDING_FOUNDER_AUTH"},
            readiness.FAIL,
            "not ACTIVE",
        ),
        ("demo_allocation_unfenced_with_units", "allocations", None, readiness.NOT_ATTESTED, "does not report"),
        (
            "demo_allocation_unfenced_with_units",
            "allocations",
            [{"componentId": readiness.UNIT, "fenced": True, "grantedUnits": 20}],
            readiness.FAIL,
            "no unfenced",
        ),
        (
            "demo_allocation_unfenced_with_units",
            "allocations",
            [{"componentId": readiness.UNIT, "fenced": False, "grantedUnits": 0}],
            readiness.FAIL,
            "no unfenced",
        ),
        ("demo_two_provider_profiles_and_credentials_resolvable", "providers", None, readiness.NOT_ATTESTED, "does not report"),
        (
            "demo_two_provider_profiles_and_credentials_resolvable",
            "providers",
            [{"provider": "p", "model": "m", "ratesConfigured": True, "credentialResolvable": False}],
            readiness.FAIL,
            "two are needed",
        ),
        ("demo_switches_off", "switches", None, readiness.NOT_ATTESTED, "does not report"),
        (
            "demo_switches_off",
            "switches",
            {"trial_model_pass_enabled": False},
            readiness.NOT_ATTESTED,
            "employed_adapter_gateway_enabled",
        ),
        ("demo_switches_off", "switches", {name: True for name in readiness.OFF_SWITCHES}, readiness.FAIL, "not off"),
    ],
)
def test_each_attested_check_has_a_not_attested_and_a_fail_path(
    root: Path, check: str, section: str, bad: Any, outcome: str, reason: str
) -> None:
    assert _by_name(root, _status())[check].status == readiness.PASS
    status = _status()
    _mutate(section, bad)(status)
    result = _by_name(root, status)[check]
    assert result.status == outcome and reason in result.reason


def test_two_profiles_of_one_provider_are_not_two_providers(root: Path) -> None:
    status = _status()
    status["providers"][1]["provider"] = "provider-one"
    assert _by_name(root, status)["demo_two_provider_profiles_and_credentials_resolvable"].status == readiness.FAIL
    assert _by_name(root, status)["second_provider_profile_declared_in_repository"].status == readiness.FAIL


def test_a_credential_value_in_the_status_fails_and_is_never_printed(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    value = "".join(["sk", "-", "x" * 12])
    status = _status()
    status["providers"][0]["apiKey"] = value
    status["providers"][1]["credentialRef"] = value
    file = root / "status.json"
    file.write_text(json.dumps(status), encoding="utf-8")
    assert _by_name(root, status)["status_carries_no_secret_values"].status == readiness.FAIL
    assert readiness.main(["--status", str(file), "--json"], root) == 1
    assert value not in capsys.readouterr().out


def test_the_live_run_is_refused_on_any_single_non_pass_and_the_cli_exit_code_says_so(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    results = readiness.evaluate(root, None)
    with pytest.raises(readiness.LiveRunRefusedError, match="second_provider_profile_declared_in_repository=NOT_ATTESTED"):
        readiness.assert_live_run_allowed(results)
    with pytest.raises(readiness.LiveRunRefusedError, match="no readiness checks"):
        readiness.assert_live_run_allowed([])
    only_passes = [readiness.Check("x", readiness.PASS, "ok", "REPOSITORY")]
    readiness.assert_live_run_allowed(only_passes)
    assert readiness.main([], root) == 1
    assert "live run REFUSED" in capsys.readouterr().out


def test_the_cli_reports_json_and_rejects_an_unreadable_status(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert readiness.main(["--json"], root) == 1
    body = json.loads(capsys.readouterr().out)
    assert body["liveRunAllowed"] is False and body["counts"]["PASS"] >= 5 and len(body["checks"]) == 15
    bad = root / "bad.json"
    bad.write_text("not json", encoding="utf-8")
    assert readiness.main(["--status", str(bad)], root) == 2
    assert readiness.main(["--status", str(root / "missing.json")], root) == 2


def _one_provider(status: dict[str, Any]) -> dict[str, Any]:
    status["providers"] = status["providers"][:1]
    return status


def test_a_single_provider_run_does_not_need_a_second_provider(root: Path) -> None:
    status = _one_provider(_status())
    single = readiness.evaluate(root, status, BINDING, "single")
    assert readiness.live_run_allowed(single)
    assert readiness.SECOND_PROVIDER not in {c.name for c in single}
    assert "demo_two_provider_profiles_and_credentials_resolvable" not in {c.name for c in single}
    assert not readiness.live_run_allowed(readiness.evaluate(root, status, BINDING))
    assert readiness.parity_claim_allowed(status) is False
    assert readiness.parity_claim_allowed(_status()) is True
    assert readiness.parity_claim_allowed(None) is False


@pytest.mark.parametrize(
    ("label", "break_it"),
    [
        ("no provider", lambda s: s.update(providers=[])),
        ("credential absent", lambda s: s["providers"][0].update(credentialResolvable=False)),
        ("rates absent", lambda s: s["providers"][0].update(ratesConfigured=False)),
    ],
)
def test_a_single_provider_run_still_needs_one_resolvable_provider(
    root: Path, label: str, break_it: Callable[[dict[str, Any]], object]
) -> None:
    status = _one_provider(_status())
    break_it(status)
    results = {c.name: c for c in readiness.evaluate(root, status, BINDING, "single")}
    assert results[readiness.SINGLE_PROVIDER_READY].status == readiness.FAIL, label


def test_the_single_scope_relaxes_only_the_provider_checks(root: Path) -> None:
    status = _one_provider(_status())
    status["switches"]["trial_model_pass_enabled"] = True
    blocked = {c.name for c in readiness.evaluate(root, status, BINDING, "single") if c.status != readiness.PASS}
    assert blocked == {"demo_switches_off"}
    no_status = readiness.evaluate(root, None, None, "single")
    assert not readiness.live_run_allowed(no_status)
    assert readiness.SINGLE_PROVIDER_READY in {c.name for c in no_status}


def test_an_unknown_scope_is_refused_and_the_cli_reports_the_scope(root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(ValueError, match="scope must be one of"):
        readiness.evaluate(root, None, None, "other")
    assert readiness.main(["--json", "--scope", "single"], root) == 1
    body = json.loads(capsys.readouterr().out)
    assert body["scope"] == "single" and body["parityClaimAllowed"] is False


def test_the_ledger_headroom_check_reconciles_the_recorded_spend_and_enforces_both_caps(tmp_path: Path) -> None:
    def verdict(body: dict[str, object]) -> readiness.Check:
        _write(tmp_path, readiness.LEDGER, json.dumps(body))
        return readiness.check_ledger_headroom(tmp_path)

    entry = {"kind": "SPEND", "costPaise": 1000, "scope": "pilot"}
    ok = verdict({"capPaise": 500_000, "spentPaise": 1000, "entries": [entry]})
    assert ok.status == readiness.PASS and "INR 10.00 of INR 5000" in ok.reason and "INR 1490.00 left" in ok.reason
    assert verdict({"capPaise": 500_000, "spentPaise": 999, "entries": [entry]}).status == readiness.FAIL
    assert (
        verdict({"capPaise": 500_000, "spentPaise": 151_000, "entries": [{**entry, "costPaise": 151_000}]}).status == readiness.FAIL
    )
    assert verdict({"capPaise": 500, "spentPaise": 1000, "entries": [entry]}).status == readiness.FAIL
    committed = readiness.check_ledger_headroom(Path(__file__).resolve().parents[2])
    assert committed.status == readiness.PASS


def test_a_switch_may_be_on_only_where_its_necessity_for_the_governed_evaluation_is_recorded(root: Path) -> None:
    status = _one_provider(_status())
    status["switches"]["trial_model_pass_enabled"] = True
    status["switches"]["employed_adapter_gateway_enabled"] = True
    status["switchNecessity"] = {
        "trial_model_pass_enabled": "validation/evidence/wave1/results/logs/d003-attempt2-l3-composed.log"
    }
    verdict = {c.name: c for c in readiness.evaluate(root, status, BINDING, "single")}["demo_switches_off"]
    assert verdict.status == readiness.FAIL and "employed_adapter_gateway_enabled" in verdict.reason
    status["switchNecessity"]["employed_adapter_gateway_enabled"] = "the employed pass mints through the adapter gateway"
    verdict = {c.name: c for c in readiness.evaluate(root, status, BINDING, "single")}["demo_switches_off"]
    assert verdict.status == readiness.PASS and "trial_model_pass_enabled" in verdict.reason
