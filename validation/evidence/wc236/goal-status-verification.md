# WC-236 bounded verification: the goal-status contradiction (1 January 2027)

Question: the mandate resolver requires a goal with status `ACTIVE`; the `relationship_goals` status constraint refuses that word. Does any hired customer's first turn pass the goal check?

Scope: one bounded check. Repository evidence is kept apart from deployed evidence. Source examined is `origin/main` `b2c9970d3`.

## Repository evidence (source)

| Item | Finding | Reference |
|---|---|---|
| Resolver reads | The mandate resolver selects the goal with `Status == "ACTIVE"`; otherwise `GoalNotVerified`. The same literal appears in the readiness check and the decision lookup | `src/business-platform/Services/OperationalMandateResolver.cs` (goal query about lines 345-358; refusal about lines 555-570) |
| Schema constraint | `relationship_goals_status_check` allows `PROPOSED, ACCEPTED, EDITED, REJECTED, DEFERRED, RETIRED` only | `infrastructure/postgres/init/20b-ae01-context-configuration.sql:71-72` |
| Later schema changes | No other init or prepared file alters `relationship_goals` status (only `20b` and `30-relationship-goal-decisions.sql` mention the table) | grep of `infrastructure/postgres` |
| Writers | The only goal writer is `SaveGoalAsync`, which stores the status its caller passes. Callers pass `PROPOSED` (workbench; trial hire) or `ACCEPTED` (direct hire, `HirePlanDigest.SetupGoalMarks`). No source writes `ACTIVE` | `RelationshipConfigurationService.cs:854-865`; `WorkbenchCommandService.cs:84-94`; `HireGoalConfirmationService.cs:126-129` |
| Readers that tolerate it | The workspace display maps any status other than SUPERSEDED, RETIRED or BLOCKED to "ACTIVE" (`NormalizeGoalStatus`), so the customer workspace shows an active goal while the resolver sees none | `RelationshipWorkspaceController.cs:1857-1864` |
| Tests | Existing Business Platform mandate tests use an in-memory store, which accepts `ACTIVE`; diagnostic test `Wc236DiagConversionAuthorityTests` asserts the schema refusal and the missing writer | `tests/business-platform.Tests/Wc236DiagConversionAuthorityTests.cs:244-280` |

## Deployed evidence (Demo, read 1 January 2027)

One read-only catalog query (existing Founder-authorised read-only job pattern, Business Platform credential, `BEGIN READ ONLY`; it reads constraint definitions only and no business row). The job was deleted afterwards.

| Item | Finding |
|---|---|
| `relationship_goals_status_check` on Demo | `CHECK (status IN ('PROPOSED','ACCEPTED','EDITED','REJECTED','DEFERRED','RETIRED'))`, identical to the repository |
| `relationship_goals_cadence_check` | `review_cadence_months = 2`, identical |

## Conclusion

- **Confirmed, repository and deployed:** the database cannot hold a goal with status `ACTIVE`, and no source writes one. The resolver's goal predicate can therefore never be satisfied by a stored goal on the repository schema or on Demo. Every hired turn that needs a mandate resolves `GoalNotVerified`.
- **Not established:** whether some other row or path supplies an `ACTIVE` goal value (for example a view or a deployed-only migration). The constraint rules out a stored value, and nothing in source suggests a view; no deployed view was enumerated.
- **Not observed:** no hired conversation turn was driven, so the customer-visible refusal on Demo is inferred from source and the diagnostic tests, not observed.
- **Relationship to the earlier history:** existing tests pass because they use an in-memory store; this explains how the defect survived qualification.
- **Customer consequence:** a hired professional cannot hold a verified-goal conversation on any deployed environment built from this schema. This is consistent with the employed loop never having run. It also means trial-to-hire and direct hire are both affected, independent of the switches.
- **Correction direction (decided, for WC-236 R021; not implemented):** the resolver accepts goal status `ACCEPTED` with a `VERIFIED` decision for the same goal version and skill, with no schema change; the existing confirmation step moves a `PROPOSED` trial-hire goal to `ACCEPTED` in the same transaction as the decision. The decision is recorded in WC-236 ("Founder decisions recorded", engineering decision). The workspace display, the decision row and the goal version also read the status and are covered by the real-schema test.
