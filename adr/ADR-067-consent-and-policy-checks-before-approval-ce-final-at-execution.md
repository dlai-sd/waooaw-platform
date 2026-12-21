# ADR-067 — Consent And Policy Checks Before Approval, With The Constitutional Engine Final At Execution (REQ-06)

**Status:** ACCEPTED - Founder, 2026-12-21 (confirmed in conversation; the analysis was delegated to the office on 2026-12-10, WC-211)  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-21), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (pack I; REQ-06; Founder decisions FD-17, FD-18, FD-19)  
**Extends:** ADR-042 (CE.ValidateAction as the gateway's constitutional gate), ADR-040 (decision-consequence map)  
**Relates to:** ADR-031 and C-079 (fail-safe halt), ADR-062, ADR-065, ADR-068, ADR-061 (content safety is separate and authoritative for media)  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-2-2026-12-10.md`

---

## Context

The Constitutional Engine (CE) already runs constitutional evaluators (`C041ToolAuthorizationEvaluator`, `C043BudgetCeilingEvaluator`,
`C048NonExploitationEvaluator`, `C049HonestLimitationEvaluator`, `C062AiSecurityEvaluator`, `ArtifactBindingEvaluator`, among others in
`src/constitutional-engine/Evaluators/`). They are stateless claim checks. No code governs a **business's own customers**: opt-in, the WhatsApp
24-hour window, quiet hours, allowed claims, offer terms, labels, likeness, disclosure and voice. Consent exists in code only for guests and owners
(`WhatsAppGuestConsent`, `AlertPolicy`). Without an order and a boundary, two policy authorities would give contradictory verdicts, and C-079
(CE unavailable halts) and the group I fail-closed rule would differ in effect. REQ-09 found that no ratified claim names end-customer consent:
C-023 is Evidence First, C-063 is data minimisation.

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-041, C-043, C-048, C-049, C-062** | Stay in CE evaluators, authoritative at execution; group I copies none of them |
| **C-023** | Verdict, rule-set version and the digest are stored before the owner sees the item |
| **C-063** | A check reads only what it needs; it stores codes and the artifact, not the contact's messages |
| **C-079 / ADR-031** | CE unavailable: no consequential dispatch; policy unavailable: nothing is sent |
| **C-049** | The first reply says it is an assistant; the agent says what it cannot do |
| **C-031** | This is an ADR; it cannot be self-accepted |

No ratified claim governs end-customer consent or its withdrawal. The rules below rest on C-063, C-048, C-049 and FD-19, not on a claim. A claim
is a Founder matter; see the session record.

## Decision

1. **Two authorities, fixed order, different scopes.** Group I is a **Business Platform service** (`PolicyCheckService`) that runs the business and channel
   checks **before the owner sees an item**. CE evaluators stay **final at execution**. Group I does not duplicate a constitutional rule; CE does not hold contact, consent or price data.
2. **Strictest wins.** At execution the action needs `ALLOW` from both. The order of strictness is `DENY`/`BLOCK` > `ESCALATE`/`HOLD_FOR_OWNER` > `ALLOW_WITH_CHANGES` > `ALLOW`. A CE
   `ALLOW` never clears a policy `BLOCK` or `HOLD`; a policy `ALLOW` never replaces a CE decision. The stored verdict (with the artifact digest and rule-set version) records the
   stricter result. `ALLOW_WITH_CHANGES` at execution is not executable: it means a new artifact (new digest) must be proposed and checked, never a silent edit.
3. **Checks.** Nine: `consent.optin`, `channel.window`, `quiet_hours`, `claims.domain`, `offer.terms`, `ai.label`, `likeness.consent`, `ai.disclosure`, `voice.conduct`. The three **dynamic** checks
   (`consent.optin`, `channel.window`, `quiet_hours`) are re-run at dispatch by the executor pre-flight; a pass at approval never covers a later send. Dynamic rechecks are deterministic and call no model.
4. **Fail closed, with the right owner.** Group I unreachable, an unpublished rule set, a source of truth unreachable or a throwing check gives a **hold**, never `ALLOW`, with HTTP 200 and the code
   `policy_service_unavailable` so the loop proceeds honestly. **That hold is a system hold, released only by a successful check; the owner's approval cannot clear it** (an owner cannot decide a
   check that did not run). A `HOLD_FOR_OWNER` for a substantive reason (an extra discount, a claim) is the owner's to decide. CE unavailable is C-079: no new consequential action; not an owner-facing item.
5. **Rule sets.** Versioned, append-only data (`policy_rule_sets`, `DRAFT`, `PUBLISHED`, `RETIRED`); a published version is never edited; each verdict names its version so a rule change can be
   replayed against past artifacts. Owners: **Founder** for claims and voice; the **domain owner** for a domain pack (the Founder until one is named). Publication is Founder-only, writes a CE evidence record
   (actor, version, digest) before it takes effect, and is refused if the body looks like a credential. Rule sets that encode a **legal reading** (labels, likeness, consent, retention) carry
   `counsel_status` (`STRICT_DEFAULT` or `COUNSEL_CONFIRMED`); a rule weaker than the stricter default needs the counsel advice referenced in its publish evidence. The media safety rule sets
   `safety.thresholds` and `safety.context_whitelist` live in the same store, empty at launch.
6. **Advisory model.** A model may add a finding to `claims.domain` and `voice.conduct` and may **raise** a verdict (`ALLOW`→`ALLOW_WITH_CHANGES`→`HOLD_FOR_OWNER`). It can never lower a result or turn a `BLOCK` into anything else. Its output is untrusted data and is
   never executed (C-062). If it is unavailable, the deterministic result stands and `model_unavailable` is recorded (not a hold by itself). It runs as a `SKILL_COMPLETION` (ADR-065) bound to the
   `policy.check` tool request, local tier first, input scrubbed.
7. **Data the checks may read (C-063).** Consent entries, thread timestamps and preferences, the owner's approved offers and price list, the rule set. Not the contact's message text beyond the artifact itself. Group J implements
   `IConsentReader` and `IContactThreadReader` (ADR-068); until it exists, a missing reader gives a hold.
8. **Callers.** Only PR, by signed workload call; DMA never calls group I. The owner administers nothing here.
9. **Stricter-reading defaults until counsel answers (FD-19), unchanged:** a visible AI label on generated media; the first reply says it is an assistant; no real person's face or voice without written, revocable consent; review and
   comment replies are proposals the owner approves, never automatic; no cross-customer data.
10. **Content safety is separate.** The ADR-061 scanner verdict is authoritative for media and is not a policy check; a scanner `BLOCKED` is final for that asset.

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| One authority in CE | CE would need contact, consent and price data, couples rule churn to CE releases and would turn every rule edit into a CE deployment |
| One authority in group I | A business service cannot be the constitutional gate; C-041 and C-079 live in CE |
| Group I in PR or DMA | PR does not own contact data; DMA is an untrusted proposer whose own check stays a self-check only |
| Advisory model with power to lower | A model could remove a `BLOCK` by wording (C-062) |
| Fail open for model or reader outage | The send cannot be undone |
| Rule values in code constants | No owner, no version, no replay |
| Owner approval clears a system hold | Approves an unchecked item |

## Consequences

- The owner never sees a `BLOCK`; rule changes are data with replay; the verdict is explainable (rule and version).
- Two denials are possible for one action, each with its own message; the stricter prevails and both are stored.
- Group I is a dependency of every outbound DMA proposal; until it and group J exist, nothing outbound reaches execution (flag off).
- Counsel is needed for several rule contents; stricter defaults apply meanwhile and cost some automation.

## Implementation Prerequisites

1. Founder acceptance. 2. Founder: beauty-domain rule set and the claims and voice rule sets (data, not code); counsel brief (labels, likeness, consent wording, WhatsApp AI clause, review replies, DPDP) via the Founder.
   3. Platform IT Expert: `PolicyCheckService`, nine check classes, `RuleSetRepository`, controllers, two append-only tables with row security. 4. Tests (Docker) GI-R001 to GI-R015: strictest wins, fault injection gives holds, window,
   claims, offer, voice, model can only raise, injection, new digest per edit, rechecks at dispatch, append-only rule sets, CE still consulted, row security; plus the system-hold rule of decision 4 and `counsel_status`.
   5. Flag `dma_policy_checks_enabled`, off by default.
