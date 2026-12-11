# Request To The Enterprise Architect: May A Booking Confirm Itself On An Exact Payment?

## Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-it-expert-ea-request-auto-confirm-2026-12-11.md` |
| From | Platform IT Expert (Office 10, INST-010) |
| To | Chief Enterprise Architect (Office 04, INST-004), through the Founder |
| Raised | 2026-12-11, at the Founder's instruction in the WC-217 and WC-218 session ("Raise a request to the Enterprise Architect for auto-confirm on exact payment") |
| Work Contract | WC-217 (booking and payment executor, rows WC217-R046 to R060); the answer shapes a later contract |
| Status | **RAISED.** Nothing here is decided. This office does not create or amend an ADR |
| Related | ADR-069 (executors: one CE action type, effect classes, `RESERVATION` and `MONEY_REQUEST`), ADR-071 (kinds `BOOKING_REQUEST`), REQ-10 and FD-3 (no standing rule at launch), `dma-executors-pack.md` section 6 |

## What the platform does today (built in WC-217, verified in code)

1. The owner approves the exact booking terms (act 1) and confirms the slot and account (act 2). Both are recorded as evidence.
2. A hold is placed on the slot and a payment link is created for the exact approved amount.
3. When the provider reports the money captured, the platform checks the amount and currency against the approved artifact. If they match, the hold is marked **paid** and **stays a hold**. If they differ, the booking is left unconfirmed, the owner is alerted and the case goes to reconciliation.
4. `booking.confirm` is the only way a booking becomes confirmed, and it runs the full pre-flight and the Constitutional Engine step with both evidence ids. A payment alone never confirms (`Services/Booking/BookingSettlement.cs`).

## The question

May the platform confirm a booking by itself when the captured payment equals, exactly, the amount, currency and payee the owner approved, so that the customer is not left holding a paid but unconfirmed slot until the owner acts again?

## Why it is not the platform's call

- ADR-069 gives `booking.confirm` the effect class `RESERVATION`, and the contract rule is two owner acts per consequential step. A payment is the customer's act, not the owner's.
- FD-3 and REQ-10 say no standing rule at launch; an automatic confirmation is a standing rule in effect (the owner decides once, the platform repeats).
- Money terms (refund, deposit, cancellation) carry open counsel questions (CQ-BA-5 to CQ-BA-7, CQ-BKP-1 to CQ-BKP-5).

## Options (not a decision)

| Option | What changes | Cost and risk |
|---|---|---|
| A. Keep today's rule | The owner confirms every booking; a paid hold waits for her | Safest; a customer may wait; the digest and a one-tap batch (pack F) keep the load light. **Recommended until counsel answers** |
| B. One-tap confirmation from the owner digest | No rule change: the existing second act, offered as a single tap on the paid hold | Small build; keeps both owner acts; no ADR change |
| C. Auto-confirm on an exact capture | A new ADR-069 addendum: a pre-granted, per-offer, expiring scope that the owner sets once; the platform confirms only when amount, currency, payee, slot and expiry all match | Largest change; needs the EA addendum, a CE rule for the pre-grant, counsel on terms and a Founder decision; must never apply to a first booking from a new contact, a changed price or any spend |

## What this office needs back

1. Which option (A, B or C), or a different one.
2. If C: the addendum text, the conditions of the pre-grant and the evidence record the Constitutional Engine must check.
3. Whether counsel's answers are a precondition.

Until an answer is recorded, option A stays built and nothing automatic is added.
