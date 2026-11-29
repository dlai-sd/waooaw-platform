# ADR-058 - Optional Modalities Never Gate The Core Conversation

**Status:** PROPOSED - awaiting Founder acceptance (the Founder reviews through the pull request)
**Date:** 2026-11-29
**Decision owner:** Enterprise Architecture (INST-004)
**Authorization:** Founder-requested bounded architect call, 2026-11-29, after the Demo live walk on branch `ib/180/demo-live-walk-forward-fixes`
**Work Contract:** none assigned; the Solution Architect decomposes any implementation contract after acceptance
**Constitutional basis:** C-023, C-049, C-059, C-063
**Drivers:** AD-009 (Security by Design), AD-013 (Conversational Configuration Completeness), AD-015 (Multilingual Voice Interface)
**Preserved decisions:** ADR-014, ADR-051, ADR-052, ADR-053; `agent-experience-platform-architecture.md` sections 6.6 and 6.8

## Context

In the Demo live walk (2026-11-29) every conversation read returned HTTP 500. The Business Platform singleton
`AesVoiceContentProtector` throws "Voice:ContentEncryptionKey is required." when constructed, and
`ChannelNeutralConversationController` (the text conversation used by web, WhatsApp and the future mobile app) depends on it.
The setting exists only in docker-compose and in no Azure environment. A missing OPTIONAL modality therefore blocked the CORE
conversation, and the failure surfaced per request rather than at start-up or at the release gate.

ADR-052 makes the channel-neutral Business Platform path the one relationship conversation for every channel.
`agent-experience-platform-architecture.md` 6.6 states "Voice is a modality" with per-modality parity, and 6.8 states mobile
must need no new endpoint. Neither says which capability is core and which is optional when configuration is absent.

## Decision (proposed)

1. **Core and optional.** Text conversation through the channel-neutral Business Platform path is the CORE capability of
   every channel. Voice, and any future modality (push, images, other media), is an OPTIONAL capability with its own
   feature state.
2. **Honest degradation.** A missing or misconfigured optional capability degrades to an honest "not available" state for
   that modality only (C-049). It never fails, delays or changes the core conversation, and it never serialises as success.
   A voice-bearing message in that state is rejected or answered as unavailable for voice; text on the same relationship
   continues unchanged.
3. **No per-request discovery.** A core code path must not construct, or take a hard dependency on, an optional capability
   in a way that throws per request. Optional capabilities are resolved lazily or behind an availability interface and report
   their state; construction failure is captured as state, not raised into the core path.
4. **Validation moment.** Required configuration is validated once at start-up and by the release gate, not discovered per
   request. Required configuration fails start-up loudly and early; optional configuration reports an availability state that
   the release evidence records.
5. **Environment mapping.** Every setting the Business Platform requires MUST be mapped in every environment definition
   (compose and each cloud environment). A contract test proves that each required setting has a mapping in every environment
   definition, so a value present only in compose cannot reach release unnoticed.
6. **Secrets.** Secret values (including content-encryption keys) are provisioned through the secrets lifecycle of ADR-014
   (Key Vault in cloud), referenced by name from the environment definition, and are never printed, logged or placed in
   evidence. Evidence records presence and version state, not value (C-063).
7. **Modality parity preserved.** This ADR does not weaken section 6.6 parity: where voice is available, P0 actions such as
   STOP work by voice as well as text. Parity applies when a modality is available; unavailability is disclosed, not hidden.
8. **No new endpoint.** Mobile continues to need no new business endpoint (6.8); modality availability is part of the existing
   capability negotiation in 6.6 (channel class, modality, block versions).

## Alternatives Considered

| Alternative | Decision |
|---|---|
| A. Optional modality degrades independently; required settings validated at start-up and in the release gate | Accepted: preserves the core, keeps failures early and honest |
| B. Treat the voice key as required for the whole Business Platform | Rejected: couples text for web, WhatsApp and mobile to one optional modality; blocks the core on a non-core secret |
| C. Supply a default or placeholder key when missing | Rejected: silently weakens protection and hides missing secrets (C-049, AD-009) |
| D. Catch the exception at the controller and return an empty conversation | Rejected: manufactures a false empty state; the failure must be modality-scoped and honest, not core-scoped and silent |
| E. Rely on manual environment checks | Rejected: this walk shows the gap survives manual review; a contract test is deterministic |

## Consequences

**Positive:** a voice misconfiguration cannot take down text conversation; configuration gaps are found before customers;
required-versus-optional becomes explicit per setting.
**Negative:** a required-versus-optional classification and an availability interface must be maintained; the contract test
adds a release-gate input.

| Risk | Control |
|---|---|
| A setting is wrongly classed optional and a core feature degrades silently | Classification is reviewed with the Work Contract; core capabilities have a start-up check |
| A setting exists in compose but not in cloud | Environment-mapping contract test (rule 5) |
| Secret leaks while diagnosing | Rule 6; evidence carries presence and version only |
| Degraded voice looks like success | State is serialised as unavailable (C-049, CEW-FIT-09) |

## Architecture Fitness Checks

| ID | Check |
|---|---|
| F1 | With the voice setting absent, an authenticated text conversation read and send succeed on the channel-neutral path |
| F2 | With the voice setting absent, voice reports "not available" and nothing else changes |
| F3 | Starting the Business Platform without any required setting fails at start-up with the setting name and no value |
| F4 | Every required Business Platform setting has a mapping in every environment definition (compose and each cloud environment) |
| F5 | No log, evidence or response contains a secret value |

## Reversibility

Before acceptance this ADR may be rejected or amended with no runtime effect. After acceptance, an optional capability may be
promoted to required by a superseding decision naming its start-up and release-gate consequences.

## Decisions Not Made Here

Which concrete Business Platform settings are required versus optional (the Solution Architect classifies them from code and
environment definitions); the cloud secret names and the key-generation and rotation procedure (secrets lifecycle, ADR-014);
the mechanism of the contract test.

## Implementation Boundary

This ADR authorizes no code, configuration, secret, deployment or workflow change. Implementation requires a Work Contract.
