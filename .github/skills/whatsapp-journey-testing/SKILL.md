---
name: whatsapp-journey-testing
description: "Use when: testing web and WhatsApp journeys with synthetic customers: choosing the provider test lane, protecting the message budget, pacing, replaying webhooks, reading replies, and reporting product versus harness defects."
---

# WhatsApp Journey Testing

## Required method

1. Review first, run second. Read the product path and the test path for every step of every journey before
   the first run. A run costs budget, time and Demo state; most defects are visible in the code.
2. Choose the lane before sending anything:
   - Simulator or fake provider endpoint: preferred for suites; sends nothing to Meta and has no budget.
   - Meta test number with an allow-listed recipient: for the few checks that need Meta itself.
   - Real activation budget: last resort, and only after counting what the suite needs.
3. Count the budget first: events a suite needs (each inbound, reply and retry), the per-minute cap, the
   remaining total. Stop and report if the suite does not fit; do not stretch it.
4. Never send fictitious numbers to the real provider. If suppression is not in place for a path, that is
   a defect to report, not a cost to absorb.
5. Pace to the lowest limit in force and say so in the test; a pause is a stand-in for a missing simulator.
6. Make reruns safe: unique seed keys per attempt, hidden or old items ignored, run values saved between
   invocations, fresh customers when a link or stop state cannot be undone.
7. Read replies from the stored record through the acceptance seam; keep that seam in step with the writer
   (property names, tenants, token lifetime). Refresh service tokens by their expiry.
8. Make every failure self-explaining: the expected and observed values, the replies received and the
   refusal code, never content or numbers.
9. Classify each defect before fixing: product, harness, environment (database pool, revisions, budget),
   or governance (limits and step-up are the Founder's). Fix in batches, then run once.

## Evidence

- Lane used, budget counted before and after, pacing reason
- Per step: reply texts (sanitized), stored item state, refusal codes
- Defect list with class and owner

## Stop conditions

Stop when the next run would exceed the budget, when a defect is environmental (fix the environment
first), or when a result is a new state of a one-way journey (Emergency Stop, link). Never bypass a rate
limiter or step-up that guards customers; raise it as a finding instead.
