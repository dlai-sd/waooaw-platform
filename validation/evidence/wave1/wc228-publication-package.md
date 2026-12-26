# WC-228 Increment A publication package (prepared, NOT published, NOT deployed)

**Status:** for a later Founder decision. Nothing here is applied: no SQL is in the init chain, no setting is changed, nothing is deployed. It extends, and does not replace, the WC-227 package (`publication-package.md`).

## 1. Exact assets and digests
| Asset | Pin / path | SHA-256 |
|---|---|---|
| L4 reasoner candidate (alternative, not selected) | `professional_reasoner@8` (`professional_reasoner.l4.v8.md`) | `d03daf9304621250c395be2b9e266de048b77dd67fabf876e9473ad5762e12f6` |
| L4 reasoner (Gate A candidate by the selection rule) | `professional_reasoner@6` | `10ed6ad029ce13a41a01442706435d26f28bbc759e9bf475b4d794c282bcdc6a` |
| L4 guard | `professional_guard@5` | `775c84c6698073eae0ad4d490e7ff709cf1ec8f8caa8009dea8a7c566b50930c` |
| L3 domain | `digital_marketing_expertise@3` | `1bad9661a0fbecf1e87ca5fab1a06944cb8f13f32f6e6c80e9df978bd27f9df3` |
Manifest: `wc228-baseline-manifest.json` (18 assets, reproduced from a clean clone). No SQL for `@8` is written.

## 2. What ships with the code (no layer needed)
Guard reasons `UNSUPPORTED_CLAIM` and `REPEATED_QUESTION` with their lines (declaration); numeric support; the ask ledger and `settledQuestions` (present only when something is settled); compact request text; owner memory (service, controller, OpenAPI, page); per-layer binding settings (`TrialModelPass:Reasoner:*`, `TrialModelPass:Guard:*`, unset everywhere); the conversation-message-reference migration stays in `infrastructure/postgres/prepared/`.

## 3. Compatibility
| Change | Needs | If absent |
|---|---|---|
| `settledQuestions` | L4 v8 text to be explained | the member is an unexplained extra input: harmless |
| per-layer binding | the provider registry row for each provider named | that layer is refused alone and the single binding is not used for it |
| owner memory page | `SkillEngine:OwnerStatementMemoryEnabled` | the page says it is unavailable |
| retraction cut-off and masked history | the same switch | the served conversation is unchanged |

## 4. Order and rollback
Code first (every setting unset: behaviour unchanged), then settings, then layers. Roll back by redeploying the previous image, removing the per-layer keys (the single binding returns), or retiring a layer row. Demo deployment, Demo migration and layer publication each need their own authorisation.

## 5. Not claimed
Not domain reviewed; scores come from a model judge on two scenarios with very few conversations; Demo acceptance, billing settlement and tenant isolation on Demo are not run.
