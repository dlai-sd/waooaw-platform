---
name: whatsapp-cloud-api-engineering
description: "Use when: building, reviewing or diagnosing WhatsApp Cloud API behaviour in the platform: webhooks, outbound sends, delivery status, templates and the 24-hour window, limits and budgets, retries and error codes, opt-in and STOP."
---

# WhatsApp Cloud API Engineering

## Required method

1. Read the whole message path in code before any run: inbound webhook, signature check, claim or
   idempotency, journey or guest handler, reply record, outbox, provider send, status callback.
2. Name the exact limit that applies before blaming the product: Meta's limits (below) or our own
   activation authority (maximum messages, per minute, spend; every inbound, reply and retry counts).
3. Prove behaviour on the stored outcome (message record, receipt, status), not on delivery to a handset.
4. Classify every provider error as permanent or transient before choosing retry or stop.
5. Log one structured, sanitized outcome per inbound message: status, journey stage, reason code. Never
   content, tokens or numbers.

## Platform facts to design and test against

- Webhook: verify `X-Hub-Signature-256` on the raw body; Meta redelivers, so handling is idempotent on the
  provider message id; answer 200 fast and work asynchronously.
- Outbound: free-form text only inside the 24-hour customer-service window opened by the customer's last
  message; outside it a pre-approved template is required (approval takes about 24 to 48 hours; plan for
  rejection rounds).
- Limits: about 80 messages a second per number by default; one message every 6 seconds to the same user
  (error 131056) with limited bursts; throughput errors 130429 and 131057; unique-customer tiers per rolling
  24 hours. Queue sends and back off; never retry in a tight loop.
- Status callbacks (sent, delivered, read, failed) arrive separately from the send call; treat them as the
  delivery truth and keep them idempotent.
- Errors: undeliverable or invalid recipient (for example 131026) is permanent: stop and record, do not
  retry. Re-engagement outside the window (131047) needs a template. Rate and throughput errors are
  transient: retry with backoff.
- Consent: opt-in before business-initiated messages; STOP is honoured at once and never re-enabled by a
  later link or message.

## Evidence

- The limit or rule in force, the count against it, and the stored outcome code for the message
- Permanent versus transient classification of each provider error seen
- Idempotency proof: the same provider message id delivered twice changes state once

## Stop conditions

Stop when a run would spend limited messages without a simulator or test number. Do not raise an
activation limit, activation reference or spend cap: those are the Founder's authority. Do not conclude
"works" from an HTTP 200 on the webhook; it says the message was received, not what the platform did.
