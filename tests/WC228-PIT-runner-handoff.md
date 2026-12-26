# WC-228 — sealed evaluation runner handoff (safe for PIT)

Candidate ffd84be21 remains frozen. No production code, prompt, policy, publication, deployment or paid calls are authorised by this handoff. Founder approval is required for the test-only adapter below.

## Blocking discrepancy
At the frozen head, scripts/professional_evaluation/prompt_level.py uses FOCUS_SETS, focus_scenario(), pilot dossiers and predefined scenario IDs; it does not expose an external sealed scenario directory. scripts/professional_evaluation/skill_intelligence_eval.py reads GOLD and EXTENDED fixed fixtures and only accepts --write. It is deterministic, not live semantic skill selection. The published independent pack procedure therefore cannot be executed as written.

## Minimal test-only adapter acceptance
- Accept an external scenario directory and separate reviewer-controlled gold directory; gold must never enter the model request. Validate schema, digests and unique IDs. Do not log gold in the runner.
- Use actual employed runtime with conditional layer pins, authoritative context, goal transitions and skill readiness. Do not substitute a static prompt condition. Record actual selected pair each turn.
- B8: accept external source corpus with URL, source date (nullable), retrieval date, properties and text. Exercise discovery, admission, fetch, verification, applicability and signed persistence; record trace and refusals. Do not inject gold claims as established facts. Distinguish fixture transport from real network/service evidence. Missing date or inadmissible source must fail closed under existing policy.
- C7: run live semantic selection from owner utterances, available and verified skills, and changed constraints. Record selected IDs, prerequisite validation, readiness, replanning and customer-visible reply. Do not feed acceptable skill sets into planner as targets. Existing offline evaluator is supplemental only.
- Preserve all transcripts, actual model and layer digests, seeds, costs, failures and cutoff records. Enforce per-obligation caps including judge calls. No selective retries.
- Demonstrate on PIT-authored dummy cases only, zero paid calls. No access to held-out pack until reviewer seal and unchanged candidate re-attestation. Record adapter SHA separately; if runtime assets change, restart freeze.
- Supply exact invocation and dry-run report. Report any inability to exercise a boundary rather than substituting a simulation silently.

## Budget and governance
B8 60 INR, C7 55 INR; proposed 5 scenarios x 2 seeds x 1 condition each, maximum estimated 55 INR per obligation. This is absolute competency evaluation, not a comparative regression claim. No P1/P2 or A12 closure implied. Human reviewer must approve pack and thresholds and sign results. Protocol has inconsistent seal/freeze ordering; record original freeze, seal, then re-attest unchanged candidate before reveal. Do not request or inspect the reviewer-only archive during adapter work.
