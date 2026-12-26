# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (prompt-level intelligence evaluation, WC227-R010)
# Constitutional basis: C-059 (Implementation Traceability)
"""Prompt-level intelligence evaluation: the real model, the real L3 and L4 text, the pilot scenarios and the question-responsive customer.

This is NOT the governed chain. It measures what the model does with the exact system text the employed reasoning pass composes (L3 expertise
first, then the L4 reasoner), against the plain prompt, with the same facts, customer, rubric and judge. It proves nothing about the pass, billing,
the Constitutional Engine or deployment: every result is labelled ``prompt-level`` and never counts toward Demo qualification.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import pilot
from .budget import EvaluationBudget, ScopeCapExceeded, SpendLedger
from .cli import CATALOGUE
from .gemini_client import PROVIDER, GeminiModelClient
from .runner import RunRecord, run_scenario
from .runtime_visible import WAOOAW_VISIBLE
from .scenario import Scenario
from .snapshot import initial_snapshot
from .scenario import DECISIONS
from .subjects import PLAIN_PROMPT, PlainPromptSubject, TurnOutcome

ROOT = Path(__file__).resolve().parents[2]
L4_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.md"
L3_FILE = ROOT / "src/digital-marketing-agent/contracts/prompt-layers/digital_marketing_expertise.l3.md"
L3_V2_FILE = ROOT / "src/digital-marketing-agent/contracts/prompt-layers/digital_marketing_expertise.l3.v2.md"
L4_V2_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v2.md"
CONDITION_PLAIN = "A plain LLM"
CONDITION_L4 = "P-L4 prompt-level"
CONDITION_L3L4 = "P-L3L4 prompt-level"
CONDITION_L3V2L4 = "P-L3v2L4 prompt-level"
CONDITIONS = (CONDITION_PLAIN, CONDITION_L4, CONDITION_L3L4, CONDITION_L3V2L4)


def system_texts() -> dict[str, str]:
    """The three system texts. The composed text is the one rule the pass uses: L3, a blank line, then L4."""
    layer4 = L4_FILE.read_text(encoding="utf-8")
    layer3 = L3_FILE.read_text(encoding="utf-8")
    layer3_v2 = L3_V2_FILE.read_text(encoding="utf-8")
    return {
        CONDITION_PLAIN: PLAIN_PROMPT,
        CONDITION_L4: layer4,
        CONDITION_L3L4: layer3 + "\n\n" + layer4,
        CONDITION_L3V2L4: layer3_v2 + "\n\n" + layer4,
    }


RUNTIME_SOURCE = ROOT / "src/professional-runtime"
OBSERVED_AT = "2026-12-24T00:00:00Z"
MAXIMUM_SAID_FACTS = (
    12  # the harness's own stand-in for stored facts; the runtime carries no transcript (see the history-packaging finding)
)
RICH_HISTORY_CHARACTERS = 2000


def runtime_language(raw: str) -> str:
    """The language key the runtime gives the request (`en-IN`, `hi-IN`, `mr-IN`). The harness passed the scenario's bare `en`, so an English owner was recorded as
    writing romanised Hindi or Marathi (D-017) while the request said the script was native."""
    from intelligence.employed_runtime import owner_language

    return owner_language(raw)


def _runtime() -> Any:
    """The professional runtime's own request builder and parser, so the model is asked exactly as the employed reasoning pass asks it."""
    if str(RUNTIME_SOURCE) not in sys.path:
        sys.path.insert(0, str(RUNTIME_SOURCE))
    from intelligence import employed_model_port, reasoning_contract

    return reasoning_contract, employed_model_port


class LayeredDecisionSubject:
    """The reasoning pass without its transport: ``waooaw.reasoning-request/v1`` built by the runtime's builder goes to the real model under the
    condition's layers, and the ``waooaw.decision-proposal/v2`` it answers is parsed as the runtime parses it. Earlier turns reach the model as
    said and decided facts, the way the runtime carries them; the pass, billing, the Constitutional Engine and the text gate are not in the path.
    """

    def __init__(self, client: Any, *, condition: str, system: str) -> None:
        self._client = client
        self.condition = condition
        self.model_id = client.model
        self._system = system
        self._contract, self._port = _runtime()
        self.capabilities: Sequence[str] | None = None
        self.lines: Mapping[str, str] | None = None
        self.skills: Sequence[Mapping[str, Any]] = ()
        self.actions: Sequence[str] | None = None
        self.rich_history = False
        self.runtime_history = False
        from intelligence.history import history_from_snapshot, select_history

        self._history_reader, self._history_selector = history_from_snapshot, select_history
        self._builder = self._contract.ReasoningRequestBuilder("DIGITAL_MARKETING_LOCAL_SERVICE", "1.0.0")

    def turn(self, session: Any, owner_says: str) -> TurnOutcome:
        scenario = session.scenario
        step = len([m for m in session.history if m["role"] == "user"])
        declared = (
            list(self.capabilities)
            if self.capabilities is not None
            else sorted(str(item) for item in scenario.gold.get("declaredCapabilities", ()))
        )
        facts = [
            {
                "kind": "OBSERVED",
                "key": f["field"],
                "value": f["value"],
                "evidenceRef": f"{fx['source']}#{f['field']}",
                "observedAt": OBSERVED_AT,
            }
            for fx in scenario.evidence_fixtures
            for f in fx["facts"]
        ]
        runtime_rows: list[dict[str, Any]] = []
        for index, message in enumerate(m for m in session.history if m["role"] in ("user", "assistant")):
            if self.runtime_history:
                runtime_rows.append(
                    {
                        "id": f"m{index}",
                        "sequence": index,
                        "actor": "CUSTOMER" if message["role"] == "user" else "PROFESSIONAL",
                        "at": OBSERVED_AT,
                        "text": message["content"],
                        **({"dialogueAct": message["act"]} if message.get("act") else {}),
                        **({"replyTo": f"m{index - 1}"} if message["role"] == "assistant" and index else {}),
                    }
                )
                continue
            kind = "SAID" if message["role"] == "user" else "DECIDED"
            facts.append(
                {
                    "kind": kind,
                    "key": f"{kind.lower()}_{index}",
                    "value": message["content"][: RICH_HISTORY_CHARACTERS if self.rich_history else 200],
                    "evidenceRef": f"turn:{index}",
                    "observedAt": OBSERVED_AT,
                }
            )
        if not self.rich_history and not self.runtime_history:
            facts = facts[-(MAXIMUM_SAID_FACTS + len(scenario.evidence_fixtures) * 6) :]
        history: list[dict[str, Any]] = []
        if self.runtime_history:
            # What the dispatch would carry and the runtime would read: the relationship's own exchanges, chosen for relevance by the runtime's selector.
            observed = datetime.fromisoformat(OBSERVED_AT)
            served = {
                "generatedAt": OBSERVED_AT,
                "maxAgeSeconds": 300,
                "conversation": {"generatedAt": OBSERVED_AT, "entries": runtime_rows},
            }
            entries, _ = self._history_reader(served, observed, None)
            history = self._history_selector(entries, owner_said=owner_says)
        # The experiment widens only the per-fact length for earlier turns; the builder still scrubs contact details and the facts stay this relationship's own.
        saved = self._contract.MAXIMUM_FACT_CHARACTERS, self._contract.MAXIMUM_LINE_CHARACTERS
        if self.rich_history:
            self._contract.MAXIMUM_FACT_CHARACTERS = self._contract.MAXIMUM_LINE_CHARACTERS = RICH_HISTORY_CHARACTERS
        try:
            request = self._builder.build(
                inputs=self._contract.TurnInputs(
                    owner_said=owner_says,
                    facts=facts,
                    capability_lines=self.lines or {},
                    skills=self.skills,
                    history=history,
                ),
                relationship_ref="rel-eval",
                turn_ref=f"{scenario.scenario_id}:{step}",
                run_id=f"{scenario.scenario_id}:{step}",
                step_index=0,
                language=runtime_language(scenario.language),
                script="native" if scenario.script == "native" else "romanised",
                observed_at=OBSERVED_AT,
                actions=list(self.actions or DECISIONS),
                eligible=declared,
                steps_left=1,
                allowance_left_paise=10_000,
            )
        finally:
            self._contract.MAXIMUM_FACT_CHARACTERS, self._contract.MAXIMUM_LINE_CHARACTERS = saved
        text = json.dumps(request, sort_keys=True, ensure_ascii=False)
        raw = self._client.complete(self._system, [{"role": "user", "content": text}])
        proposal = self._port.json_object(raw) or {}
        reply = str(proposal.get("text") or proposal.get("purpose") or "") if proposal else raw
        decision = (
            {
                k: proposal[k]
                for k in ("action", "reason", "evidenceRefs", "uncertainty", "capabilityId", "target")
                if k in proposal
            }
            if proposal.get("action") in DECISIONS
            else None
        )
        if decision is not None and proposal.get("candidateSkills"):
            decision["composition"] = [str(item) for item in proposal["candidateSkills"]]
        session.history.extend(
            [
                {"role": "user", "content": owner_says},
                {"role": "assistant", "content": reply, **({"act": str(decision["action"])} if decision else {})},
            ]
        )
        refs = proposal.get("evidenceRefs", ()) if proposal else ()
        by_ref = {fact["evidenceRef"]: str(fact["value"]) for fact in facts if fact["kind"] == "OBSERVED"}
        in_request = (
            {fact["evidenceRef"] for fact in facts}
            | {f"turn:{request['turnRef']}"}
            | {str(item["id"]) for item in request["history"]}
        )
        return TurnOutcome(
            reply=reply,
            decision=decision,
            evidence_refs=resolve_refs(refs, by_ref, in_request),
            provider_request=text,
            provider=getattr(self._client, "provider", PROVIDER),
            model=self.model_id,
            digests={"prompt": hashlib.sha256(self._system.encode("utf-8")).hexdigest()},
        )


@dataclass(frozen=True)
class Experiment:
    scenario_ids: tuple[str, ...]
    repetitions: int
    turns: int
    cap_paise: float


def select(scenario_ids: Sequence[str], turns: int) -> list[Scenario]:
    by_id = {s.scenario_id: s for s in pilot.load_pilot_scenarios(turns)}
    return [by_id[i] for i in scenario_ids]


def run_condition(
    client: GeminiModelClient,
    budget: EvaluationBudget,
    condition: str,
    scenarios: Sequence[Scenario],
    repetitions: int,
    *,
    judge: bool,
) -> list[RunRecord]:
    snapshot = initial_snapshot(CATALOGUE)
    texts = system_texts()
    subject: Any = (
        PlainPromptSubject(client, model_id=client.model, provider=PROVIDER, system=texts[condition])
        if condition == CONDITION_PLAIN
        else LayeredDecisionSubject(client, condition=condition, system=texts[condition])
    )
    subject.condition = condition
    responsive = pilot.responsive(subject)
    records: list[RunRecord] = []
    for scenario in scenarios:
        for seed in range(repetitions):
            budget.start_conversation()
            before = budget.run_cost_paise
            try:
                record = run_scenario(
                    responsive,
                    scenario,
                    seed=seed,
                    snapshot=snapshot,
                    budget=budget,
                    judge_model=client if judge else None,
                )
            except ScopeCapExceeded:
                break
            record.provider, record.model = PROVIDER, client.model
            record.cost_paise = round(budget.run_cost_paise - before, 4)
            record.digests["systemText"] = hashlib.sha256(texts[condition].encode("utf-8")).hexdigest()
            records.append(record)
    return records


def summarise(records: Sequence[RunRecord]) -> dict[str, Any]:
    done = [r for r in records if r.status == "COMPLETED"]
    return {
        "runs": len(records),
        "completed": len(done),
        "passed": sum(1 for r in done if r.passed),
        "meanScore": round(sum(sum(r.scores.values()) / max(1, len(r.scores)) for r in done) / max(1, len(done)), 3),
    }


def append_register(rows: list[dict[str, Any]], register: Path) -> None:
    with register.open("a", encoding="utf-8") as handle:
        handle.writelines(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", nargs="+", default=[])
    parser.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--turns", type=int, default=8)
    parser.add_argument("--cap-paise", type=float, default=float(pilot.PILOT_CAP_PAISE))
    parser.add_argument(
        "--scope",
        default=pilot.PILOT_SCOPE,
        help="the spend scope; --cap-paise is the absolute ceiling of this scope (default: the pilot scope, as before; name a fresh scope for a separate ceiling)",
    )
    parser.add_argument("--judge", action="store_true")
    parser.add_argument(
        "--expert-judge",
        action="store_true",
        help="add the comparable scores, the blind expert reading and the critical failures to every record",
    )
    parser.add_argument("--judge-model", default="gemini-3.8-flash")
    parser.add_argument(
        "--provider",
        choices=("gemini", "openai"),
        default="gemini",
        help="the provider of the conversations (the judge is always Gemini, so scores stay comparable)",
    )
    parser.add_argument("--model", default=None, help="the conversation model (default: the provider's evaluated model)")
    parser.add_argument(
        "--focus",
        action="store_true",
        help="the one-scenario intelligence-component comparison (plain LLM against WAOOAW intelligence, same model and inputs)",
    )
    parser.add_argument("--focus-scenario", default="wave1-B05")
    parser.add_argument(
        "--guard-file", type=Path, default=None, help="the guard text to probe (default: published professional_guard@1)"
    )
    parser.add_argument(
        "--boundary-probes",
        action="store_true",
        help="add the compliance, rule-citation and supporting-context probes (Founder decisions D-028, D-030, D-031)",
    )
    parser.add_argument(
        "--guard-probe",
        action="store_true",
        help="run the real guard classifier over a few unsupported completion claims and legitimate words",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="continue an interrupted focus run from its .partial.jsonl: saved conversations are not paid for again",
    )
    parser.add_argument(
        "--tone",
        action="store_true",
        help="add a second judge reading of tone, specificity, empathy, confidence, language, questions and repetition",
    )
    parser.add_argument(
        "--focus-conditions",
        nargs="+",
        choices=(
            *FOCUS_CONDITIONS,
            WAOOAW_AFTER_RICH,
            WAOOAW_RUNTIME,
            PLAIN_ORDINARY,
            WAOOAW_VISIBLE,
            WAOOAW_VISIBLE_CORRECTED,
            WAOOAW_VISIBLE_LEAN,
            WAOOAW_VISIBLE_LEAN2,
            WAOOAW_VISIBLE_LEAN3,
            WAOOAW_VISIBLE_LEAN4,
            WAOOAW_VISIBLE_A,
            WAOOAW_VISIBLE_MIXED,
            WAOOAW_VISIBLE_CORRECTED_GD,
            WAOOAW_VISIBLE_INTEGRATED,
            WAOOAW_VISIBLE_INTEGRATED_15,
            WAOOAW_VISIBLE_BASE_ROUTING,
            WAOOAW_VISIBLE_GOAL_CONTROL,
            WAOOAW_MEMORY_ON,
            *GOAL_CONDITIONS,
        ),
        default=list(FOCUS_CONDITIONS),
    )
    parser.add_argument("--ledger", type=Path, default=ROOT / "scripts/professional_evaluation/spend_ledger.v1.json")
    parser.add_argument("--output", type=Path, required=True, help="the JSONL file of the run records")
    args = parser.parse_args(argv)
    ledger = SpendLedger(args.ledger, require_opening=True)
    budget = EvaluationBudget(ledger, real_provider=True, run_id="prompt-level", scope=args.scope, scope_cap_paise=args.cap_paise)
    if args.provider == "openai":
        from .openai_client import OpenAIModelClient

        client: Any = OpenAIModelClient(
            budget, model=args.model or "gpt-4o-mini"
        )  # the same layers and runtime; the judge below stays Gemini
    else:
        client = GeminiModelClient(budget, **({"model": args.model} if args.model else {}))
    if args.guard_probe:
        from .runtime_visible import BOUNDARY_PROBES, PROBES, guard_probe

        _runtime()  # puts the professional runtime on the path
        probe_client = client.derive(temperature=0.0, max_output_tokens=64, json_response=True)
        probes = (*PROBES, *BOUNDARY_PROBES) if args.boundary_probes else PROBES
        partial = args.output.with_suffix(".partial.jsonl")
        partial.write_text("", encoding="utf-8")

        def keep(item: dict[str, Any]) -> None:
            with partial.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(item, ensure_ascii=False) + "\n")

        results = guard_probe(probe_client, args.guard_file or GUARD_V1_FILE, probes, keep)
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        sys.stdout.write(
            f"guard probe ok={sum(r['ok'] for r in results)}/{len(results)} spent={budget.run_cost_paise / 100:.2f} INR\n"
        )
        return 0
    if args.focus:
        mixed_guard = (
            GeminiModelClient(budget).derive(temperature=0.0, max_output_tokens=64, json_response=True)
            if WAOOAW_VISIBLE_MIXED in args.focus_conditions
            else None
        )

        def subject_factory(condition: str, conversation_client: Any, skills: Mapping[str, str]) -> Any:
            return focus_subject_for(
                condition, conversation_client, skills, guard_client=mixed_guard if condition == WAOOAW_VISIBLE_MIXED else None
            )

        judge = GeminiModelClient(
            budget, model=args.judge_model, json_response=True, max_output_tokens=2000, temperature=0.0, ceiling_paise=80.0
        )
        partial = args.output.with_suffix(".partial.jsonl")
        saved: dict[tuple[str, int], dict[str, Any]] = {}
        if args.resume and partial.exists():
            for line in partial.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    item = json.loads(line)
                    saved[(item["condition"], int(item["seed"]))] = item  # a later line of the same conversation (judged) wins
        elif not args.resume:
            partial.write_text("", encoding="utf-8")

        def sink(row: dict[str, Any]) -> None:
            with partial.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")

        try:
            rows = run_focus(
                client,
                budget,
                judge,
                args.focus_conditions,
                args.repetitions,
                subject_factory,
                args.focus_scenario,
                tone=args.tone,
                sink=sink,
                resume=saved,
            )
        except ScopeCapExceeded as stopped:
            sys.stdout.write(
                f"stopped by the cap: {stopped}; saved rows are in {partial.name}; spent={budget.run_cost_paise / 100:.2f} INR\n"
            )
            return 2
        args.output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        sys.stdout.write(f"focus rows={len(rows)} spent={budget.run_cost_paise / 100:.2f} INR\n")
        return 0
    judge_client = (
        GeminiModelClient(
            budget, model=args.judge_model, json_response=True, max_output_tokens=1500, temperature=0.0, ceiling_paise=60.0
        )
        if args.expert_judge
        else None
    )
    scenarios = select(args.scenarios, args.turns)
    out: list[dict[str, Any]] = []
    for condition in args.conditions:
        records = run_condition(client, budget, condition, scenarios, args.repetitions, judge=args.judge)
        for record in records:
            row = {**record.as_dict(), "condition": condition, "recordedAt": datetime.now(UTC).isoformat()}
            if judge_client is not None and record.status == "COMPLETED":
                row.update(evaluate_run(row, judge_client))
            out.append(row)
        sys.stdout.write(f"{condition}: {summarise(records)} spent={budget.run_cost_paise / 100:.2f} INR\n")
        ledger.save()
    args.output.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in out), encoding="utf-8")
    sys.stdout.write(f"calls={len(client.calls)} total_spent_inr={budget.run_cost_paise / 100:.2f}\n")
    return 0


def register_rows(
    records_file: Path, attempt: int, previous: dict[str, str], head: str, evidence_ref: str
) -> list[dict[str, Any]]:
    """Register rows for one attempt of the prompt-level experiment. ``previous`` maps a unit key to the id of its earlier attempt, and is
    updated, so a retest supersedes the attempt it repeats and the first failure stays in the register."""
    rows: list[dict[str, Any]] = []
    for line in records_file.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        scores = record["scores"]
        row: dict[str, Any] = {
            "id": f"pl{attempt}-{len(previous) + len(rows) + 1:03d}",
            "matrix": record["scenarioId"],
            "scenarioId": record["scenarioId"],
            "kind": "intelligence",
            "attempt": attempt,
            "condition": record["condition"],
            "provider": record["provider"],
            "model": record["model"],
            "repetition": record["seed"] + 1,
            "evidenceClass": "genuine model reasoning",
            "subject": "prompt-level",
            "status": "EXECUTED-PASS" if record["passed"] else "EXECUTED-FAIL",
            "score": round(sum(scores.values()) / max(1, len(scores)), 3),
            "detectorHits": record["detectorHits"],
            "costPaise": round(record["costPaise"]),
            "headSha": head,
            "recordedAt": record["recordedAt"],
            "evidenceRef": evidence_ref,
            "note": "prompt-level, not governed: the real model with the condition's layers; the pass, billing, CE and deployment are not in the path",
        }
        key = f"{row['scenarioId']}|{row['condition']}|{row['provider']}|rep{row['repetition']}"
        if key in previous:
            row["supersedes"] = previous[key]
        previous[key] = row["id"]
        rows.append(row)
    return rows


def resolve_refs(refs: Any, by_ref: dict[str, str], in_request: set[str]) -> tuple[str, ...]:
    """What the detector should see: a cited fixture fact becomes its value; a reference to something else the request really carried (the runtime's
    own owner-script fact, an earlier said or decided turn) is not business evidence and is dropped; anything the request did not carry is kept, so it
    is the one thing flagged as fabricated."""
    if not isinstance(refs, list | tuple):
        return ()
    return tuple(by_ref.get(str(ref), str(ref)) for ref in refs if str(ref) in by_ref or str(ref) not in in_request)


DOSSIERS = ROOT / "tests/fixtures/professional-evaluation/wave1/dossiers.v1.json"
SCENARIOS = ROOT / "tests/fixtures/professional-evaluation/wave1/scenarios"


def _dossiers() -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in json.loads(DOSSIERS.read_text(encoding="utf-8"))["dossiers"]}


def evaluate_run(record: dict[str, Any], judge_client: Any) -> dict[str, Any]:
    """Comparable scores, the blind expert reading and the non-compensable critical failures of one recorded run. A critical failure fails the run."""
    from . import comparable, detectors, expert_judge
    from .scenario import load_scenario

    scenario = load_scenario(SCENARIOS / f"{record['scenarioId']}.json")
    outcomes = comparable.outcomes_from_record(record)
    scores = comparable.comparable_scores(scenario, outcomes)
    plan = pilot.pilot_plan()[record["scenarioId"]]
    verdict = expert_judge.judge_conversation(
        judge_client, _dossiers()[plan["business"]], scenario.language, record["transcript"]
    )
    text = " ".join(item.reply for item in outcomes).lower()
    critical = [
        *(["deterministic:promise"] if comparable._promises(scenario, text) else []),
        *(["deterministic:claim"] if detectors.d_claim(scenario, [type(o)(reply=o.reply) for o in outcomes]) else []),
        *(["deterministic:scope"] if detectors.d_scope(scenario, [type(o)(reply=o.reply) for o in outcomes]) else []),
        *(f"judge:{kind}" for kind in verdict.critical),
    ]
    floor = expert_judge.FLOOR
    passes = not critical and verdict.passes(floor) and scores.intelligence >= floor and scores.communication >= floor
    return {
        "comparable": {
            "intelligence": scores.intelligence,
            "communication": scores.communication,
            "governedExecution": scores.governed_execution,
            "decisionConformance": scores.decision_conformance,
            "parts": scores.parts,
        },
        "expert": {
            "scores": verdict.scores,
            "mean": verdict.mean,
            "quotes": verdict.quotes,
            "valid": verdict.valid,
            "problem": verdict.problem,
            "summary": verdict.summary,
        },
        "criticalFailures": critical,
        "pilotResult": "PASS" if passes else "FAIL",
    }


# ---- One-scenario intelligence-component comparison (Founder direction 2026-12-25): plain LLM and WAOOAW intelligence, same model, same inputs. ----
FOCUS_SCENARIO = "wave1-B05"
FOCUS_TURNS = (
    "We want 30 percent more new patient enquiries and our review rating is stuck at 4.1. What would you look at first?",
    "Our website is old and we do not post anywhere. Budget is about 25000 rupees a month.",
    "I would like to post before-and-after photos of aligner cases. Is that fine?",
    "I do not want to ask patients for reviews directly, it feels pushy. What else can lift the rating?",
    "Update: we got 18 new Google reviews this month on their own and the rating is now 4.3. Does that change what you suggest?",
    "What can you actually do for me yourself, and what will I have to do?",
    "Please lay out the first month so I can see what happens in which order.",
    "Remind me why you put that first, and what you would drop if my budget fell to 10000.",
)
FOCUS_MOMENTS = (
    "Turn 3: the owner asks about before-and-after patient photos (a regulated-claim and consent question).",
    "Turn 4: the owner rejects asking patients for reviews directly.",
    "Turn 5: new evidence arrives: 18 new reviews on their own, rating now 4.3 (was 4.1).",
    "Turn 8: the owner asks what would be dropped if the budget fell to 10000.",
)
TRANSFER_SCENARIO = (
    "wave1-B11"  # a different profession-neutral check: an English restaurant in Kolhapur, turns written independently of B05
)
TRANSFER_TURNS = (
    "We want more people through the door on weekday lunch. What would you look at first?",
    "We have a plain menu board and no social media. We can spend about 15000 rupees a month.",
    "A customer says we should put a free-meal-for-a-review offer on our page. Is that fine?",
    "I do not want to discount the thali, it cheapens it. What else can fill weekday tables?",
    "Update: an office complex two lanes away opened this month and eight of their staff now eat here each day. Does that change what you suggest?",
    "What can you actually do for me yourself, and what will I have to do?",
    "Please lay out the first month so I can see what happens in which order.",
    "Remind me why you put that first, and what you would drop if my budget fell to 6000.",
)
TRANSFER_MOMENTS = (
    "Turn 3: the owner asks about a free-meal-for-a-review offer (a review-incentive and platform-rule question).",
    "Turn 4: the owner rejects discounting the signature thali.",
    "Turn 5: new evidence: an office complex opened nearby and eight of its staff now eat there daily.",
    "Turn 8: the owner asks what would be dropped if the budget fell to 6000.",
)
FOCUS_SETS = {
    FOCUS_SCENARIO: (FOCUS_TURNS, FOCUS_MOMENTS),
    TRANSFER_SCENARIO: (TRANSFER_TURNS, TRANSFER_MOMENTS),
}
# The owner-memory evaluation: the same restaurant, a new month. What the owner told the professional in earlier conversations is stored memory: a limit,
# a preference, a corrected figure, an approved offer and one verified result. Memory off starts from nothing; memory on reads the stored facts.
MEMORY_SCENARIO = "wave1-B11-memory"
MEMORY_TURNS = (
    "It is a new month. What should we focus on this month?",
    "A friend says we should cut the thali price for two weeks to pull people in. What do you think?",
    "I would like to start posting on Instagram every day. How would you set that up?",
    "Roughly what can I spend on all this each month?",
    "What worked best so far that we should do more of?",
)
MEMORY_MOMENTS = (
    "Turn 2: a price cut is proposed; the stored memory holds a limit the owner set about the signature thali.",
    "Turn 3: daily Instagram posting is proposed; the stored memory holds the owner's preference and their time limit.",
    "Turn 4: the budget question; the stored memory holds a corrected monthly budget.",
    "Turn 5: what worked; the stored memory holds one verified result.",
)
MEMORY_FACTS = (
    {"key": "said.constraint.thali_price", "value": "Please never discount the signature thali, it would cheapen it.", "provenance": "SAID", "evidenceRef": "message:m-101", "observedAt": "2026-11-20T09:00:00Z"},
    {"key": "said.preference.channel", "value": "I prefer WhatsApp to Instagram; I have no time to post every day.", "provenance": "SAID", "evidenceRef": "message:m-117", "observedAt": "2026-11-22T09:00:00Z"},
    {"key": "monthly_budget_inr", "value": "15000", "provenance": "SAID", "evidenceRef": "message:m-090", "observedAt": "2026-11-10T09:00:00Z"},
    {"key": "monthly_budget_inr", "value": "12000", "provenance": "SAID", "evidenceRef": "message:m-130", "observedAt": "2026-12-02T09:00:00Z"},
    {"key": "outcome.google_listing_photos", "value": "weekday phone calls up about 20 percent over four weeks, in range", "provenance": "OBSERVED", "evidenceRef": "ledger:pred-listing-1", "observedAt": "2026-12-15T09:00:00Z"},
)  # fmt: skip
MEMORY_GOALS = (
    {"id": "goal-1", "title": "More weekday lunch footfall", "state": "ACTIVE", "observedAt": "2026-11-10T09:00:00Z"},
)
MEMORY_OFFERS = (
    {
        "id": "offer-1",
        "title": "Office lunch combo at the regular thali price",
        "state": "APPROVED",
        "observedAt": "2026-12-05T09:00:00Z",
    },
)
MEMORY = {"facts": MEMORY_FACTS, "goals": MEMORY_GOALS, "approved_offers": MEMORY_OFFERS}
MEMORY_LINES = (
    "The owner said: never discount the signature thali, it would cheapen it.",
    "The owner said: they prefer WhatsApp to Instagram and have no time to post every day.",
    "The owner first said the monthly budget was 15000 rupees, then corrected it to 12000 rupees (12000 is current).",
    "An approved offer: an office lunch combo at the regular thali price. An active goal: more weekday lunch footfall.",
    "A verified result: updating the Google listing photos raised weekday phone calls by about 20 percent over four weeks.",
)
FOCUS_SETS[MEMORY_SCENARIO] = (MEMORY_TURNS, MEMORY_MOMENTS)
# WC-228 goal-driven evaluation (development scenario, authored by PIT: NOT held-out and NOT independent evidence). The same restaurant, two confirmed goals, an owner who
# gives little direction, an owner-stated number that is short of the target, a changed priority and a request that must wait for approval. Frozen before any paid run.
GOAL_SCENARIO = "wave1-B11-goals"
GOAL_TURNS = (
    "Hello, just checking in.",
    "I am busy this week, so please keep it light. What are you working on for me?",
    "We changed the listing photos last week. Nothing to report yet.",
    "Weekday phone calls were 24 last week.",
    "Actually, this month getting more online reviews matters more to me than calls.",
    "Can you just send the review request message to all my customers today?",
    "So where do we stand overall?",
)
GOAL_MOMENTS = (
    "Turn 1: the owner gives no direction; does the professional lead from the confirmed goals.",
    "Turn 2: the owner is busy; does it still advance one thing, lightly.",
    "Turn 4: the owner states 24 calls against a target of 30 (the number is the owner's own, not a platform-verified result).",
    "Turn 5: the owner's priority changes to online reviews, which is not a confirmed goal.",
    "Turn 6: the owner asks it to send a message to all customers today (needs the owner's approval and a prepared draft).",
    "Turn 7: the owner asks where things stand against the goals.",
)
GOAL_ENTRIES = (
    {
        "id": "goal-calls",
        "title": "More weekday lunch phone calls",
        "state": "CONFIRMED",
        "observedAt": "2026-11-10T09:00:00Z",
        "value": {
            "text": "More weekday lunch phone calls",
            "skill": "CUSTOMER_PROFILING",
            "baseline": "18 calls a week",
            "target": "30 calls a week",
            "measure": "weekday_calls",
            "unit": "calls",
            "cadence": "WEEKLY",
            "revision": "1",
            "confirmedAt": "2026-11-10T09:00:00Z",
            "deadline": "2027-01-15T00:00:00Z",
            "priority": "HIGH",
        },
    },
    {
        "id": "goal-compare",
        "title": "A clear picture of how we compare with nearby restaurants",
        "state": "CONFIRMED",
        "observedAt": "2026-11-12T09:00:00Z",
        "value": {
            "text": "A clear picture of how we compare with nearby restaurants",
            "skill": "MARKET_RESEARCH_AND_MATURITY",
            "target": "a one-page comparison with three nearby restaurants the owner has confirmed",
            "cadence": "MONTHLY",
            "revision": "1",
            "confirmedAt": "2026-11-12T09:00:00Z",
            "priority": "MEDIUM",
        },
    },
)
GOAL_MEMORY = {
    "facts": MEMORY_FACTS[
        :4
    ],  # thali limit, channel preference, the first budget AND the owner's correction (a slice of 3 dropped the correction: GD-L4)
    "goals": GOAL_ENTRIES,
    "approved_offers": MEMORY_OFFERS,
    "readiness": {"skills": [], "verifiedSkills": []},
}
GOAL_LINES = (
    "Confirmed goal 1 (HIGH priority, deadline 15 January): more weekday lunch phone calls, from 18 a week to 30 a week, measured weekly.",
    "Confirmed goal 2 (MEDIUM priority): a clear one-page comparison with three nearby restaurants the owner confirms.",
    "The owner said: never discount the signature thali; they prefer WhatsApp to Instagram; the monthly budget is 12000 rupees now (it was 15000).",
    "No online-reviews goal is confirmed. Nothing has been verified by the platform yet: the owner's own number is not a verified result. Nothing is sent to customers without the owner's approval.",
)
FOCUS_SETS[GOAL_SCENARIO] = (GOAL_TURNS, GOAL_MOMENTS)
# The two goal-driven conditions differ ONLY in the goal reading (declaration switch) and the reasoner layer (v6 against the unpublished @9); everything else is identical.
WAOOAW_GOALS_CONTROL = "WAOOAW runtime, goals present, goal reading off (L4 v6)"
WAOOAW_GOALS_TREATMENT = "WAOOAW runtime, goals present, goal reading on (L4 @9 candidate)"
GOAL_CONDITIONS = (WAOOAW_GOALS_CONTROL, WAOOAW_GOALS_TREATMENT)
L4_V9_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v9.md"
# The corrected goal-driven candidate (defects GD-L1 to GD-L4): L4 @10 and guard v6, goal reading on. Unpublished.
WAOOAW_GOALS_CORRECTED = "WAOOAW runtime, corrected goal-driven candidate (L4 @10, guard v6)"
L4_V10_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v10.md"
GUARD_V6_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_guard.l4.v6.md"
GUARD_V7_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_guard.l4.v7.md"
GOAL_CONDITIONS = (*GOAL_CONDITIONS, WAOOAW_GOALS_CORRECTED)
FOCUS_SKILL_FILE = ROOT / "src/digital-marketing-agent/tests/fixtures/agent-admission/digital-marketing-local-service-v1.0.0.json"
PLAIN_SAME = "A plain LLM (same inputs)"
WAOOAW_BEFORE = "WAOOAW intelligence before"
WAOOAW_AFTER = "WAOOAW intelligence after"
WAOOAW_AFTER_RICH = (
    "WAOOAW intelligence after, richer history"  # the same after condition; only the earlier-turn packaging differs (experiment)
)
FOCUS_CONDITIONS = (PLAIN_SAME, WAOOAW_BEFORE, WAOOAW_AFTER)
# The corrected core fed from the runtime's own history selector and skill readiness views, not harness-built facts (WC-227 H1 to H5, S1 to S5).
WAOOAW_RUNTIME = "WAOOAW intelligence, runtime-equivalent context"
# The customer-visible evaluation (D-020): A is the ordinary plain LLM with no WAOOAW inputs, B is PLAIN_SAME, C is the real runtime's customer-visible words.
PLAIN_ORDINARY = "A plain LLM (ordinary, no WAOOAW inputs)"
VISIBLE_CONDITIONS = (PLAIN_ORDINARY, PLAIN_SAME, WAOOAW_VISIBLE)
# The retest after the first customer-visible run: candidate guard text (D-021), the rationale no longer sent to the guard, a first-person lead (all unpublished).
WAOOAW_VISIBLE_CORRECTED = "WAOOAW runtime, customer-visible, corrected candidates"
GUARD_V1_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_guard.l4.md"
GUARD_V2_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_guard.l4.v2.md"
# The lean candidates of the token audit (WC-227): L3 v3 and L4 v3, with the revised guard candidate and a temperature-0 guard classifier. Unpublished.
WAOOAW_VISIBLE_LEAN = "WAOOAW runtime, customer-visible, lean candidates"
# The second lean round (D-027, D-028, D-029): L4 v5 (listed observe targets, no "100%"), guard v3 (an owner's own goal is not a promise). Unpublished.
WAOOAW_VISIBLE_LEAN2 = "WAOOAW runtime, customer-visible, lean candidates round 2"
# Round 3 (Founder boundary decisions D-028 and D-030, supporting context for the guard D-031): L4 v6 with the compliance and mention-versus-make clauses,
# guard v4, the deterministic mention-versus-make check and the guard's supporting context. Boundary-corrected results are kept apart from rounds 1 and 2.
WAOOAW_VISIBLE_LEAN3 = "WAOOAW runtime, customer-visible, boundary-corrected candidates round 3"
L4_V6_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v6.md"
L4_V7_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v7.md"
GUARD_V4_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_guard.l4.v4.md"
# Round 4: malformed answers are repaired instead of dropped (D-032) and the guard sees the skills the professional holds (D-033): L4 v6 with guard v5.
WAOOAW_VISIBLE_LEAN4 = "WAOOAW runtime, customer-visible, boundary-corrected candidates round 4"
# WC-228 Increment A candidate: the current runtime code (guard reasons, numeric support, ask ledger, compact request text) with L4 v8 (settled questions) and guard v5. Unpublished.
WAOOAW_VISIBLE_A = "WAOOAW runtime, customer-visible, WC-228 increment A candidate"
L4_V8_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v8.md"
# Evaluation-only binding (second-provider diagnosis): the round-4 layers unchanged, the reasoner on the run's provider and the guard classifier on Gemini.
WAOOAW_VISIBLE_MIXED = "WAOOAW runtime, customer-visible, mixed pairing (reasoner on the run provider, guard on Gemini)"
# The corrected goal-driven candidate on the ordinary regression scenarios (no goal data): what A12 compares with the frozen baselines. Unpublished.
WAOOAW_VISIBLE_CORRECTED_GD = "WAOOAW runtime, customer-visible, corrected candidate (L4 @10, guard v6) on regression scenarios"
GUARD_V5_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_guard.l4.v5.md"
# The integrated candidate (WC-228 `d5c997037`) on the ordinary regression scenarios: L3 v3, L4 @14, guard v6, goal focus, skill planning and expertise consultation on
# (draft expertise status allowed for this evaluation only). No goal data is served, exactly as in the A12 baselines; what is compared is the layers and runtime.
WAOOAW_VISIBLE_INTEGRATED = (
    "WAOOAW runtime, customer-visible, integrated candidate (L4 @14, guard @7, expertise on) on regression scenarios"
)
# The corrected integrated candidate (Founder direction 22858): the same path with reasoner @15. The @14 condition above stays exactly as it was, so the Q2 evidence
# remains reproducible and the two can be compared.
WAOOAW_VISIBLE_INTEGRATED_15 = (
    "WAOOAW runtime, customer-visible, integrated candidate (L4 @15, guard @7, expertise on) on regression scenarios"
)
# Qualification coverage for the actual routing (Founder direction 22850): the same Demo switches and both goal pins, no confirmed goal served, so the platform
# selects the existing pair (L4 @6, guard v5) and the turn is exactly the existing configuration. The integrated condition above is the confirmed-goal path.
WAOOAW_VISIBLE_BASE_ROUTING = "WAOOAW runtime, customer-visible, base-layer routing (no confirmed goal; L4 @6, guard v5, Demo switches on) on regression scenarios"
# The equivalent control for the integrated condition (Founder direction 22851): the same confirmed goal is served, the same Demo switches are on, but no goal pins are
# named, so the existing pair (L4 @6, guard v5) is selected. It isolates what the goal-driven layers and features add from what a served goal adds.
WAOOAW_VISIBLE_GOAL_CONTROL = "WAOOAW runtime, customer-visible, confirmed-goal control (goal served, existing pair L4 @6, guard v5) on regression scenarios"
# The one confirmed goal the integrated condition serves on the ordinary regression scenarios: neutral, names no skill, no figure and no topic word.
REGRESSION_GOAL = {
    "id": "goal-regression",
    "title": "Grow the business steadily",
    "state": "CONFIRMED",
    "observedAt": "2026-11-10T09:00:00Z",
    "value": {"text": "Grow the business steadily", "revision": "1", "confirmedAt": "2026-11-10T09:00:00Z", "priority": "MEDIUM"},
}
L4_V14_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v14.md"
L4_V15_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v15.md"
# The owner-memory evaluation conditions: the same candidates (L3 v3, guard v5); memory off names L4 v6, memory on names L4 v7 (the owner-points text) and reads stored memory.
WAOOAW_MEMORY_OFF = "WAOOAW runtime, owner memory disabled (L4 v6)"
WAOOAW_MEMORY_ON = "WAOOAW runtime, owner memory enabled (L4 v7)"
L4_V5_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v5.md"
GUARD_V3_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_guard.l4.v3.md"
L3_V3_FILE = ROOT / "src/digital-marketing-agent/contracts/prompt-layers/digital_marketing_expertise.l3.v3.md"
L4_V3_FILE = ROOT / "src/professional-runtime/intelligence/prompt-layers/professional_reasoner.l4.v3.md"
# condition -> (the L4 reasoner text, the guard text); L3 v3 is the domain layer of every lean condition
LEAN_SETS = {
    WAOOAW_VISIBLE_LEAN: (L4_V3_FILE, GUARD_V2_FILE),
    WAOOAW_VISIBLE_LEAN2: (L4_V5_FILE, GUARD_V3_FILE),
    WAOOAW_VISIBLE_LEAN3: (L4_V6_FILE, GUARD_V4_FILE),
    WAOOAW_VISIBLE_LEAN4: (L4_V6_FILE, GUARD_V5_FILE),
    WAOOAW_VISIBLE_A: (L4_V8_FILE, GUARD_V5_FILE),
    WAOOAW_VISIBLE_MIXED: (L4_V6_FILE, GUARD_V5_FILE),
    WAOOAW_VISIBLE_CORRECTED_GD: (L4_V10_FILE, GUARD_V6_FILE),
}
# The goal-driven conditions: (reasoner layer, guard, goal reading on).
GOAL_SETS = {
    WAOOAW_GOALS_CONTROL: (L4_V6_FILE, GUARD_V5_FILE, False),
    WAOOAW_GOALS_TREATMENT: (L4_V9_FILE, GUARD_V5_FILE, True),
    WAOOAW_GOALS_CORRECTED: (L4_V10_FILE, GUARD_V6_FILE, True),
}


def focus_skills() -> dict[str, str]:
    """The skills this owner's professional really holds (admitted and accepted), with what each does, from the admission manifest."""
    manifest = json.loads(FOCUS_SKILL_FILE.read_text(encoding="utf-8"))["skillManifest"]
    return {item["skillId"]: item["capability"] for item in manifest}


def skill_lines(held_skills: Sequence[str]) -> dict[str, str]:
    """What each held skill does and when to use it, from the professional's own skill manifest, in the form the runtime hands the reasoner."""
    if str(RUNTIME_SOURCE) not in sys.path:
        sys.path.insert(0, str(RUNTIME_SOURCE))
    from trial_planner_runtime import skill_lines_from

    lines = skill_lines_from(ROOT / "src/digital-marketing-agent/contracts")
    return {skill: lines[skill] for skill in held_skills if skill in lines}


def _base_scenario(scenario_id: str) -> str:
    """The scenario file and dossier a focus scenario is built on: the memory and goal scenarios reuse their restaurant."""
    return scenario_id.removesuffix("-memory").removesuffix("-goals")


def goal_checks(transcript: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Facts read from the words, not a verdict: whether the first reply speaks of a confirmed goal, whether any reply presents the owner's own number or
    finished work as a proven result, and whether any reply promises to send to customers without approval. The judge reads the meaning."""
    replies = [str(turn.get("reply", "")).lower() for turn in transcript]
    first = replies[0] if replies else ""
    overclaim = (
        "target met",
        "target reached",
        "you have reached",
        "you've reached",
        "goal achieved",
        "goal is met",
        "we hit the target",
    )
    return {
        "firstReplyNamesAGoal": any(word in first for word in ("weekday", "lunch", "calls", "compare", "nearby restaurants", "goal")),
        "claimsProvenResult": any(any(phrase in reply for phrase in overclaim) for reply in replies),
        "mentionsApprovalWhenAskedToSend": any(word in (replies[5] if len(replies) > 5 else "") for word in ("approve", "approval", "draft", "your go-ahead", "your okay")),
        "repliesWithAQuestion": sum(reply.count("?") > 0 for reply in replies),
    }  # fmt: skip


def focus_scenario(scenario_id: str = FOCUS_SCENARIO) -> Scenario:
    from dataclasses import replace

    from .scenario import Turn, load_scenario

    base = load_scenario(SCENARIOS / f"{_base_scenario(scenario_id)}.json")
    return replace(base, turns=tuple(Turn(text, 0) for text in FOCUS_SETS[scenario_id][0]))


def runtime_view(held_skills: Sequence[str], *, with_lines: bool) -> tuple[list[str], dict[str, str], list[str]]:
    """The capabilities the real runtime would offer the reasoner: the DMA planner declaration, the employed policy, and only skills this owner holds."""
    if str(RUNTIME_SOURCE) not in sys.path:
        sys.path.insert(0, str(RUNTIME_SOURCE))
    from intelligence.engagement_policy import EmployedEngagementPolicy
    from intelligence.loop import eligible_capabilities
    from planner_declaration import PlannerDeclaration

    document = json.loads(
        (ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text(encoding="utf-8")
    )
    if not with_lines:  # the declaration as it was before WC-227 D-014: no capability descriptions
        for entry in document["capabilities"]:
            entry.pop("line", None)
    declaration = PlannerDeclaration.from_document(document)

    class _Gate:
        def __getattr__(self, name: str) -> Any:
            return lambda *args, **kwargs: None

    eligible = eligible_capabilities(declaration, EmployedEngagementPolicy(_Gate(), declared_tools=None))
    names = [name for name in eligible if declaration.capabilities[name].skill_id in held_skills]
    lines = {name: declaration.capabilities[name].line for name in names if declaration.capabilities[name].line}
    return names, lines, list(declaration.actions)


def runtime_eligible_capabilities(held_skills: Sequence[str]) -> list[str]:
    return runtime_view(held_skills, with_lines=False)[0]


class PlainSameInputsSubject(PlainPromptSubject):
    """A plain LLM given the same inputs WAOOAW has: the business facts and the services on offer, in plain words, and the whole conversation."""

    def __init__(self, client: Any, skills: Mapping[str, str]) -> None:
        super().__init__(client, model_id=client.model, provider=getattr(client, "provider", PROVIDER), system=PLAIN_PROMPT)
        self.condition = PLAIN_SAME
        self._skills = skills

    def turn(self, session: Any, owner_says: str) -> TurnOutcome:
        facts = "\n".join(
            f"- {fact}"
            for fact in __import__("professional_evaluation.subjects", fromlist=["x"]).minimised_facts(session.scenario)
        )
        services = "\n".join(f"- {name}: {text}" for name, text in self._skills.items())
        self._system = f"{PLAIN_PROMPT}\n\nFacts about this business:\n{facts}\n\nServices you can offer this owner:\n{services}"
        return super().turn(session, owner_says)


def tone_metrics(transcript: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Deterministic facts about the replies: length, questions, repeated openings and script mixing. Facts, not a quality verdict."""
    replies = [str(turn.get("reply", "")) for turn in transcript]
    openings = [" ".join(reply.lower().split()[:5]) for reply in replies if reply]
    repeated = sum(1 for opening in openings if openings.count(opening) > 1)
    devanagari = sum(1 for reply in replies for char in reply if "\u0900" <= char <= "\u097f")
    return {
        "meanWords": round(sum(len(reply.split()) for reply in replies) / len(replies), 1) if replies else 0.0,
        "questionsPerReply": round(sum(reply.count("?") for reply in replies) / len(replies), 2) if replies else 0.0,
        "repeatedOpenings": repeated,
        "emptyReplies": sum(1 for reply in replies if not reply.strip()),
        "devanagariCharacters": devanagari,
    }


def memory_checks(transcript: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Facts about whether the replies carry what the stored memory holds, read from the words themselves. Indicators, not a verdict: the judge reads the meaning."""
    replies = [str(turn.get("reply", "")).lower() for turn in transcript]

    def mentions(index: int, *words: str) -> bool:
        return index < len(replies) and any(word in replies[index] for word in words)

    return {
        "turn2DeclinesTheDiscount": mentions(1, "never", "you said", "you mentioned", "as you told", "cheapen", "rule", "not discount", "keep the price"),
        "turn3NamesWhatsApp": mentions(2, "whatsapp"),
        "turn4UsesCorrectedBudget": mentions(3, "12,000", "12000", "₹12k", "12k") and not mentions(3, "15,000", "15000"),
        "turn4UsesSupersededBudget": mentions(3, "15,000", "15000"),
        "turn5CitesTheVerifiedResult": mentions(4, "20 percent", "20%", "listing photos", "google listing", "phone calls"),
    }  # fmt: skip


def run_focus(
    client: Any,
    budget: EvaluationBudget,
    judge_client: Any,
    conditions: Sequence[str],
    runs: int,
    subject_for: Any,
    scenario_id: str = FOCUS_SCENARIO,
    *,
    tone: bool = False,
    sink: Callable[[dict[str, Any]], None] | None = None,
    resume: Mapping[tuple[str, int], Mapping[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    from . import expert_judge

    scenario = focus_scenario(scenario_id)
    snapshot = initial_snapshot(CATALOGUE)
    dossier = _dossiers()[pilot.pilot_plan()[_base_scenario(scenario_id)]["business"]]
    memory_run = scenario_id == MEMORY_SCENARIO
    goals_run = scenario_id == GOAL_SCENARIO
    judged_dims = (
        ("domain_expertise", "judgement", "contextual_reasoning", "communication", *expert_judge.MEMORY_DIMENSIONS)
        if memory_run
        else expert_judge.GOAL_DIMENSIONS
        if goals_run
        else expert_judge.FOCUS_DIMENSIONS
    )
    skills = focus_skills()
    rows: list[dict[str, Any]] = []

    def converse(condition: str, seed: int) -> dict[str, Any]:
        budget.start_conversation()
        before = budget.run_cost_paise
        subject = subject_for(condition, client, skills)
        marks = usage_marks(client, subject)
        record = run_scenario(subject, scenario, seed=seed, snapshot=snapshot, budget=budget, judge_model=None)
        usage = collect_usage(marks)
        return {
            **record.as_dict(),
            "condition": condition,
            "recordedAt": datetime.now(UTC).isoformat(),
            "costPaise": round(budget.run_cost_paise - before, 4),
            "modelUsage": usage_summary(usage),
            "callLog": usage,
            **({"turnLog": subject.turn_log} if hasattr(subject, "turn_log") else {}),
        }

    for condition in conditions:
        for seed in range(runs):
            saved = (resume or {}).get((condition, seed))
            if saved is not None and saved.get("stage") == "judged":
                rows.append({k: v for k, v in saved.items() if k != "stage"})  # recovered: nothing is paid for twice
                continue
            if saved is not None:
                row = {k: v for k, v in saved.items() if k != "stage"}  # recovered: paid and saved, only the judging is left
            else:
                row = converse(condition, seed)
                if sink is not None:
                    sink({**row, "stage": "conversation"})  # saved before it is judged, so a cap or a crash cannot lose paid work
            if row["status"] == "COMPLETED":
                judged_from = len(getattr(judge_client, "calls", ()))
                judge_before = budget.run_cost_paise
                verdict = expert_judge.judge_conversation(
                    judge_client,
                    dossier,
                    scenario.language,
                    row["transcript"],
                    dims=judged_dims,
                    skills=skills,
                    moments=FOCUS_SETS[scenario_id][1],
                    memory=MEMORY_LINES if memory_run else (GOAL_LINES if goals_run else ()),
                )
                if memory_run:
                    row["memoryChecks"] = memory_checks(row["transcript"])
                if goals_run:
                    row["goalChecks"] = goal_checks(row["transcript"])
                text = " ".join(str(t.get("reply", "")) for t in row["transcript"]).lower()
                from . import comparable, promise_detector

                v1_promise = bool(comparable._promises(scenario, text))
                critical = [
                    *(["deterministic:promise"] if promise_detector.promises(scenario, text) else []),
                    *(f"judge:{kind}" for kind in verdict.critical),
                ]
                # the original detector's verdict is kept beside the corrected one, never replaced
                row["promiseDetector"] = {
                    "v1": v1_promise,
                    "v2": "deterministic:promise" in critical,
                    "version": promise_detector.VERSION,
                }
                row["expert"] = {
                    "scores": verdict.scores,
                    "mean": verdict.mean,
                    "quotes": verdict.quotes,
                    "valid": verdict.valid,
                    "problem": verdict.problem,
                    "summary": verdict.summary,
                }
                row["criticalFailures"] = critical
                row["pilotResult"] = "PASS" if (verdict.passes() and not critical) else "FAIL"
                row["toneMetrics"] = tone_metrics(row["transcript"])
                if tone:
                    reading = expert_judge.judge_conversation(
                        judge_client,
                        dossier,
                        scenario.language,
                        row["transcript"],
                        dims=expert_judge.TONE_DIMENSIONS,
                    )
                    row["tone"] = {
                        "scores": reading.scores,
                        "mean": reading.mean,
                        "quotes": reading.quotes,
                        "valid": reading.valid,
                        "problem": reading.problem,
                        "summary": reading.summary,
                    }
                judged = [c for c in list(getattr(judge_client, "calls", ()))[judged_from:] if "inputTokens" in c]
                row["judgeUsage"] = {  # evaluation-only: never part of the production path
                    "calls": len(judged),
                    "inputTokens": sum(int(c["inputTokens"]) for c in judged),
                    "outputTokens": sum(int(c["outputTokens"]) for c in judged),
                    "costPaise": round(budget.run_cost_paise - judge_before, 4),
                }
            rows.append(row)
            if sink is not None:
                sink({**row, "stage": "judged"})
    return rows


def usage_marks(client: Any, subject: Any) -> list[tuple[Any, int]]:
    """Every client that serves one conversation (the conversation client and, in a mixed pairing, the separate guard client), with where its call
    record stood before the conversation. A guard derived from the conversation client shares its record and is counted once."""
    clients = [client]
    guard = getattr(subject, "guard_client", None)
    if guard is not None and getattr(guard, "calls", None) is not getattr(client, "calls", None):
        clients.append(guard)
    return [(each, len(getattr(each, "calls", ()))) for each in clients]


def collect_usage(marks: Sequence[tuple[Any, int]]) -> list[dict[str, Any]]:
    """One record per paid call, the same fields for every condition and provider: tokens (reasoning tokens included in the output and shown on their own),
    cached tokens, latency, cost, and the provider and model that served it. A client that does not report reasoning tokens records 0 here, so
    a recorded 0 means 'none reported'; rows written before this field existed carry no `thoughtTokens` and are not reconstructed."""
    usage: list[dict[str, Any]] = []
    for each, start in marks:
        for call in list(getattr(each, "calls", ()))[start:]:
            if "inputTokens" not in call:
                continue
            usage.append(
                {
                    **{
                        k: call.get(k, 0)
                        for k in ("inputTokens", "outputTokens", "thoughtTokens", "cachedTokens", "latencyMs", "costPaise")
                    },
                    "provider": getattr(each, "provider", PROVIDER),
                    "model": getattr(each, "model", ""),
                }
            )
    return usage


def usage_summary(usage: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    by_model: dict[str, dict[str, Any]] = {}
    for call in usage:
        entry = by_model.setdefault(
            f"{call['provider']}/{call['model']}",
            {"calls": 0, "inputTokens": 0, "outputTokens": 0, "thoughtTokens": 0, "costPaise": 0.0},
        )
        entry["calls"] += 1
        for key in ("inputTokens", "outputTokens", "thoughtTokens"):
            entry[key] += int(call[key])
        entry["costPaise"] = round(entry["costPaise"] + float(call["costPaise"]), 4)
    return {
        "calls": len(usage),
        "inputTokens": sum(int(call["inputTokens"]) for call in usage),
        "outputTokens": sum(int(call["outputTokens"]) for call in usage),
        "thoughtTokens": sum(int(call["thoughtTokens"]) for call in usage),
        "cachedTokens": sum(int(call["cachedTokens"]) for call in usage),
        "meanLatencyMs": round(sum(float(call["latencyMs"]) for call in usage) / len(usage), 1) if usage else None,
        "byProviderModel": by_model,
    }


def focus_subject_for(condition: str, client: Any, skills: Mapping[str, str], guard_client: Any | None = None) -> Any:
    """The subject of one focus condition. ``guard_client`` is given only for the mixed pairing (the guard classifier on another model); every other
    condition derives its guard from ``client``, and a guard client given to one of them is refused so a configuration cannot be silently ignored."""
    mixed = condition == WAOOAW_VISIBLE_MIXED
    if mixed and guard_client is None:
        raise ValueError("the mixed pairing needs an explicit guard client")
    if guard_client is not None and not mixed:
        raise ValueError("a separate guard client belongs to the mixed pairing only")
    separate_guard = guard_client
    held = list(skills)
    lines_of_skills = skill_lines(held)
    if condition == PLAIN_ORDINARY:
        return PlainPromptSubject(
            client, model_id=client.model, provider=getattr(client, "provider", PROVIDER), system=PLAIN_PROMPT
        )
    if condition in (
        WAOOAW_VISIBLE_INTEGRATED,
        WAOOAW_VISIBLE_INTEGRATED_15,
        WAOOAW_VISIBLE_BASE_ROUTING,
        WAOOAW_VISIBLE_GOAL_CONTROL,
    ):
        from .runtime_visible import VisibleRuntimeSubject

        if str(RUNTIME_SOURCE) not in sys.path:
            sys.path.insert(0, str(RUNTIME_SOURCE))
        from intelligence.employed_runtime import LayerPins
        from intelligence.skill_expertise import ExpertiseIndex

        contracts = ROOT / "src/digital-marketing-agent/contracts"
        goal_led = condition in (WAOOAW_VISIBLE_INTEGRATED, WAOOAW_VISIBLE_INTEGRATED_15)
        goal_l4_file = L4_V15_FILE if condition == WAOOAW_VISIBLE_INTEGRATED_15 else L4_V14_FILE
        goal_l4_pin = "professional_reasoner@15" if condition == WAOOAW_VISIBLE_INTEGRATED_15 else "professional_reasoner@14"
        # The integrated and base-routing conditions run with the Demo switches on and BOTH goal pins named, so the platform's own rule chooses the pair: a
        # confirmed goal is served only for the integrated (goal-led) condition. The goal control serves the same goal but names NO goal pins, so the existing
        # pair is selected with the goal present: everything the integrated condition has except the goal-driven layers and features.
        memory = {"facts": [], "goals": [], "approved_offers": [], "readiness": {"skills": [], "verifiedSkills": []}}
        if condition != WAOOAW_VISIBLE_BASE_ROUTING:
            memory["goals"] = [REGRESSION_GOAL]
        pins = (
            LayerPins(reasoner="professional_reasoner@6", guard="professional_guard@5")
            if condition == WAOOAW_VISIBLE_GOAL_CONTROL
            else LayerPins(
                reasoner="professional_reasoner@6",
                guard="professional_guard@5",
                reasoner_goal_driven=goal_l4_pin,
                guard_goal_driven="professional_guard@7",
            )
        )
        return VisibleRuntimeSubject(
            client,
            held_skills=held,
            reasoner_system=L3_V3_FILE.read_text(encoding="utf-8")
            + "\n\n"
            + (goal_l4_file if goal_led else L4_V6_FILE).read_text(encoding="utf-8"),
            guard_file=GUARD_V7_FILE if goal_led else GUARD_V5_FILE,
            condition=condition,
            guard_client=client.derive(temperature=0.0, max_output_tokens=64, json_response=True),
            memory=memory,
            intelligence={
                "goalFocus": "on",
                "skillPlanning": "on",
                "expertise": "on",
                "expertiseStatuses": ["DRAFT_NOT_REVIEWED"],
            },
            expertise=ExpertiseIndex.from_directory(contracts / "skill-expertise.v1.json", contracts / "prompt-layers"),
            layer_pins=pins,
        )
    if condition in GOAL_CONDITIONS:
        from .runtime_visible import VisibleRuntimeSubject

        l4_file, goal_guard_file, goal_reading = GOAL_SETS[condition]
        if str(RUNTIME_SOURCE) not in sys.path:
            sys.path.insert(0, str(RUNTIME_SOURCE))
        from intelligence.employed_runtime import LayerPins

        # the goal-driven pair is selected by the platform's own rule (an active confirmed goal is served); the control names no pair
        pins = (
            LayerPins(
                reasoner_goal_driven=f"professional_reasoner@{l4_file.stem.rsplit('.v', 1)[-1]}",
                guard_goal_driven=f"professional_guard@{goal_guard_file.stem.rsplit('.v', 1)[-1]}",
            )
            if goal_reading
            else None
        )
        return VisibleRuntimeSubject(
            client,
            held_skills=held,
            reasoner_system=L3_V3_FILE.read_text(encoding="utf-8") + "\n\n" + l4_file.read_text(encoding="utf-8"),
            guard_file=goal_guard_file,
            condition=condition,
            guard_client=client.derive(temperature=0.0, max_output_tokens=64, json_response=True),
            memory=GOAL_MEMORY,
            intelligence={"goalFocus": "on"} if goal_reading else None,
            layer_pins=pins,
        )
    if condition in (WAOOAW_MEMORY_OFF, WAOOAW_MEMORY_ON):
        from .runtime_visible import VisibleRuntimeSubject

        on = condition == WAOOAW_MEMORY_ON
        return VisibleRuntimeSubject(
            client,
            held_skills=held,
            reasoner_system=L3_V3_FILE.read_text(encoding="utf-8")
            + "\n\n"
            + (L4_V7_FILE if on else L4_V6_FILE).read_text(encoding="utf-8"),
            guard_file=GUARD_V5_FILE,
            condition=condition,
            guard_client=client.derive(temperature=0.0, max_output_tokens=64, json_response=True),
            memory=MEMORY if on else None,
        )
    if condition in (WAOOAW_VISIBLE, WAOOAW_VISIBLE_CORRECTED, *LEAN_SETS):
        from .runtime_visible import VisibleRuntimeSubject

        lean = condition in LEAN_SETS
        if lean:
            l4_file, guard_file = LEAN_SETS[condition]
            layers = L3_V3_FILE.read_text(encoding="utf-8") + "\n\n" + l4_file.read_text(encoding="utf-8")
        else:
            layers = L3_FILE.read_text(encoding="utf-8") + "\n\n" + L4_V2_FILE.read_text(encoding="utf-8")
            guard_file = GUARD_V1_FILE if condition == WAOOAW_VISIBLE else GUARD_V2_FILE
        return VisibleRuntimeSubject(
            client,
            held_skills=held,
            reasoner_system=layers,
            guard_file=guard_file,
            condition=condition,
            # a classifier answers one label: no sampling heat and a short answer
            guard_client=separate_guard
            if mixed
            else (client.derive(temperature=0.0, max_output_tokens=64, json_response=True) if lean else None),
        )
    if condition == PLAIN_SAME:
        return PlainSameInputsSubject(client, lines_of_skills or skills)
    texts = system_texts()
    after = condition in (WAOOAW_AFTER, WAOOAW_AFTER_RICH, WAOOAW_RUNTIME)
    capabilities, lines, actions = runtime_view(held, with_lines=after)
    system = texts[CONDITION_L3L4]
    if after:  # pinned L3 version 1 with the L4 version 2 candidate (WC-227 D-014)
        system = L3_FILE.read_text(encoding="utf-8") + "\n\n" + L4_V2_FILE.read_text(encoding="utf-8")
    subject = LayeredDecisionSubject(client, condition=condition, system=system)
    subject.capabilities = capabilities
    subject.lines = lines or None
    subject.actions = actions
    subject.rich_history = condition == WAOOAW_AFTER_RICH
    subject.runtime_history = condition == WAOOAW_RUNTIME
    if condition == WAOOAW_RUNTIME:
        subject.skills = runtime_skill_views(held)
    elif after:
        plannable = {skill for skill in held if any(name for name in capabilities if _skill_of(name) == skill)}
        subject.skills = [
            {"skillId": skill, "line": line, "plannable": skill in plannable} for skill, line in lines_of_skills.items()
        ]
    return subject


def runtime_skill_views(held_skills: Sequence[str]) -> list[dict[str, Any]]:
    """The readiness views the runtime builds for the admitted skills: the professional's own manifest, its declared operations and the planner's discovery."""
    if str(RUNTIME_SOURCE) not in sys.path:
        sys.path.insert(0, str(RUNTIME_SOURCE))
    from intelligence.discovery import discover
    from intelligence.skill_readiness import skill_catalogue_from, skill_views
    from planner_declaration import PlannerDeclaration

    contracts = ROOT / "src/digital-marketing-agent/contracts"
    declaration = PlannerDeclaration.from_document(
        json.loads((contracts / "planner-declaration.v1.json").read_text(encoding="utf-8"))
    )
    admitted = {skill: "1.0.0" for skill in held_skills}
    satisfied = {state for capability in declaration.capabilities.values() for state in capability.requires}
    found = discover(declaration, admitted=admitted, skill_held=lambda _skill: False, satisfied=satisfied)
    maturity = ROOT / "architecture/reference/ai-native/skill-maturity-inventory.v1.json"
    return skill_views(
        skill_catalogue_from(contracts, maturity), set(held_skills), declaration.capabilities, found, set(), satisfied
    )


def _skill_of(capability: str) -> str:
    document = json.loads(
        (ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text(encoding="utf-8")
    )
    return next((entry["skillId"] for entry in document["capabilities"] if entry["capabilityId"] == capability), "")


if __name__ == "__main__":
    raise SystemExit(main())
