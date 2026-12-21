# WC-224 Milestone B: Proposed Decisions, Gate Evidence and Boundaries

**Status:** PROPOSED. **This record does not authorise Milestone B implementation, any expenditure, any approval, any deployment or the live proof.** It is a plan for the Founder to adopt, amend or decline.
**Date:** 2026-12-21
**Prepared by:** Chief Enterprise Architect (Office 04), following a read-only check of the repository and the Founder's design review
**Governs nothing.** It supports `work-contracts/WC-224-first-dma-skill-outcome-proof.md` (Milestone B, requirements WC224-R018, R019, R020 and R034) and the specification `architecture/reference/components/dma-first-proof-outcome-verification-spec.md`.
**Branch note:** kept apart from the Milestone A implementation branch on purpose. Planning for Milestone B must not acquire authority by sitting beside Milestone A code.

## 1. Where things stand

| Item | State |
|---|---|
| Milestone A | Authorised by the Founder (2026-12-21), implemented and merged as PR #739 (`c40fe8f2`, 2026-12-21) |
| Milestone B | **Blocked and not authorised** |
| Milestone C | Not authorised |
| Fetch-worker spend, authentication approval, terms-of-use approval, Demo deployment, running the live proof | **Not granted** |

## 2. The five proposed defaults

Each is a recommendation for a narrow first proof, not a production architecture decision.

| # | Gate | Proposed default | Boundary |
|---|---|---|---|
| 1 | Fetch worker (WC212-R111) | Use the existing worker so the agent can read the owner's site through `site.audit`. The agent must find the gap itself, so a human-supplied gap is not a substitute. | Needs the Founder's explicit spend authorisation and a separate authentication and security decision (Security Architect and Enterprise Architect). No deployment or spend is authorised by this record. |
| 2 | Rendered view | A small, proof-lane-only Playwright observer built on the existing Desktop Chrome journey harness (`tests/journey-acceptance`). | A fresh anonymous session, the ordinary public URL, browser-rendered content, the recorded browser version, viewport and relevant cache conditions. No redesign of the production fetch worker. |
| 3 | Terms of use | Document the owner's consent as a **necessary** authorisation to inspect the owner's own site. | **Consent alone does not establish that every applicable hosting, platform or website term permits automated observation.** The terms decision stays open until those terms are checked. The fetch client already honours `robots.txt`; the proof observer must too. |
| 4 | Test business | One genuine, Founder-controlled business website with one real factual or business-description gap, and an owner or editor able to make the approved change within seven days. | The P7 readiness gate (WC218-R229) must be met: a stated `domain_hosting_control` fact and a brand kit. No credential is ever supplied to the professional. |
| 5 | Demo and wiring | A proof-lane driver script outside production code, run on a Founder-authorised Demo deployment, with a baseline comparison of Demo against `main`. | Confirm the context flags and runtime dependencies first. No production wiring, no autonomous publication. |

## 3. Two architectural decisions to preserve

1. **Observation stays separate from execution.** The observer inspects the public website independently. It never uses the owner's authenticated or editing session to establish success. The owner or editor makes the change; WAOOAW independently verifies it. This keeps the central claim honest: WAOOAW is supported by what an ordinary visitor can actually see.
2. **The proof tool is not a new production subsystem.** The observer is a temporary, bounded proof instrument. It reuses the existing browser harness where practical, records its own version and observation conditions, and produces the evidence contract WC-224 already defines. If production later needs browser-rendered observation, that gets its own architectural decision and Work Contract.

## 4. Outstanding Founder decisions and external dependencies

| Gate | Needs from the Founder | External dependency |
|---|---|---|
| 1 | Written spend ceiling; the authentication and security decision | Security Architect and Enterprise Architect decision; the isolated worker environment |
| 2 | Authorisation to build the proof-lane observer as part of Milestone B | None |
| 3 | The terms decision, after the site's hosting and platform terms are checked | The terms of the site's host or website builder |
| 4 | Nominate the business, its URL and the gap; name who edits the page | Authorised ownership of the business and its website |
| 5 | Authorise the Demo deployment | A clean Demo baseline against `main` (compare the last Environment Deployment run's head commit and the web and business-platform revision times) |

## 5. Evidence that closes each gate

| Gate | Evidence |
|---|---|
| 1 | The Founder's written spend authorisation; the recorded authentication decision; the worker running on Demo in its own network with no secret in its environment; its independent negative tests passing; WC212-R111 updated by its owner |
| 2 | An observer specification approved with Milestone B; observation records carrying the renderer version, the viewport, an anonymous session and cache conditions, produced under conditions comparable to the baseline |
| 3 | A written review of the site's hosting, platform and website terms on automated access; the owner's consent record; the Founder's recorded terms decision; confirmation that the observer honours `robots.txt` |
| 4 | Evidence of ownership; the page URL, the identified gap and the editor; the `domain_hosting_control` fact and a brand kit present in the relationship context; a record that no credential was shared |
| 5 | The Demo versus `main` comparison; confirmation that the required context flags are on; the driver's specification approved with Milestone B; the Founder's Demo deployment authorisation |

## 6. Explicitly unauthorised

Fetch-worker spend; authentication or security approval; terms-of-use approval; any Demo deployment; writing or running the proof-lane observer or driver; contacting the test business; a pull request, push or platform-state refresh for Milestone B work from this record (the docs-only pull request that carries this record was separately approved by the Founder on 2026-12-21); any change to production code; any change to WC-224, its specification or its ledger.

## 7. Gate 4 candidates (Founder, 2026-12-21)

The Founder confirmed he controls both businesses and their websites. This is a proposal that the Founder accepted in conversation ("ok done"); it does not authorise Milestone B, contact with either business, or running the proof.

| | `dlaisd.com` (rehearsal) | `yashus.in` (proof of record) |
|---|---|---|
| Business | DLAI Satellite Data (OPC) Pvt Ltd, a single-page crop-insight site | Yashus Digital Marketing Pvt Ltd, a Pune digital marketing agency, WordPress |
| Editor | The Founder (owner, approver and editor) | To be named by the Founder (the person at Yashus who already edits the WordPress site) |
| `robots.txt` | None (404 on 2026-12-21), so no automated-access limit is stated | Blocks only admin, author, search and product-tag paths; public pages open |
| Open items | How the page is edited; the host; the host's terms; the `domain_hosting_control` fact; a brand kit | The host; the host's terms; the editor's name; the `domain_hosting_control` fact; a brand kit |
| Caution | The Founder is owner, approver and editor, so it looks self-run; avoid the changing figures ("Data updated: 2 weeks ago", crop percentages) as the target | It is a marketing agency, not a typical small-shop customer |

Rules for both: the professional finds its own gap, and a human-supplied gap is not a substitute; the owner or editor makes the change; no credential is shared with WAOOAW; WAOOAW verifies as an anonymous visitor. Only the public home pages were read, once, to judge suitability; no proof was run and no one was contacted.

`cp.demo.waooaw.com` (the WAOOAW portal) was considered and set aside as the proof target: it is WAOOAW's own product, a change to it is a code deployment rather than an owner edit, observing it would grade WAOOAW with WAOOAW's own evidence (Amendment A-003), and Demo is stopped daily (it returned 404 at 16:37 UTC). It may later serve to test the observer without being claimed as a customer outcome.

## 8. How this record is used

The Founder may adopt, amend or decline it. If adopted, it becomes the reference for a later, separate Milestone B authorisation, which will name its own scope. Adopting this record does not authorise Milestone B.
