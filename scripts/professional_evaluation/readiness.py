# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-01), §8 and §10
# Constitutional basis: C-059 (Implementation Traceability)
"""The no-spend, no-model-call readiness evaluator that runs before any live evaluation (CS-QUAL-01, simulation case S-06).

Run it only through the repository's Docker runner::

    python -m professional_evaluation.readiness [--status <attested Demo status json>] [--json]

Each named check reports PASS, FAIL or NOT_ATTESTED with the exact reason. A PASS is never produced from absence: a missing file, an
absent status, a missing section or an unreadable value is FAIL (the repository says no) or NOT_ATTESTED (nobody has said), never PASS.
A live run is refused unless every check is PASS. Nothing here calls a model, a provider, a network or a billing route; the credential
is reported only as present or absent and no credential value is ever read into a result or printed.

The attested status is a JSON document a named person states about Demo: ``attestedBy``, ``attestedAt``, ``candidateSha``,
``snapshotDigest``, ``bindingDigest`` (equal to ``--candidate``, ``--snapshot-digest`` and ``--binding-digest``: a status about another
configuration is FAIL), ``layers`` (name, version,
status, textDigest), ``catalogue`` (threadId, status), ``allocations`` (componentId, fenced, grantedUnits), ``providers`` (provider,
model, ratesConfigured, credentialResolvable) and ``switches`` (name to boolean). It is evidence the evaluator checks, not a thing it
changes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .budget import OPENING_KIND, OPENING_NOTE, PENDING

ROOT = Path(__file__).resolve().parents[2]
PASS, FAIL, NOT_ATTESTED = "PASS", "FAIL", "NOT_ATTESTED"
LAYER_DIR = "src/professional-runtime/intelligence/prompt-layers"
LAYER_FILES = {"professional_reasoner": "professional_reasoner.l4.md", "professional_guard": "professional_guard.l4.md"}
LAYERS_SQL = "infrastructure/postgres/prepared/99zzzzzzzz-wc225-04-professional-layers.sql"
CATALOGUE_SQL = "infrastructure/postgres/prepared/99zzzzzzzz-wc225-05-reasoning-turn-catalogue.sql"
SEED_SQL = "infrastructure/postgres/prepared/99zzzzzzzz-wc225-06-demo-synthetic-allowance-seed.sql"
SETTINGS_TF = "infrastructure/terraform/phase2/modules/workload/feature-settings.tf"
DEMO_SETTINGS = "infrastructure/platform-settings/demo.json"
TUPLE_GLOB = "src/*/contracts/compatibility-tuple.v1.json"
MANIFEST_GLOB = "src/*/contracts/employment-interface-manifest.v1.json"
ADMISSION_GLOBS = ("src/*/tests/fixtures/agent-admission/*.json", "tests/fixtures/agent-admission/*.json")
LEDGER = "scripts/professional_evaluation/spend_ledger.v1.json"
MANIFEST_VERSION = "1.4.0"
UNIT = "professional_reasoning_turn"
EMPLOYED_FLAGS = ("employed_adapter_gateway_enabled", "offering_usage_estimate_enabled")
EMPLOYED_LIST = "employed_adapters"
OFF_SWITCHES = (*EMPLOYED_FLAGS, "trial_model_pass_enabled")
SQL_LAYER = re.compile(
    r"'L4',\s*'(?P<name>[a-z0-9_]+)',\s*(?P<version>\d+),.*?\$layer_text\$(?P<text>.*?)\$layer_text\$", re.DOTALL
)
SECRET_KEY = re.compile(
    r"secret|password|api[_-]?key|authorization|bearer|private[_-]?key|access[_-]?token|auth[_-]?token", re.IGNORECASE
)


class LiveRunRefusedError(RuntimeError):
    """A live evaluation was asked for while a readiness check is not PASS."""


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    reason: str
    source: str

    def as_dict(self) -> dict[str, str]:
        return {"check": self.name, "status": self.status, "reason": self.reason, "source": self.source}


def _repo(name: str, status: str, reason: str) -> Check:
    return Check(name, status, reason, "REPOSITORY")


def _attested(name: str, status: str, reason: str) -> Check:
    return Check(name, status, reason, "ATTESTED")


def _text(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _json(path: Path) -> Any:
    """The parsed file, or None when it is absent or not JSON; the caller turns that into a FAIL, never a PASS."""
    text = _text(path)
    if text is None:
        return None
    try:
        return json.loads(text)
    except ValueError:
        return None


def prepared_layers(root: Path) -> dict[str, tuple[int, str]]:
    """Layer name to (version, text) as the prepared SQL carries it; empty when the SQL is absent."""
    sql = _text(root / LAYERS_SQL)
    if sql is None:
        return {}
    return {m["name"]: (int(m["version"]), m["text"]) for m in SQL_LAYER.finditer(sql)}


def layer_digest(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def check_layer_texts(root: Path) -> Check:
    name = "layer_text_files_equal_prepared_sql"
    sql_layers = prepared_layers(root)
    if not sql_layers:
        return _repo(name, FAIL, f"no layer text found in the prepared SQL {LAYERS_SQL}")
    problems: list[str] = []
    for layer, file_name in LAYER_FILES.items():
        text = _text(root / LAYER_DIR / file_name)
        if text is None:
            problems.append(f"{layer}: text file {file_name} is absent")
        elif layer not in sql_layers:
            problems.append(f"{layer}: absent from the prepared SQL")
        elif text.rstrip("\n") != sql_layers[layer][1]:
            problems.append(f"{layer}: the text file and the prepared SQL differ")
    if problems:
        return _repo(name, FAIL, "; ".join(problems))
    return _repo(name, PASS, f"{len(LAYER_FILES)} layer text files equal the prepared SQL text")


def check_catalogue_and_seed(root: Path) -> Check:
    name = "catalogue_and_seed_sql_present"
    catalogue, seed = _text(root / CATALOGUE_SQL), _text(root / SEED_SQL)
    problems: list[str] = []
    if catalogue is None:
        problems.append(f"{CATALOGUE_SQL} is absent")
    elif UNIT not in catalogue or "PENDING_FOUNDER_AUTH" not in catalogue:
        problems.append("the catalogue SQL does not register the reasoning unit as PENDING_FOUNDER_AUTH")
    if seed is None:
        problems.append(f"{SEED_SQL} is absent")
    elif UNIT not in seed:
        problems.append("the seed SQL does not name the reasoning unit")
    if problems:
        return _repo(name, FAIL, "; ".join(problems))
    return _repo(name, PASS, "the catalogue row SQL and the Demo seeding SQL are present and name the reasoning unit")


def check_employed_settings_off(root: Path) -> Check:
    name = "employed_settings_exist_and_default_off"
    terraform, demo = _text(root / SETTINGS_TF), _json(root / DEMO_SETTINGS)
    problems: list[str] = []
    if terraform is None:
        problems.append(f"{SETTINGS_TF} is absent")
    else:
        for flag in EMPLOYED_FLAGS:
            if not re.search(rf"\b{flag}\s*=\s*optional\(bool,\s*false\)", terraform):
                problems.append(f"{flag} is not declared with a false default in the Terraform settings")
        if not re.search(rf"\b{EMPLOYED_LIST}\s*=\s*optional\(list\(object\(\{{.*?\}}\)\),\s*\[\]\)", terraform, re.DOTALL):
            problems.append(f"{EMPLOYED_LIST} is not declared with an empty default in the Terraform settings")
    settings = demo.get("feature_settings") if isinstance(demo, dict) else None
    if not isinstance(settings, dict):
        problems.append(f"{DEMO_SETTINGS} is absent or has no feature_settings")
    else:
        for flag in EMPLOYED_FLAGS:
            if settings.get(flag) is not False:
                problems.append(f"{flag} is not set to false in the Demo settings")
        if settings.get(EMPLOYED_LIST) != []:
            problems.append(f"{EMPLOYED_LIST} is not an empty list in the Demo settings")
    if problems:
        return _repo(name, FAIL, "; ".join(problems))
    return _repo(name, PASS, "the three employed settings are declared off in Terraform and set off in the Demo settings")


def check_manifest_tuple(root: Path) -> Check:
    name = "manifest_tuple_and_manifest_at_1_4_0"
    problems: list[str] = []
    for label, pattern in (("compatibility tuple", TUPLE_GLOB), ("employment interface manifest", MANIFEST_GLOB)):
        files = sorted(root.glob(pattern))
        if not files:
            problems.append(f"no {label} file found")
        for file in files:
            body = _json(file)
            version = body.get("manifestVersion") if isinstance(body, dict) else None
            if version != MANIFEST_VERSION:
                problems.append(f"the {label} {file.relative_to(root).as_posix()} is at {version!r}, not {MANIFEST_VERSION}")
    if problems:
        return _repo(name, FAIL, "; ".join(problems))
    return _repo(name, PASS, f"the compatibility tuple and the employment interface manifest declare {MANIFEST_VERSION}")


def _declares_l3(body: Any) -> bool:
    skills = body.get("skillManifest") if isinstance(body, dict) else None
    if not isinstance(skills, list):
        return False
    for skill in skills:
        layer = skill.get("l3Layer") if isinstance(skill, dict) else None
        if (
            isinstance(layer, dict)
            and isinstance(layer.get("name"), str)
            and layer["name"].strip()
            and isinstance(layer.get("version"), int)
            and not isinstance(layer["version"], bool)
            and layer["version"] >= 1
        ):
            return True
    return False


def check_skill_l3(root: Path) -> Check:
    name = "skill_manifest_declares_l3_layer"
    files = sorted({f for pattern in ADMISSION_GLOBS for f in root.glob(pattern)})
    with_manifest = [(f, _json(f)) for f in files]
    with_manifest = [(f, b) for f, b in with_manifest if isinstance(b, dict) and isinstance(b.get("skillManifest"), list)]
    if not with_manifest:
        return _repo(name, FAIL, "no admitted skill manifest was found to declare an L3 layer")
    declaring = [f.relative_to(root).as_posix() for f, b in with_manifest if _declares_l3(b)]
    if not declaring:
        return _repo(name, FAIL, f"none of {len(with_manifest)} admitted skill manifests declares an l3Layer (name and version)")
    return _repo(name, PASS, f"{len(declaring)} of {len(with_manifest)} admitted skill manifests declare an l3Layer")


def check_ledger_opening(root: Path) -> Check:
    name = "spend_ledger_opening_balance_confirmed"
    ledger = _json(root / LEDGER)
    if not isinstance(ledger, dict):
        return _repo(name, FAIL, f"the spend ledger {LEDGER} is absent or malformed")
    if ledger.get("openingBalance", PENDING) == PENDING:
        return _repo(name, FAIL, f"the opening balance is {PENDING}: the Founder's statement of prior spend is outstanding")
    entries = ledger.get("entries")
    first = entries[0] if isinstance(entries, list) and entries and isinstance(entries[0], dict) else {}
    if first.get("kind") != OPENING_KIND or not first.get("date") or first.get("note") != OPENING_NOTE:
        return _repo(name, FAIL, "the ledger states an opening balance but has no dated first entry confirming it")
    return _repo(name, PASS, "the opening balance is confirmed by a dated first ledger entry")


PILOT_CAP_PAISE = 150_000  # INR 1,500: the cumulative evaluation budget after the Founder's revision of 2026-12-26 (INR 960 before; INR 800 before that; INR 600 before 2026-12-25)


def check_ledger_headroom(root: Path) -> Check:
    """The recorded spend reconciles with its entries and the pilot scope and the overall guard are not exceeded; the remaining headroom is stated."""
    name = "spend_ledger_reconciled_with_pilot_headroom"
    ledger = _json(root / LEDGER)
    if not isinstance(ledger, dict) or not isinstance(ledger.get("entries"), list):
        return _repo(name, FAIL, f"the spend ledger {LEDGER} is absent or malformed")
    entries = [e for e in ledger["entries"] if isinstance(e, dict)]
    summed = sum(float(e.get("costPaise", 0)) for e in entries)
    pilot = sum(float(e.get("costPaise", 0)) for e in entries if e.get("scope") == "pilot")
    cap = float(ledger.get("capPaise", 500_000))
    recorded = ledger.get("spentPaise")
    if recorded is not None and abs(summed - float(recorded)) > 0.01:
        return _repo(name, FAIL, f"the recorded spend {recorded} paise differs from the sum of its entries {summed:.2f}")
    if summed > cap or pilot > PILOT_CAP_PAISE:
        return _repo(
            name,
            FAIL,
            f"spend {summed:.2f} paise or pilot spend {pilot:.2f} paise is over its cap ({cap:.0f} and {PILOT_CAP_PAISE})",
        )
    return _repo(
        name,
        PASS,
        f"spent INR {summed / 100:.2f} of INR {cap / 100:.0f}; pilot scope INR {pilot / 100:.2f} of INR {PILOT_CAP_PAISE / 100:.0f}, INR {(PILOT_CAP_PAISE - pilot) / 100:.2f} left",
    )


SECOND_PROVIDER = "second_provider_profile_declared_in_repository"
SINGLE_PROVIDER_READY = "demo_provider_profile_and_credential_resolvable"
SCOPES = ("parity", "single")
BINDING_CHECK = "status_bound_to_evaluated_configuration"
BINDING_KEYS = ("candidateSha", "snapshotDigest", "bindingDigest")
SECRET_VALUE = re.compile(r"\b(sk|pk|ghp|xox[a-z])[-_][A-Za-z0-9_-]{8,}|bearer\s+\S{8,}", re.IGNORECASE)


def _secret_like_values(value: Any) -> bool:
    if isinstance(value, Mapping):
        return any(_secret_like_values(v) for v in value.values())
    if isinstance(value, list):
        return any(_secret_like_values(v) for v in value)
    return isinstance(value, str) and SECRET_VALUE.search(value) is not None


def check_second_provider_declared(status: Mapping[str, Any] | None = None) -> Check:
    """The second provider is the Founder's choice (FD-C): only the attested status can show it, so with no status nobody has said."""
    rows = status.get("providers") if status is not None else None
    if not isinstance(rows, list):
        return _attested(
            SECOND_PROVIDER,
            NOT_ATTESTED,
            "no attested Demo status reports the providers; the second provider, its profile and its credential reference are the "
            "Founder's choice (FD-C)",
        )
    secret_keys: list[str] = []
    _secret_keys(rows, secret_keys, "providers")
    if secret_keys or _secret_like_values(rows):
        return _attested(SECOND_PROVIDER, FAIL, "the provider declaration carries credential-like content; values are not shown")
    complete = [
        r
        for r in rows
        if isinstance(r, dict)
        and isinstance(r.get("provider"), str)
        and r["provider"].strip()
        and isinstance(r.get("model"), str)
        and r["model"].strip()
        and r.get("ratesConfigured") is True
        and r.get("credentialResolvable") is True
    ]
    distinct = {str(r["provider"]).strip().lower() for r in complete}
    if len(distinct) < 2:
        return _attested(
            SECOND_PROVIDER,
            FAIL,
            f"{len(distinct)} distinct provider(s) declare a profile and a credential reference; two are needed "
            f"({len(rows)} declared, {len(complete)} complete)",
        )
    return _attested(
        SECOND_PROVIDER,
        PASS,
        f"{len(distinct)} distinct providers each declare a profile and a credential reference (presence only)",
    )


def _expected_binding(binding: Mapping[str, Any] | None) -> dict[str, str]:
    given = binding or {}
    return {k: str(given[k]).strip() for k in BINDING_KEYS if isinstance(given.get(k), str) and str(given[k]).strip()}


def check_status_binding(
    status: Mapping[str, Any], binding: Mapping[str, Any] | None, expected_layers: Mapping[str, tuple[int, str]]
) -> Check:
    """The attested status must describe the configuration actually being evaluated, not some other candidate or snapshot."""
    expected = _expected_binding(binding)
    missing = [k for k in BINDING_KEYS if k not in expected]
    if missing:
        return _attested(
            BINDING_CHECK, NOT_ATTESTED, f"the configuration being evaluated is not identified: {', '.join(missing)} not supplied"
        )
    absent = [k for k in BINDING_KEYS if not (isinstance(status.get(k), str) and str(status[k]).strip())]
    if absent:
        return _attested(BINDING_CHECK, FAIL, f"the status does not carry {', '.join(absent)}")
    differing = [k for k in BINDING_KEYS if str(status[k]).strip() != expected[k]]
    layers = status.get("layers")
    rows = layers if isinstance(layers, list) else []
    for layer, (version, text) in expected_layers.items():
        row = next((r for r in rows if isinstance(r, dict) and r.get("name") == layer and r.get("version") == version), None)
        if row is None or row.get("textDigest") != layer_digest(text):
            differing.append(f"layer {layer}@{version}")
    if differing:
        return _attested(BINDING_CHECK, FAIL, f"the status does not match the evaluated configuration: {', '.join(differing)}")
    return _attested(
        BINDING_CHECK, PASS, "the status carries the candidate, snapshot and binding digests and layer digests evaluated"
    )


def _secret_keys(value: Any, found: list[str], path: str = "") -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            where = f"{path}.{key}" if path else str(key)
            if SECRET_KEY.search(str(key)) or (
                str(key).lower().startswith("credential") and not isinstance(item, bool) and item not in (None, "")
            ):
                found.append(where)
            _secret_keys(item, found, where)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _secret_keys(item, found, f"{path}[{index}]")


def _not_attested(names: Sequence[str], reason: str) -> list[Check]:
    return [_attested(name, NOT_ATTESTED, reason) for name in names]


def _section(status: Mapping[str, Any], key: str) -> Any:
    return status.get(key)


def check_demo_layers(status: Mapping[str, Any], expected: Mapping[str, tuple[int, str]]) -> Check:
    name = "demo_layers_published_with_matching_digests"
    layers = _section(status, "layers")
    if not isinstance(layers, list):
        return _attested(name, NOT_ATTESTED, "the status does not report the published layers")
    if not expected:
        return _attested(name, FAIL, "no prepared layer text exists to compute the expected digests from")
    problems: list[str] = []
    for layer, (version, text) in expected.items():
        row = next((r for r in layers if isinstance(r, dict) and r.get("name") == layer and r.get("version") == version), None)
        if row is None:
            problems.append(f"{layer}@{version} is not reported")
        elif row.get("status") != "PUBLISHED":
            problems.append(f"{layer}@{version} is not PUBLISHED")
        elif row.get("textDigest") != layer_digest(text):
            problems.append(f"{layer}@{version} has a digest that differs from the file")
    if problems:
        return _attested(name, FAIL, "; ".join(problems))
    return _attested(name, PASS, "every prepared layer is PUBLISHED on Demo with a digest equal to its file")


def check_demo_catalogue(status: Mapping[str, Any]) -> Check:
    name = "demo_catalogue_row_active"
    row = _section(status, "catalogue")
    if not isinstance(row, dict):
        return _attested(name, NOT_ATTESTED, "the status does not report the catalogue row")
    if row.get("threadId") != UNIT:
        return _attested(name, FAIL, f"the reported catalogue row is not {UNIT}")
    if row.get("status") != "ACTIVE":
        return _attested(name, FAIL, f"the {UNIT} catalogue row is {row.get('status')!r}, not ACTIVE")
    return _attested(name, PASS, f"the {UNIT} catalogue row is ACTIVE")


def check_demo_allocation(status: Mapping[str, Any]) -> Check:
    name = "demo_allocation_unfenced_with_units"
    rows = _section(status, "allocations")
    if not isinstance(rows, list):
        return _attested(name, NOT_ATTESTED, "the status does not report allocations")
    usable = [
        r
        for r in rows
        if isinstance(r, dict)
        and r.get("componentId") == UNIT
        and r.get("fenced") is False
        and isinstance(r.get("grantedUnits"), int)
        and not isinstance(r.get("grantedUnits"), bool)
        and r["grantedUnits"] > 0
    ]
    if not usable:
        return _attested(name, FAIL, f"no unfenced {UNIT} allocation with granted units is reported")
    return _attested(name, PASS, f"{len(usable)} unfenced {UNIT} allocation(s) with granted units are reported")


def check_demo_providers(status: Mapping[str, Any], minimum: int = 2) -> Check:
    name = "demo_two_provider_profiles_and_credentials_resolvable" if minimum >= 2 else SINGLE_PROVIDER_READY
    rows = _section(status, "providers")
    if not isinstance(rows, list):
        return _attested(name, NOT_ATTESTED, "the status does not report provider profiles")
    ready = {
        str(r.get("provider"))
        for r in rows
        if isinstance(r, dict)
        and r.get("provider")
        and r.get("model")
        and r.get("ratesConfigured") is True
        and r.get("credentialResolvable") is True
    }
    if len(ready) < minimum:
        return _attested(
            name,
            FAIL,
            f"{len(ready)} provider profile(s) have rates configured and a resolvable credential; "
            f"{'two are' if minimum >= 2 else 'one is'} needed",
        )
    return _attested(
        name, PASS, f"{len(ready)} distinct provider profiles have rates and a resolvable credential (presence only)"
    )


def check_demo_switches(status: Mapping[str, Any]) -> Check:
    name = "demo_switches_off"
    switches = _section(status, "switches")
    if not isinstance(switches, dict):
        return _attested(name, NOT_ATTESTED, "the status does not report the switches")
    missing = [s for s in OFF_SWITCHES if s not in switches]
    if missing:
        return _attested(name, NOT_ATTESTED, f"the status does not report: {', '.join(missing)}")
    on = [s for s in OFF_SWITCHES if switches[s] is not False]
    necessity = status.get("switchNecessity") if isinstance(status.get("switchNecessity"), dict) else {}
    unjustified = [s for s in on if not (isinstance(necessity.get(s), str) and necessity[s].strip())]
    if unjustified:
        return _attested(name, FAIL, f"not off and no demonstrated necessity recorded: {', '.join(unjustified)}")
    if on:
        return _attested(name, PASS, f"on only where the necessity for the governed evaluation is recorded: {', '.join(on)}")
    return _attested(name, PASS, "the employed gateway, the usage estimate and the model pass are all off")


def check_status_has_no_secret(status: Mapping[str, Any]) -> Check:
    name = "status_carries_no_secret_values"
    found: list[str] = []
    _secret_keys(status, found)
    if found:
        return _attested(name, FAIL, f"the status carries credential-like fields ({', '.join(found)}); values are not shown")
    return _attested(name, PASS, "the status carries only presence flags, no credential-like field")


DEMO_NAMES = (
    "demo_layers_published_with_matching_digests",
    "demo_catalogue_row_active",
    "demo_allocation_unfenced_with_units",
    "demo_two_provider_profiles_and_credentials_resolvable",
    "demo_switches_off",
    "status_carries_no_secret_values",
    BINDING_CHECK,
)


def evaluate(
    root: Path = ROOT,
    status: Mapping[str, Any] | None = None,
    binding: Mapping[str, Any] | None = None,
    scope: str = "parity",
) -> list[Check]:
    """Every check, in a fixed order. No status, or an unattested one, leaves the Demo checks NOT_ATTESTED.

    ``binding`` names the configuration being evaluated (candidateSha, snapshotDigest, bindingDigest); the status must carry the same.
    ``scope`` is ``parity`` (default, every check incl. two providers) or ``single`` (WC227-R025: a single-provider run needs one
    resolvable provider profile and never depends on a second provider; any parity claim still needs :func:`parity_claim_allowed`).
    """
    if scope not in SCOPES:
        raise ValueError(f"scope must be one of {SCOPES}")
    single = scope == "single"
    demo_names = tuple(
        SINGLE_PROVIDER_READY if n == "demo_two_provider_profiles_and_credentials_resolvable" else n for n in DEMO_NAMES
    )
    results = [
        check_layer_texts(root),
        check_catalogue_and_seed(root),
        check_employed_settings_off(root),
        check_manifest_tuple(root),
        check_skill_l3(root),
        check_ledger_opening(root),
        check_ledger_headroom(root),
    ]
    second = [] if single else [check_second_provider_declared(None)]
    if status is None:
        reason = "no attested Demo status was supplied"
        return [*results, *second, *_not_attested(demo_names if single else DEMO_NAMES, reason)]
    attested = all(isinstance(status.get(k), str) and str(status[k]).strip() for k in ("attestedBy", "attestedAt"))
    if not attested:
        reason = "the status is not attested (attestedBy and attestedAt are required)"
        return [*results, *second, *_not_attested(demo_names if single else DEMO_NAMES, reason)]
    return [
        *results,
        *([] if single else [check_second_provider_declared(status)]),
        check_demo_layers(status, prepared_layers(root)),
        check_demo_catalogue(status),
        check_demo_allocation(status),
        check_demo_providers(status, 1 if single else 2),
        check_demo_switches(status),
        check_status_has_no_secret(status),
        check_status_binding(status, binding, prepared_layers(root)),
    ]


def parity_claim_allowed(status: Mapping[str, Any] | None) -> bool:
    """A provider-parity claim needs two distinct ready providers; this never depends on the scope of the run."""
    if status is None:
        return False
    return check_second_provider_declared(status).status == PASS and check_demo_providers(status, 2).status == PASS


def live_run_allowed(results: Sequence[Check]) -> bool:
    return bool(results) and all(check.status == PASS for check in results)


def assert_live_run_allowed(results: Sequence[Check]) -> None:
    """Refuse a live run unless every check is PASS; the message names each check that is not."""
    blocked = [f"{check.name}={check.status}" for check in results if check.status != PASS]
    if not results or blocked:
        raise LiveRunRefusedError("a live run is refused: " + (", ".join(blocked) or "no readiness checks were evaluated"))


def report(results: Sequence[Check]) -> dict[str, Any]:
    counts = {s: sum(1 for c in results if c.status == s) for s in (PASS, FAIL, NOT_ATTESTED)}
    return {
        "overall": PASS if live_run_allowed(results) else FAIL if counts[FAIL] else NOT_ATTESTED,
        "liveRunAllowed": live_run_allowed(results),
        "counts": counts,
        "checks": [check.as_dict() for check in results],
    }


def main(argv: Sequence[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(
        prog="professional_evaluation.readiness", description="No-spend readiness checks before a live evaluation"
    )
    parser.add_argument("--status", type=Path, help="an attested Demo status JSON file")
    parser.add_argument("--candidate", help="the candidate commit sha being evaluated; the status must carry the same")
    parser.add_argument("--snapshot-digest", help="the snapshot digest being evaluated; the status must carry the same")
    parser.add_argument("--binding-digest", help="the binding digest being evaluated; the status must carry the same")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument(
        "--scope",
        choices=SCOPES,
        default="parity",
        help="parity (default): every check incl. two providers; single: one provider is enough for a single-provider run",
    )
    args = parser.parse_args(argv)
    binding = {"candidateSha": args.candidate, "snapshotDigest": args.snapshot_digest, "bindingDigest": args.binding_digest}
    status: Mapping[str, Any] | None = None
    if args.status is not None:
        try:
            loaded = json.loads(args.status.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            sys.stderr.write("the status file is absent or is not JSON\n")
            return 2
        if not isinstance(loaded, dict):
            sys.stderr.write("the status file must hold a JSON object\n")
            return 2
        status = loaded
    summary = report(evaluate(root, status, binding, args.scope))
    summary["scope"] = args.scope
    summary["parityClaimAllowed"] = parity_claim_allowed(status)
    if args.json:
        sys.stdout.write(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    else:
        for row in summary["checks"]:
            sys.stdout.write(f"{row['status']:<13} {row['check']}: {row['reason']}\n")
        verdict = "live run allowed" if summary["liveRunAllowed"] else "live run REFUSED"
        sys.stdout.write(f"{summary['overall']}: {verdict} {summary['counts']}\n")
    return 0 if summary["liveRunAllowed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
