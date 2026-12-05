# WC-198 - Founder Models Registry And Customer Model Picker

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-198 |
| Office | Platform IT Expert (INST-010) |
| Status | **IN BUILD in the same pull request as WC-197, on the Founder's direction of 2026-12-05 ("Models contract and wiring goes in this pr").** Registry, Founder page and customer picker only. Routing live conversation calls by the registry is NOT in this contract (see Stop Conditions and Follow-Up) |
| Founder assignment | Current conversation, 2026-12-05: "I as a founder will set llm name, version and secret key and url ... you simply fill this list on page and as per selection route calls"; "for trial we shall default chat/conversation to free llm api"; "local ollama is ruled out due to costing" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). `ROADMAP.md` is not edited |
| Baseline | WC-197 branch head (`4621683d`) |
| Requirement ledger | [WC-198-requirements.yaml](./WC-198-requirements.yaml) |
| Constitutional basis | C-023, C-045, C-048, C-049, C-051, C-059, C-063; ADR-024 (model tier routing), ADR-029 (multi-provider LLM strategy) |

## Why This Contract Exists

Models are chosen today by pinned, signed records inside the governed generation path. The Founder wants to run the platform from a list he fills in on a page: which model, which version, which endpoint, which key, how costly, and which one a free Trial starts on. Customers should see the models the Founder has switched on, with a plain cost level, and pick one.

## Industry And Engineering Review

| Topic | Decision | Basis |
|---|---|---|
| Where the secret lives | Only in Key Vault, through the existing Providers page. A model row holds a reference to a provider, never a key | ADR-029 (provider switching needs only Key Vault updates); WC-148 custody; the Founder's Key Vault page stays where it is |
| Cost levels | Free, Low, Medium, High, each with one line of guidance, set by the Founder per model | Copilot-style cost hints; ADR-024 tiers (FREE_BATCH and LOCAL are Free, MID_TIER Low or Medium, FRONTIER High) |
| Free Trial default | One model may be marked "default for Trial". Local Ollama is out for cost (Founder); the default is a hosted free-tier API | ADR-024, ADR-029 |
| Never down | A task may never run on a model of lower quality than its declared minimum tier, whatever the customer picks (C-045, C-051, C-048). The picker therefore only expresses a preference; routing applies the minimum tier | ADR-024 "never down without constitutional review" |
| Why routing is not in this contract | The generation path is governed by digest-pinned bindings and allowlisted adapters (WC-134). Changing it needs a live-provider proof and a per-model spend limit. The Founder deploys on 2026-12-06 for a funder demonstration, so live chat keeps its current model until that proof exists | Blast-radius control; honest limitation (C-049) |
| What the customer is told | The picker says plainly that chat keeps the platform's standard model until models are switched on | C-049 |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC198-R001 | A table holds the Founder's models: provider reference, display name, version, optional https endpoint, cost level, enabled, default for Trial (at most one), guidance; it is created by an idempotent init file and holds no secret |
| WC198-R002 | A Founder-only API lists, creates, updates and deletes models with validation (https endpoint, known cost level, existing provider, one Trial default set in one step) |
| WC198-R003 | A signed-in customer can read only the enabled models: name, version, cost level, guidance, Trial default; never the endpoint or provider details |
| WC198-R004 | The Founder's Providers page has a Models tab with a plain-words table and add, edit and delete form, and no secret on it |
| WC198-R005 | A model picker in the customer top bar lists the enabled models with name, version and cost level, remembers the customer's choice in the browser, and says that chat keeps the standard model until models are switched on |
| WC198-R006 | The stories of this contract change nothing in the AI Runtime, in the Professional Runtime or in any pinned inference binding (the separate WC-197 R009 start-request field in the same pull request is recorded in WC-197) |

## Authority And Scope

In scope: one init SQL file, Business Platform admin and customer endpoints for the registry, the web admin Models tab and customer picker, and their tests. Like the Founder provider routes they follow, the admin routes are not listed in the OpenAPI document; the customer list is read only and is not a generated-client route. Out of scope: live call routing, spend limits, provider activation, Key Vault changes, the AI Runtime and Professional Runtime.

## Stop Conditions

- A change would store or return a secret value.
- A change would alter a pinned inference binding, an allowlisted adapter or any AI Runtime code.
- A requirement would let a task run below its declared minimum model tier.

## Follow-Up (next contract, after the demonstration)

1. Route Trial chat to the model marked "default for Trial", after one live proof against the real provider.
2. A per-model spend limit and an alert, using the billing owner's cost ledger.
3. The customer's choice sent to routing, bounded by each task's minimum tier.
4. Model-assisted reading of longer answers in the maturity assessment, using the registry's free model.

## Definition Of Done

Docker web gate and Business Platform tests pass at the head recorded in the pull request body; the init file passes the idempotent init-chain lint and run; author review at the exact head; Founder handoff.
