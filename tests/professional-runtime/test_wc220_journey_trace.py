"""WC-220 journey trace: one customer from sign-up to the first insight across the stacks, asserted link by link so a gap fails a test.

Static and contract level: no live stack. Each link reads the real source of both sides (web, Business Platform, Professional Runtime, the
fetch worker, the digital marketing agent) and checks that what one side writes is what the next side accepts.
"""

# Implements: work-contracts/WC-220-ai-native-trial.md Amendment A4 (wave 8D: the journey trace) and R038, R040, R067
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
for _relative in ("src/professional-runtime", "src/agent-adapters", "src/digital-marketing-agent"):
    if str(ROOT / _relative) not in sys.path:
        sys.path.insert(0, str(ROOT / _relative))
os.environ.setdefault("DMA_ARTIFACT_DIGEST", "sha256:" + "ab" * 32)
os.environ.setdefault("DMA_ADMISSION_CONTENT_DIGEST", "sha256:" + "cd" * 32)
os.environ.setdefault("PR_SERVICE_JWT_SECRET", "test-service-assertion")
os.environ.setdefault("PR_WORKLOAD_URI", "spiffe://demo.waooaw.internal/workload/professional-runtime")

from cryptography import x509  # noqa: E402
from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec, ed25519  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat  # noqa: E402
from cryptography.x509.oid import NameOID  # noqa: E402

from digital_marketing.operation import induction_turn  # noqa: E402
from digital_marketing.picture import clean_refs, planner_context_fields  # noqa: E402
from digital_marketing.puzzle import load_induction_pack  # noqa: E402
from goal_state import GOAL_STATE_KEYS, goal_state_is_valid  # noqa: E402
from observation import adapters  # noqa: E402
from observation.fetch_client import FetchWorkerClient  # noqa: E402
from planner_declaration import PlannerDeclaration  # noqa: E402
from runtime_switches import RuntimeSwitches  # noqa: E402
from tool_handlers import ToolContext  # noqa: E402
from tool_handlers.observation import ObservationToolHandler  # noqa: E402
from tool_loop import DocumentDeclarations  # noqa: E402
from trial_first_turn import compose_first_turn  # noqa: E402
from trial_induction_planner import EXPIRY_KEY, REFS_KEY  # noqa: E402
from trial_observation import (  # noqa: E402
    NOTICE_FACT_KEY,
    SCOPE_NEARBY,
    SCOPE_OWN,
    FactsCompetitorBook,
    FactsNotices,
    SourceRules,
    TrialObservation,
    notice_scope,
    resolve_target,
)
from trial_observation_chain import DataRegistryRows, build_observation_handler  # noqa: E402
from trial_planner_runtime import (  # noqa: E402
    GatedObservation,
    GatedPlannerHook,
    GatedSpend,
    TenantScope,
    _real_spend,
    build_trial_planner_hook,
)
from trial_ports import CapReached, ObservationResult, ObservedFact  # noqa: E402
from trial_replay import run_replay  # noqa: E402
from trial_tools import TrialToolSet  # noqa: E402

CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
FIXTURES = ROOT / "tests/fixtures/dma-mesh/trial"
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-0000000000a1"
TENANT = "7d0c1b6e-0000-4000-8000-000000000001"
NOW = datetime(2026, 12, 18, 4, 0, tzinfo=timezone.utc)
OWN_SITE = "https://smilecare.example/"


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def contract(name: str) -> dict[str, Any]:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


def csharp_pattern(source: str, name: str) -> str:
    match = re.search(r'GeneratedRegex\(@"([^"]+)"\)\]\s*private static partial Regex ' + name + r"\(\)", source)
    assert match, f"{name} regex not found in the C# source"
    return match.group(1)


def csharp_strings(source: str, name: str) -> list[str]:
    match = re.search(name + r"\s*=\s*\[(.*?)\];", source, re.DOTALL)
    assert match, f"{name} not found in the C# source"
    return re.findall(r'"([^"]+)"', match.group(1))


# ---- link 1: the web trial start sends the notice the Business Platform accepts ---------------------------------------------------


def test_link1_the_notice_the_web_sends_has_the_fields_and_patterns_the_business_platform_accepts() -> None:
    writer = read("src/business-platform/Services/TrialPlanner/TrialPlannerFactWriter.cs")
    web = read("web/lib/public-notice.ts")
    record = re.search(r"record TrialPublicNotice\((.*?)\);", writer, re.DOTALL)
    assert record
    csharp_fields = [part.split("=")[0].split()[-1] for part in record.group(1).split(",") if part.strip()]
    csharp_json = [name[0].lower() + name[1:] for name in csharp_fields]
    payload = re.search(r"export type PublicNoticePayload = \{(.*?)\};", web, re.DOTALL)
    assert payload
    assert re.findall(r"^\s*(\w+)\??:", payload.group(1), re.MULTILINE) == csharp_json

    for csharp_name, web_name in (
        ("VersionPattern", "versionPattern"),
        ("DigestPattern", "digestPattern"),
        ("LanguagePattern", "languagePattern"),
    ):
        web_pattern = re.search(r"const " + web_name + r" = /(.+)/;", web)
        assert web_pattern and web_pattern.group(1) == csharp_pattern(writer, csharp_name)

    scope = re.search(r"PUBLIC_NOTICE_SCOPE = \[(.*?)\]", web, re.DOTALL)
    assert scope and re.findall(r"'([A-Z_]+)'", scope.group(1)) == csharp_strings(writer, "ScopeValues")


def test_link1_the_request_field_is_named_the_same_on_both_sides_and_the_route_and_component_carry_it() -> None:
    controller = read("src/business-platform/Controllers/AcquisitionController.cs")
    assert re.search(r"TrialPublicNotice\? PublicNotice = null", controller)  # JSON name: publicNotice
    assert re.search(r"publicNotice\s*:", read("web/lib/api/acquisition-notice.ts"))
    route = read("web/app/api/acquisition/continue/route.ts")
    assert "readPublicNotice(body.publicNotice)" in route and "continuationInit(publicNotice)" in route
    component = read("web/components/acquisition/AcquisitionContinuation.tsx")
    assert "publicNotice?: PublicNoticePayload" in component
    assert re.search(r"fetch\('/api/acquisition/continue',.*?body:\s*JSON\.stringify\(props\)", component, re.DOTALL), (
        "the start does not post its props, which carry publicNotice"
    )

    handed_to_the_writer = re.search(r"RecordTrialStartAsync\([^;]*request\.PublicNotice", controller, re.DOTALL)
    assert handed_to_the_writer, "the continuation does not hand request.PublicNotice to the planner fact writer"


def test_link1_a_page_a_signed_in_visitor_reaches_starts_the_trial_through_the_notice_step() -> None:
    pages = [
        "web/app/(application)/marketplace/page.tsx",
        "web/components/acquisition/DisclosureContinuation.tsx",
    ]
    assert any("TrialStartWithNotice" in read(page) for page in pages), (
        "TrialStartWithNotice is not rendered by a page: the trial start never shows or sends the notice"
    )


# ---- link 2: what the Business Platform writes is what the Professional Runtime accepts as the notice -------------------------------

BP_NOTICE_FACT = {
    "schemaVersion": "1.0",
    "factKey": "public_observation_notice",
    "relationshipId": RELATIONSHIP,
    "noticeVersion": "PN-2026-12-18",
    "textDigest": "sha256:" + "a" * 64,
    "language": "en",
    "scope": ["OWNER_PUBLIC_PAGES", "NEARBY_BUSINESS_PUBLIC_PAGES"],
    "givenAt": "2026-12-18T09:00:00Z",
    "provenance": "OWNER_BOUND_ASSUMPTION",
    "requirementRef": "DMA-IND-011",
}
BP_REFS = {"site": OWN_SITE}


def test_link2_the_fixture_is_exactly_what_the_csharp_writer_stores() -> None:
    writer = read("src/business-platform/Services/TrialPlanner/TrialPlannerFactWriter.cs")
    stored = re.search(r"Json\(\s*new\s*\{(.*?)\}\s*\)", writer, re.DOTALL)
    assert stored
    assert re.findall(r"^\s*(\w+)\s*(?:=|,)", stored.group(1), re.MULTILINE) == list(BP_NOTICE_FACT)
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", BP_NOTICE_FACT["givenAt"]) and "yyyy-MM-ddTHH:mm:ssZ" in writer
    assert datetime.fromisoformat(BP_NOTICE_FACT["givenAt"]).tzinfo is not None


def test_link2_the_runtime_accepts_the_notice_and_both_scopes_and_the_fact_keys_are_the_same_on_both_sides() -> None:
    writer = read("src/business-platform/Services/TrialPlanner/TrialPlannerFactWriter.cs")
    assert (
        notice_scope(BP_NOTICE_FACT) == frozenset(csharp_strings(writer, "ScopeValues")) == frozenset({SCOPE_OWN, SCOPE_NEARBY})
    )
    constants = dict(re.findall(r'public const string (\w+) = "([^"]+)"', writer))
    assert constants["NoticeKey"] == NOTICE_FACT_KEY and constants["ExpiryKey"] == EXPIRY_KEY and constants["RefsKey"] == REFS_KEY
    service = read("src/business-platform/Services/TrialPlanner/TrialPlannerService.cs")
    key_pattern = re.search(r'\[GeneratedRegex\("([^"]+)"\)\]\s*private static partial Regex KeyPattern', service)
    assert key_pattern and all(re.fullmatch(key_pattern.group(1), key) for key in (NOTICE_FACT_KEY, EXPIRY_KEY, REFS_KEY))
    assert (
        notice_scope({**BP_NOTICE_FACT, "scope": []}) == frozenset()
        and notice_scope({**BP_NOTICE_FACT, "scope": "OWNER_PUBLIC_PAGES"}) == frozenset()
    )
    assert notice_scope({k: v for k, v in BP_NOTICE_FACT.items() if k != "givenAt"}) == frozenset()


def test_link2_the_website_the_business_platform_registers_becomes_a_target_the_agent_hands_the_runtime_to_read() -> None:
    writer = read("src/business-platform/Services/TrialPlanner/TrialPlannerFactWriter.cs")
    piece = dict(re.findall(r'public const string (\w+) = "([^"]+)"', writer))["WebsitePiece"]
    pack = load_induction_pack("general_local_business")
    assert piece in {item["pieceId"] for item in pack["induction"]["pieces"]}
    fields = planner_context_fields({"asks": [], "toObserve": [piece], "satisfied": []}, pack, clean_refs(BP_REFS))
    assert [target["targetRef"] for target in fields["observeTargets"]] == [OWN_SITE]
    assert resolve_target(OWN_SITE) == ("site.audit", {"url": OWN_SITE}, "site_audit_facts")


# ---- link 3: the runtime builds its planner, eyes and spend when the switches are "true", and the first hello rests on an observed fact ----

SITE_HTML = '<html><head><title>Smile Care</title><meta name="viewport" content="width=device-width"></head><body><h1>Smile Care</h1><a href="tel:+911234567890">Call</a></body></html>'


def worker_facts() -> list[dict[str, object]]:
    directory = str(ROOT / "src/safe-fetch-worker")
    sys.path.insert(0, directory)
    try:
        from safe_fetch import facts_from_html
    finally:
        sys.path.remove(directory)
    return facts_from_html(SITE_HTML, 200, 180, len(SITE_HTML))


class Facts:
    def __init__(self) -> None:
        self.values: dict[tuple[str, str], Any] = {}

    def get(self, relationship_id: str, key: str) -> Any | None:
        return self.values.get((relationship_id, key))

    def put(self, relationship_id: str, key: str, value: Any) -> None:
        self.values[(relationship_id, key)] = json.loads(json.dumps(value))


class WorkerTransport:
    """The fetch worker's own answer shape (`status`, `facts`, `robotsBlocked`), carried by the delivered signed client."""

    def __init__(self, facts: list[dict[str, object]]) -> None:
        self.facts, self.calls = facts, 0

    def post(self, url: str, **kwargs: Any) -> Any:
        self.calls += 1
        body = {"status": "ok", "facts": self.facts, "robotsBlocked": False}
        return SimpleNamespace(status_code=200, json=lambda: body)


def tool_context(relationship_id: str = RELATIONSHIP) -> ToolContext:
    return ToolContext(
        "demo",
        TENANT,
        relationship_id,
        "agent-1",
        "CUSTOMER_PROFILING",
        "1.0.0",
        "INDUCTION_TURN",
        "exec-1",
        0,
        "ce:1",
        "ev:1",
        "exec-1",
        "TRIAL",
    )


def observation_port(facts: Facts, transport: WorkerTransport, switch: str = "true") -> TrialObservation:
    switches = RuntimeSwitches()
    switches._values["trial_observation_enabled"] = switch
    client = FetchWorkerClient("https://fetch.internal", ed25519.Ed25519PrivateKey.generate(), "demo", transport=transport)  # type: ignore[arg-type]
    handler = build_observation_handler(
        facts=facts,
        environ={},
        environment="demo",
        switches=switches,
        book=FactsCompetitorBook(facts),
        rules=SourceRules.load(),
        own_targets=lambda relationship: [{"url": ref} for ref in (facts.get(relationship, REFS_KEY) or {}).values()],
        rows=DataRegistryRows.load(),
        client=client,
    )
    assert isinstance(handler, ObservationToolHandler)
    return TrialObservation(
        handler,
        FactsNotices(facts),
        FactsCompetitorBook(facts),
        SourceRules.load(),
        tool_context,
        enabled=True,
        clock=lambda: NOW,
    )


def test_link3_the_owners_site_is_read_through_the_chain_after_the_business_platform_notice_and_comes_back_as_facts() -> None:
    facts, transport = Facts(), WorkerTransport(worker_facts())
    facts.put(RELATIONSHIP, NOTICE_FACT_KEY, BP_NOTICE_FACT)
    facts.put(RELATIONSHIP, REFS_KEY, BP_REFS)
    result = observation_port(facts, transport).observe(
        OWN_SITE, "customer_profiling", relationship_id=RELATIONSHIP, turn_id="t1"
    )
    assert result.refused is None and transport.calls == 1
    assert {"has_title", "mobile_viewport", "contact_tel_link"} <= {fact.key for fact in result.facts}
    assert all(
        fact.source == "site.audit" and fact.observed_at and fact.evidence_ref and fact.source_rule == "DERIVE_ONLY"
        for fact in result.facts
    )


def test_link3_without_the_notice_or_the_switch_nothing_is_read() -> None:
    facts, transport = Facts(), WorkerTransport(worker_facts())
    facts.put(RELATIONSHIP, REFS_KEY, BP_REFS)
    assert (
        observation_port(facts, transport)
        .observe(OWN_SITE, "customer_profiling", relationship_id=RELATIONSHIP, turn_id="t1")
        .refused
        == "NO_NOTICE"
    )
    facts.put(RELATIONSHIP, NOTICE_FACT_KEY, BP_NOTICE_FACT)
    assert (
        observation_port(facts, transport, switch="false")
        .observe(OWN_SITE, "customer_profiling", relationship_id=RELATIONSHIP, turn_id="t2")
        .refused
        is not None
    )
    assert transport.calls == 0


def test_link3_the_gates_open_only_when_each_founder_switch_is_exactly_true() -> None:
    class Inner:
        def observe(self, *args: Any, **kwargs: Any) -> ObservationResult:
            return ObservationResult(facts=(ObservedFact("review_count", 3, "x", "t", "e"),))

        def reserve(self, *args: Any) -> str:
            return "reserved"

    off, on = (
        {"TRIAL_OBSERVATION_ENABLED": "yes", "TRIAL_SPEND_ENABLED": "1"},
        {"TRIAL_OBSERVATION_ENABLED": "true", "TRIAL_SPEND_ENABLED": "true"},
    )
    assert GatedObservation(Inner(), None, off).observe("https://x", "p", relationship_id="r", turn_id="t").refused == "BLOCKED"
    assert GatedObservation(Inner(), None, on).observe("https://x", "p", relationship_id="r", turn_id="t").refused is None
    assert isinstance(GatedSpend(Inner(), None, off).reserve("r", "t", 5), CapReached)
    assert GatedSpend(Inner(), None, on).reserve("r", "t", 5) == "reserved"


def write_credentials(root: Path) -> None:
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "journey-trace")])
    start = datetime.now(timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(start - timedelta(days=1))
        .not_valid_after(start + timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    pem = certificate.public_bytes(Encoding.PEM)
    (root / "trust").mkdir()
    (root / "trust" / "ca-bundle.pem").write_bytes(pem)
    workload = root / "workloads" / "professional-runtime"
    workload.mkdir(parents=True)
    (workload / "tls-cert.pem").write_bytes(pem)
    (workload / "tls-key.pem").write_bytes(key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
    (workload / "delegation-key.pem").write_bytes(
        ed25519.Ed25519PrivateKey.generate().private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
    )
    manifest = {
        "workloads": {
            "professional-runtime": {
                "identity_uri": "spiffe://demo.waooaw.internal/workload/professional-runtime",
                "delegation_key_id": "pr-key-1",
            },
            "business-platform": {"audience": "urn:waooaw:service:business-platform"},
            "billing-engine": {"audience": "urn:waooaw:service:billing-engine"},
        }
    }
    (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


@pytest.mark.filterwarnings("ignore")
def test_link3_the_delivered_builders_make_the_hook_the_observation_handler_and_the_spend_port_when_the_switches_are_true() -> (
    None
):
    environ = {
        "AI_NATIVE_TRIAL_UI": "true",
        "TRIAL_PLANNER_ENABLED": "true",
        "TRIAL_SPEND_ENABLED": "true",
        "TRIAL_OBSERVATION_ENABLED": "true",
        "SAFE_FETCH_WORKER_URL": "https://fetch.internal",
        "SAFE_FETCH_CALLER_PRIVATE_KEY_PEM": ed25519.Ed25519PrivateKey.generate()
        .private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
        .decode(),
    }
    loop = asyncio.new_event_loop()
    try:
        with tempfile.TemporaryDirectory() as directory:
            credentials = Path(directory)
            write_credentials(credentials)
            hook = build_trial_planner_hook(
                loop=loop,
                environ=environ,
                switches=None,
                bp_base_url="https://bp.internal",
                billing_base_url="https://billing.internal",
                credentials=credentials,
                data_directory=CONTRACTS,
                environment="demo",
            )
            spend = _real_spend(
                "https://billing.internal",
                credentials,
                environ,
                TenantScope(),
                SimpleNamespace(read=lambda relationship: []),
                CONTRACTS,
            )
        assert isinstance(hook, GatedPlannerHook)
        assert isinstance(hook.observation_handler, ObservationToolHandler)
        assert spend is not None and hasattr(spend, "reserve") and hasattr(spend, "tranche_open")
    finally:
        loop.close()


DECLARATION = PlannerDeclaration.from_document(
    contract("planner-declaration.v1.json"),
    DocumentDeclarations(contract("tool-declarations.v1.json")),
    TrialToolSet.from_document(contract("trial-tools.v1.json")),
)


def test_link3_the_first_hello_is_composed_from_each_observed_fact_the_declaration_prefers() -> None:
    priority = DECLARATION.section("firstTurn")["factPriority"]
    for key in priority:
        turn = compose_first_turn(
            DECLARATION, [ObservedFact(key, 87, "site.audit", "2026-12-18T03:40:00Z", "obs_1")], preference="en-IN"
        )
        assert turn.fact_key == key and turn.started_by == "AGENT" and not turn.counted_against_allowance
    nothing = compose_first_turn(
        DECLARATION, [ObservedFact("has_title", True, "site.audit", "2026-12-18T03:40:00Z", "obs_1")], preference="en-IN"
    )
    assert nothing.fact_key is None and nothing.text


def emitted_by(source: str) -> set[str]:
    """The fact keys one registered trial source can return, from the adapter or the worker that produces them."""
    if source == "site.audit":
        return {str(fact["key"]) for fact in worker_facts()}
    if source == "google.place_public":
        return {"rating", "review_count", "hours_present", "service_area_present"}
    if source == "youtube.public":
        return set(adapters.YOUTUBE_KEYS)
    if source == "google.connected":
        return set(adapters.GOOGLE_CONNECTED_KEYS)
    return set()


def test_link3_the_first_hello_can_be_composed_from_what_the_registered_trial_sources_emit() -> None:
    priority = set(DECLARATION.section("firstTurn")["factPriority"])
    emitted = set().union(*(emitted_by(source) for source in DataRegistryRows.load().rows()))
    assert priority & emitted, f"no registered trial source emits any of {sorted(priority)}"


def test_link3_the_owners_own_site_read_alone_supports_a_first_hello() -> None:
    priority = set(DECLARATION.section("firstTurn")["factPriority"])
    site = emitted_by("site.audit")
    assert priority & site, (
        f"the owner's site read emits {sorted(site)}, none of the first hello's keys {sorted(priority)}: "
        f"an owner who gave only a website is greeted with the delivered reply and not with something the agent saw"
    )


@pytest.mark.xfail(
    strict=True,
    reason="The trial pass for the planner's model use is wave 8B (in progress): main.py leaves llm_tool_handler unset, so the planner chooses with its code scorer.",
)
def test_link3_the_planner_has_a_model_handler_wired_for_the_trial_pass() -> None:
    assert re.search(r"application\.state\.llm_tool_handler\s*=", read("src/professional-runtime/main.py"))


def test_link3_a_deployment_declares_the_fetch_worker_address_and_key_the_runtime_reads() -> None:
    names = ("SAFE_FETCH_WORKER_URL", "SAFE_FETCH_CALLER_PRIVATE_KEY_PEM")
    declared: set[str] = set()
    candidates = list(ROOT.glob("docker-compose*.yml")) + [
        path
        for base in ("infrastructure", ".github/workflows")
        for path in (ROOT / base).rglob("*")
        if path.suffix in {".yml", ".yaml", ".tf", ".tfvars", ".json", ".sh"} and path.is_file()
    ]
    for path in candidates:
        text = path.read_text(encoding="utf-8", errors="ignore")
        declared |= {name for name in names if name in text}
    assert declared == set(names), f"not declared in any deployment file: {sorted(set(names) - declared)}"


# ---- link 4: the agent's outputs are kinds the Business Platform accepts and the web draws ------------------------------------------

PIECES = {
    "name": {
        "state": "CONFIRMED",
        "value": "Smile Care Dental",
        "basis": "STATED",
        "evidenceRef": "turn_1:0",
        "sourceKey": "STATED",
        "pending": None,
        "asked": False,
    },
    "where": {
        "state": "CONFIRMED",
        "value": "Baner, Pune",
        "basis": "STATED",
        "evidenceRef": "turn_1:0",
        "sourceKey": "STATED",
        "pending": None,
        "asked": False,
    },
    "google": {
        "state": "SEEN",
        "value": "Smile Care on Google",
        "basis": "OBSERVED",
        "evidenceRef": "turn_1:0",
        "sourceKey": "OBSERVED",
        "pending": None,
        "asked": False,
    },
    "site": {
        "state": "SEEN",
        "value": "smilecare.example",
        "basis": "OBSERVED",
        "evidenceRef": "turn_1:0",
        "sourceKey": "OBSERVED",
        "pending": None,
        "asked": False,
    },
}
THIN_PIECES = {name: PIECES[name] for name in ("name", "where")}
PACKAGES = [
    {
        "packageCode": "A",
        "name": "Starter",
        "price": 2999,
        "components": [
            {"componentId": name, "quantity": quantity, "cadence": "MONTHLY"}
            for name, quantity in (
                ("CONTENT_PLAN", 1),
                ("CONTENT_DRAFT", 6),
                ("SOCIAL_PUBLICATION", 6),
                ("SOCIAL_OBSERVATION", 1),
            )
        ],
    }
]
SIGNALS = [
    {"signalId": name, "rating": rating}
    for name, rating in (
        ("profile_consistency", 3),
        ("posting_rhythm", 1),
        ("website_and_search", 2),
        ("ready_for_ai_search", 2),
        ("rating_and_reviews", 4),
        ("review_replies", 2),
        ("how_described", 4),
        ("ways_to_reach", 2),
        ("booking_path", 1),
        ("results_tracked", 0),
    )
]


def agent_turn(tab: str, text: str, state: Any = None, **changes: Any) -> dict[str, Any]:
    payload = {
        "engagementMode": "TRIAL",
        "answeredTurns": 1,
        "domain": "dental_clinic",
        "tab": tab,
        "customerText": text,
        "goalState": state,
        "approved": True,
        "pieceStates": PIECES,
        "packages": PACKAGES,
        "asOf": "2027-01-15",
        "profileSignals": SIGNALS,
    }
    return induction_turn({**payload, **changes})


def journey() -> list[dict[str, Any]]:
    first = agent_turn("GOALS", "We get about 40 enquiries a month right now. We want 50 enquiries a month.")
    second = agent_turn("GOALS", "Yes, confirm", first["goalState"])
    third = agent_turn("OPERATIONS", "Yes", second["goalState"])
    return [first, second, third]


def declarations(turns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [output for turn in turns for output in turn["outputs"]]


def test_link4_the_kinds_agree_across_the_schema_the_catalogue_the_business_platform_and_the_web() -> None:
    schema = json.loads(read("architecture/reference/api-specs/schemas/experience-output.v1.schema.json"))
    schema_kinds = set(schema["properties"]["componentKind"]["enum"])
    catalogue_kinds = {entry["componentKind"] for entry in contract("output-catalogue.v1.json")["outputCatalogue"]}
    shape = read("src/business-platform/Services/OutputDeclarationShape.cs")
    additive = set(re.findall(r'\["([A-Z_]+)"\]\s*=\s*\[', shape.split("AdditiveKindStates")[1].split("};")[0]))
    web_capabilities = re.search(r"outputCapabilities = 'outputs=([^']+)'", read("web/lib/native-conversation/outputs.ts"))
    assert web_capabilities
    web_kinds = {item.split(":")[0] for item in web_capabilities.group(1).split(",")}
    assert schema_kinds == catalogue_kinds == additive | {"PUZZLE"}
    assert schema_kinds <= web_kinds
    web_sources = "".join(
        path.read_text(encoding="utf-8")
        for pattern in ("web/lib/native-conversation/*.ts", "web/components/native-conversation/*.tsx")
        for path in ROOT.glob(pattern)
        if ".test." not in path.name
    )
    assert all(f"'{kind}'" in web_sources for kind in schema_kinds), (
        "a kind the agent can declare is not named by the web renderer"
    )


def test_link4_every_output_of_the_whole_journey_is_a_kind_the_business_platform_boundary_accepts() -> None:
    shape = read("src/business-platform/Services/OutputDeclarationShape.cs")
    states = {
        kind: re.findall(r'"([A-Z_]+)"', row)
        for kind, row in re.findall(r'\["([A-Z]+)"\]\s*=\s*\[([^\]]*)\]', shape.split("AdditiveKindStates")[1].split("};")[0])
    }
    forbidden = {"action", "actions", "button", "buttons", "script", "onclick", "html"}
    schema_kinds = set(
        json.loads(read("architecture/reference/api-specs/schemas/experience-output.v1.schema.json"))["properties"][
            "componentKind"
        ]["enum"]
    )

    def names(value: Any) -> set[str]:
        if isinstance(value, dict):
            return {key.lower() for key in value} | set().union(*(names(item) for item in value.values()), set())
        if isinstance(value, list):
            return set().union(*(names(item) for item in value), set())
        return set()

    turns = journey()
    seen_kinds = set()
    for output in declarations(turns):
        kind = output["componentKind"]
        seen_kinds.add(kind)
        assert (
            re.fullmatch(r"[A-Z][A-Z_]{0,39}", kind)
            and output["kindVersion"] >= 1
            and output["outputId"]
            and output["componentId"]
        )
        assert len(json.dumps(output)) <= 65_536 and not names(output) & forbidden
        if kind in states:
            assert output["state"] in states[kind] and isinstance(output["data"], dict)
        if kind == "GOALS":
            assert all(goal.get("locked") is False for goal in output["data"]["goals"])
        if kind == "PLAN":
            assert output["data"]["locked"] is False
        if kind == "PREVIEW":
            assert output["data"]["published"] is False and output["data"]["consumesUnit"] is False
        assert 1 <= len(output["fallback"]) <= 8 and all(
            block["type"] in {"TEXT", "LIST"} and isinstance(block["data"], dict) for block in output["fallback"]
        )
    assert seen_kinds == schema_kinds


def test_link4_the_goal_state_the_agent_returns_is_kept_by_the_runtime_and_accepted_by_the_business_platform() -> None:
    shape = read("src/business-platform/Services/OutputDeclarationShape.cs")
    business_platform_keys = set(csharp_strings(shape, "GoalStateKeys"))
    for turn in journey():
        state = turn["goalState"]
        assert goal_state_is_valid(state), (
            f"the runtime refuses the agent's goal state and keeps the previous one; keys it does not know: {sorted(set(state) - GOAL_STATE_KEYS)}"
        )
        assert set(state) <= business_platform_keys, (
            f"the Business Platform refuses the whole output event; keys it does not know: {sorted(set(state) - business_platform_keys)}"
        )
        assert state["awaiting"] in csharp_strings(shape, "GoalAwaiting") and state["profile"] in csharp_strings(
            shape, "GoalProfile"
        )
        assert len(json.dumps(state)) <= 131_072 and len(state["goals"]) <= 8 and len(state["calibrationLog"]) <= 100


# ---- link 5: the goal judgement never speaks in digits about how likely a goal is ----------------------------------------------------

FITS = {"FAIRLY_SURE", "POSSIBLE", "A_STRETCH", "NOT_REALISTIC_YET", "NOT_ENOUGH_TO_SAY"}
LIKELIHOOD_WORDS = re.compile(
    r"%|\bper\s?cent\b|\bpercent\b|\bprobab\w*|\blikelihood\b|\bchances?\b|\bodds\b|\bout of\b|\d\s*(?:in|/)\s*\d", re.IGNORECASE
)


def likelihood_problems(goal: dict[str, Any]) -> list[str]:
    """Numbers the owner or the package already gave are restated; any other number, or any likelihood wording, is a problem."""
    allowed = set(
        re.findall(
            r"\d[\d,]*",
            " ".join(
                [
                    goal["text"],
                    goal["target"]["text"],
                    (goal.get("whereNow") or {}).get("text", ""),
                    str(goal["byWhen"].get("horizonDays", "")),
                    goal["byWhen"]["text"],
                ]
            ),
        )
    )
    allowed |= {str(component["quantity"]) for package in PACKAGES for component in package["components"]}
    problems = [] if goal["fit"] in FITS and not re.search(r"\d", goal["fitWord"]) else [f"fit {goal['fit']!r}"]
    for key in ("reasons", "assumptions", "whatWouldChange"):
        for item in goal.get(key, []):
            text = item["text"] if isinstance(item, dict) else str(item)
            problems += [f"{key}: {text}" for _ in LIKELIHOOD_WORDS.findall(text)]
            problems += [f"{key}: number {number} in {text}" for number in re.findall(r"\d[\d,]*", text) if number not in allowed]
    return problems


def test_link5_the_checker_catches_a_digit_as_a_likelihood() -> None:
    goal = {
        "text": "50 enquiries a month",
        "target": {"text": "50 enquiries a month"},
        "whereNow": {"text": "About 40 now"},
        "byWhen": {"text": "In 3 months", "horizonDays": 90},
        "fit": "POSSIBLE",
        "fitWord": "Possible",
        "reasons": [{"text": "There is a 70 percent chance."}],
    }
    assert likelihood_problems(goal)


@pytest.mark.parametrize(
    ("name", "pieces", "packages", "text"),
    [
        ("realistic", PIECES, PACKAGES, "We get about 40 enquiries a month right now. We want 50 enquiries a month."),
        ("far_goal", PIECES, PACKAGES, "We want 5000 enquiries a month."),
        ("thin_evidence", THIN_PIECES, [], "We want 100 bookings a month."),
        ("hindi", PIECES, PACKAGES, "हमें महीने में 50 पूछताछ चाहिए। अभी लगभग 40 आती हैं।"),
    ],
)
def test_link5_the_goal_judgement_states_a_fit_in_words_with_no_digit_as_a_likelihood(
    name: str, pieces: Any, packages: Any, text: str
) -> None:
    out = agent_turn("GOALS", text, pieceStates=pieces, packages=packages, language="hi" if name == "hindi" else "en")
    goals = [goal for output in out["outputs"] if output["componentKind"] == "GOALS" for goal in output["data"]["goals"]]
    assert goals, f"{name}: the turn returned no goal"
    for goal in goals:
        assert (
            goal["basis"] == "JUDGEMENT"
            and goal["locked"] is False
            and not {"range", "rangeWords", "howLikely", "likelihood", "probability"} & set(goal)
        )
        assert likelihood_problems(goal) == [], f"{name}: {likelihood_problems(goal)}"


# ---- the ten golden paths replay through the harness --------------------------------------------------------------------------------

PATHS = sorted(FIXTURES.glob("path-*.json"))


def test_the_ten_golden_path_fixtures_exist_one_for_each_declared_path_tag() -> None:
    declared = set(contract("planner-declaration.v1.json")["pathTags"])
    assert len(PATHS) == 10 and {json.loads(path.read_text(encoding="utf-8"))["path"] for path in PATHS} == declared


@pytest.mark.parametrize("path", PATHS, ids=lambda path: path.stem)
def test_each_golden_path_replays_with_its_expected_actions_and_no_external_action(path: Path) -> None:
    outcome = run_replay(
        json.loads(path.read_text(encoding="utf-8")), DECLARATION, TrialToolSet.from_document(contract("trial-tools.v1.json"))
    )
    assert outcome.failures == [], outcome.failures
