# WC-NNN - Title

## Record Control

| Field | Value |
|---|---|
| Office | Authoring office |
| Status | DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED |
| Implementing office | Named implementation office after current-session Founder authorization |

## Authority And Scope

State the exact authorized behavior, owning components, exclusions, and upstream approvals.

## Inputs

List every required approved specification, fixture, identity, service, secret, and environment authority.

## Canonical Requirement Index

Assign one stable `WCNNN-RNNN` ID to every normative implementation obligation. Before implementation,
create `work-contracts/WC-NNN-requirements.yaml` using schema
`waooaw.requirement-evidence-ledger/v1`, bind it to this file's complete SHA-256 digest, and validate it
with `scripts/validate_requirement_ledger.py` in the repository Docker test runner.
The Work Contract may not advance to `IMPLEMENTATION_AUTHORIZED`, and the implementing office may not
present its implementation plan or declare its first story `START`, until that validation passes.

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES | NO

Choose one. When YES, every row below names the requirement ID in this contract that meets the rule, or `EXEMPT` with a
reason. Rules 6 and 10 protect the constitutional shell and cannot be exempted
(`standards/AI-NATIVE-STANDARD.md`, sections 4 and 8). When NO, delete the table. The ledger validator fails a contract that
answers YES without ten complete rows (`AI_NATIVE_CONFORMANCE_MISSING`, `AI_NATIVE_RULE_UNMET:<n>`,
`AI_NATIVE_EXEMPTION_REASON_MISSING:<n>`), and a contract numbered WC-221 or later that does not answer.

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WCNNN-RNNN (register entry) | |
| 2 | The agent decides | WCNNN-RNNN | |
| 3 | Observe before asking | WCNNN-RNNN | |
| 4 | Speak the owner's language | WCNNN-RNNN | |
| 5 | Simulate | WCNNN-RNNN | |
| 6 | Act inside the Decision Space | WCNNN-RNNN | |
| 7 | Improve | WCNNN-RNNN | |
| 8 | Two windows, one channel | WCNNN-RNNN | |
| 9 | The WAOOAW factor | WCNNN-RNNN | |
| 10 | The constitutional shell holds | WCNNN-RNNN | |

## Definition Of Done

Define direct executable evidence, exact-head aggregate qualification, author review, and Founder handoff.

## Stop Conditions

Name every authority, safety, architecture, provider, quality, and scope condition that stops implementation.