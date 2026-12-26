# WC-228 Demo readiness runbook (prepared; nothing here is applied)

Every step is a separate Founder approval. Nothing below has been published, configured, deployed or activated. It reuses the existing mechanisms only: prepared SQL in `infrastructure/postgres/prepared`, BP pin settings, the planner declaration switches, the Environment Deployment workflow and the ARM start for stopped Demo apps.

## 1. Publication (D1, D2): prepared SQL, text equals the frozen layer files (a test compares them)
| Order | File | Publishes | Verify |
|---|---|---|---|
| 1 | `99zzzzzzzz-wc227-07-dma-l3-layer-v3.sql` | `digital_marketing_expertise@3` (the Founder's development selection) | digest equals the attestation |
| 2 | `99zzzzzzzz-wc227-08-professional-reasoner-v6-v7.sql`, `-09-professional-guard-v5.sql` | base pair `@6/@5` (and owner-points `@7`) | digests equal the attestation |
| 3 | `99zzzzzzzz-wc228-01-professional-reasoner-v13-v14.sql`, `99zzzzzzzz-wc228-03-professional-reasoner-v15.sql` | goal-led reasoner `@13` and `@14` (rollback layers) and `@15` (final candidate) | digests equal the attestation `wc228-candidate-attestation-final.json` |
| 4 | `99zzzzzzzz-wc228-02-professional-guard-v6-v7.sql` | goal-led guard `@6` (rollback) and `@7` | digests equal the attestation |
Knowledge layer `professional_knowledge@1` is published the same way when B8 is approved to run. `@10` to `@12` are not published: `@13` is the rollback layer.

## 2. Configuration (D3, D3a, D3b)
| Setting | Value | Rollback |
|---|---|---|
| `EMPLOYED_REASONER_PIN` / `EMPLOYED_GUARD_PIN` (base) | `professional_reasoner@6` / `professional_guard@5` (code default is `@1`) | remove the setting |
| `EMPLOYED_REASONER_GOALS_PIN` / `EMPLOYED_GUARD_GOALS_PIN` | `professional_reasoner@15` / `professional_guard@7` | set `@14` (or `@13`) / `@6`, or remove |
| `EMPLOYED_KNOWLEDGE_PIN` | `professional_knowledge@1` | remove |
| Declaration `intelligence.goalFocus`, `skillPlanning`, `expertise` | `on` for the synthetic Demo relationship first | `off` |
| Declaration `intelligence.expertiseStatuses` | `["DRAFT_NOT_REVIEWED"]` for Demo only, never for a customer | `[]` |
| Knowledge acquisition and safe-fetch settings | as evaluated in B8, listed in the approval | revert |
| Skill `execution` | unchanged: a skill that is not `RUNNABLE_NOW` stays recommend-only | none needed |

## 3. Deployment (D4)
Environment Deployment workflow only; never merge to `main` while it runs (the release guard fails the run); stopped Demo apps start through the ARM `start` call, `az containerapp start` does not work; then probe `/api/health/live` and `/`, and run the image before deploying it.

## 4. Activation (D5) and rollback
Activate for one synthetic relationship, read the transcript, then widen only on approval. Rollback in minutes, no publication needed: switch the three declaration switches off, set the pins back, and the delivered journey planner serves the turn as before. A published layer is retired only by a new, approved file.

## 5. Approvals still required
Publication; configuration; deployment; activation; and for each, its named scope. No paid evaluation is implied by this runbook.
