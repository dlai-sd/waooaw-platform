# WC-223 - AI-Native Conversation, Live: the model reads, the agent verifies, the customer sees only exceptions

## Record Control

| Field | Value |
|---|---|
| Authoring office | Platform IT Expert (Office 10, INST-010), 2026-12-20 |
| Status | **IN IMPLEMENTATION.** Branch `ib/223/model-live`, from `main` after PR #736. |
| Founder assignment | "fuck with ai native claim and implement it" (2026-12-20, after reviewing a live conversation on Demo, the fifth attempt). |
| Roadmap | Not an item of `ROADMAP.md`. `ROADMAP.md` and WC-168 to WC-173 are not edited. |
| Depends on | WC-222 merged and deployed (PR #736) |

## Deviation record (written approval)

| Item | Record |
|---|---|
| Deviation | Founder decision D1 of WC-222, "AI native means the model is used for everything", is **NOT MET** on the Demo release that contains PR #736. The model path was built and left off: no reader prompt layer is published and the Business Platform cannot verify a billing reservation, so no model pass can mint. |
| Customer impact | The agent reads only exact phrases, asks the same question up to three times, cannot summarise what the customer says, and cannot flag a mismatch such as Viman Nagar in Mumbai. |
| Raised | By the Founder, after reviewing a live conversation (2026-12-20 16:24 UTC); the office had known of the gap since the WC-222 build and listed it in the PR body, not as a deviation. |
| Approval | Founder, in conversation, 2026-12-20: keep the current release on Demo while this is fixed ("I am not fucking bothered about current demo and want to fix it asap and for once"). |
| Closes when | A synthetic customer holds a real conversation on Demo in which the model reads the words, verifies them and asks only about exceptions, shown by the scenario tests below. |

## What the Founder wants the customer to experience

Each detail the customer adds makes the agent's understanding of the business richer and more exciting. The agent keeps verifying and validating, and flags only exceptions to the customer for confirmation ("Viman Nagar, Mumbai: Viman Nagar is in Pune, did you mean Pune?"). Every field follows the same rule. The user interface is for humans; the conversation is tested by synthetic customers over the APIs.

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC223-R001 | |
| 2 | The agent decides | WC223-R002 | |
| 3 | Observe before asking | WC223-R003 | |
| 4 | Speak the owner's language | WC223-R002 | |
| 5 | Simulate | EXEMPT | No new simulation surface; the plan preview and the goal calculator were delivered in WC-220. |
| 6 | Act inside the Decision Space | WC223-R001 | |
| 7 | Improve | WC223-R004 | |
| 8 | Two windows, one channel | WC223-R005 | |
| 9 | The WAOOAW factor | WC223-R003 | |
| 10 | The constitutional shell holds | WC223-R001 | |

## Canonical Requirement Index

| ID | Requirement | Source |
|---|---|---|
| WC223-R001 | The model path works end to end on Demo inside the trial's allowance: the Business Platform verifies a spend reservation with the billing engine, the reader prompt layer is published and accepted by the mint and AI Runtime, the runtime has its settings and route grants, and a failed or exhausted call falls back to the rules without blocking a reply | Deviation record; WC-222 R001 |
| WC223-R002 | The model reads each customer message, including a long first message, a bare answer to the question just asked, Hindi and Marathi, and answers in the customer's language; a plain reply to the pending question fills that tile even without the model | Founder review of the live conversation |
| WC223-R003 | The agent verifies every detail against evidence (place against real places, name against the registration, kind against the services, addresses against whether they exist) and marks verified details without asking; it asks only about a conflict, an ambiguity (top three with "none of these"), an unverifiable detail or a name that differs from the registration | Founder expectation; WC-222 R004, R008 |
| WC223-R004 | A rejected suggestion is remembered for the conversation; a repeated answer is never asked for again | WC-222 R007 |
| WC223-R005 | The customer conversation shows no technical labels ("Accepted by WAOOAW", "Professional response complete", "Evidence recorded"); a failed send shows one plain sentence and a working retry | Founder review |
| WC223-R006 | The failed send "Send outcome unresolved, Professional processing failed" on the long first message is traced to its cause and fixed | Founder review |
| WC223-R007 | Synthetic customers hold scripted conversations over the APIs (consistent, wrong city, typos, bare replies, conflicting name, ambiguous name, long first message, rejection, repetition, special characters, Hindi, Marathi) and each scenario checks the facts the agent holds, the number of questions, that nothing is repeated and that only the real exception was flagged | Founder instruction |

## Strategy

Four build streams with disjoint file ownership (billing proof and mint; prompt layers and AI Runtime; agent verification and fallback; web labels and failed send), then one Docker pass, one forward-fix deployment, and the API scenario run on Demo. The office owns the scenario harness, Demo settings and the failed-send trace. Locate code through `scripts/run_engineering_map.sh --find`.

## Evidence

To be filled after the Demo scenario run.
