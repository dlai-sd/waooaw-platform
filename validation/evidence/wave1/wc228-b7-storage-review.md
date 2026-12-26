# WC-228 B7: storage, provenance and retrieval review for acquired industry knowledge

**Rule applied:** review what exists first; add the smallest thing; new infrastructure only with a recorded need. Status: **review done, payload shape delivered, the Business Platform write path is still OPEN.**

## What exists and is reused
| Need | Existing capability | Evidence |
|---|---|---|
| A fact the platform wrote, with provenance | `IContextFactStore` (append-only) with `Said` and `Observed` provenance; `ContextFactWriter` accepts `Observed` only from `ContextWriter.Platform` and refuses an agent write | `ContextFactWriter.cs` |
| Retention and refresh | `ObservationPolicy.Retention` (1 to 365 days) and `retentionDays` on write | `ContextFactWriter.RecordAsync` |
| Reading it back for a turn | `ContextReadService` serves the `facts` kind into the snapshot; the runtime already treats Observed facts as evidence it may cite | `ContextReadService.cs`, `reasoning_contract.py` |
| Isolation | every read and write is scoped by tenant and relationship | `Wc225IsolationTests`, `Wc228OwnerMemoryLifecycleTests` |
| Owner correction and retraction | applies to `owner.*` keys only; an `industry.*` fact is not the owner's words and is not editable there | `OwnerMemoryService.IsOwnerKey` |

## Two classes, kept apart
| Class | Key prefix | Provenance | Written by | Meaning |
|---|---|---|---|---|
| Public industry knowledge | `industry.<kind>.<digest>` | `Observed` | the platform, after verification | what a credible public source says, with source URL, quote, retrieval date, claim kind, risk and **verification level** in its evidence |
| Relationship knowledge | `owner.*` and other relationship facts | `Said` / `Observed` | the owner chat or the platform | what this owner said or the platform saw of this business |
A knowledge claim is never stored as something the owner said (a test asserts the key never starts with `owner.`).

## Smallest change (not yet made)
A Business Platform recorder that accepts the shaped payload from `domain_knowledge.as_observed_fact`, validates the `industry.` key, requires a verification level of 1 or more, and calls `ContextFactWriter` with `ContextWriter.Platform` inside the asking relationship. Its value is the claim text; the evidence reference carries the source URL and level within the existing 256-character limit, and the quote and date go in the value document within the existing value-size limit. **No new table, no new service, no shared cross-relationship store.**

## When a shared public store would be justified (not built)
Only if the B8 live runs measure that re-acquiring the same public claim per relationship costs more than a stated latency or spend threshold. Until then each relationship acquires and keeps its own, which is also the isolation-safe default.

## Gaps recorded
1. No Business Platform write endpoint for acquired knowledge yet (the recorder above).
2. A refresh job for facts past their retention is not built; stale facts simply stop being served.
3. The existing evidence-reference limit forces the quote into the value; confirm the value-size limit holds for long quotes.
