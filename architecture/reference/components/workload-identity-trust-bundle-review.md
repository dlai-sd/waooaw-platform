# Workload Identity Trust Bundle: Review Against The Industry Standard

**REVIEW FOR THE FOUNDER AND THE CHIEF ENTERPRISE ARCHITECT, NOT A DECISION.** Drafted by the Platform IT Expert (INST-010) on 2026-12-18. No ADR is created here and nothing in the platform was changed by this review.

**Work Contract:** WC-220 (the trigger: ten new route grants broke the headroom test). **Touches:** ADR-046 (workload identity), WC-172 B10 (grouped grants), `scripts/workload_identity_issuance.py`, `infrastructure/workload-identity/registry.yaml`.

## 1. In plain words

The `wid-trust-bundle` is the staff directory and rule book every service reads. It tells a service who the other services are and what each may ask of the others. It is one Key Vault secret, and Azure caps one secret at 25 KiB. It is nearly full, and the Demo deployment refuses to publish it if it is over.

## 2. What we measured

**Real Demo value (read by the Founder from the vault screen, 2026-12-18): 23,057 characters, which is 23,057 bytes, leaving 2,543 bytes under the 25,600 cap.** The vault is private-only, so the Codespace cannot read it (an attempt with the Founder's login was refused with "Public network access is disabled"). The tables below are built from the repository's own issuer test fixture; the Demo vault holds five per-service bundles, and the second table builds the bundle for those five services. The fixture estimate for `main` (23,050) matched the real value to within 7 bytes.

| What | Size |
|---|---|
| Whole bundle, 4-service test fixture, after 6 renewals | 22,186 bytes (limit 25,600) |
| Of that: the route-grant rule book (143 grants) | about 8.9 KB |
| Of that: the services' certificates | about 10.1 KB |
| Of that: certificate authority keys and signature | about 2.8 KB |

| Estimated for the five Demo services | `main` | This branch (WC-220) |
|---|---|---|
| Freshly issued | 17,491 | 18,184 |
| After 6 renewals (48 hours) | 23,050 | 23,731 |
| Spare room under 25,600 | 2,550 | 1,869 |

Findings:
- Repository rule (WC-172 B10): keep 4 KiB free. Real Demo already has less than that (2,543 bytes free); the 4 KiB test uses the 4-service fixture, which is why it passed on `main`. The rule is already breached in the real environment, and this review treats that as the underlying issue.
- With the WC-220 grants the real bundle would be about 23,900 bytes. The deployment would still pass.
- **Measured from the real value (23,057 bytes, 2026-12-18):** route grants 9,295 bytes (109 grants in 8 caller-target pairs; `business-platform` to `billing-engine` alone is 56 grants, 4,525 bytes). Service data 10,583 bytes, of which the delegation certificates are about 8,330: only the three signing services (`ai-runtime`, `business-platform`, `professional-runtime`) hold them, three each at about 930 bytes. The authority certificates are written twice: `root_pem` (662) plus `intermediate_pem` (674) are repeated in `ca_bundle_pem` (1,334), so about 1.3 KB is duplicate text.
- **Growth is bounded, not unbounded.** Each signing service holds three overlapping certificates (valid from 2026-12-17 17:59 to 2026-12-19 10:29, none expired), so renewals replace certificates and do not pile up. This corrects the fixture's "grows per renewal" reading: the test shows the steady state, not endless growth. Real growth comes from new grants (about 85 bytes each) and new services (about 0.4 KB for a service that does not sign, about 3.2 KB for one that does).
- **The Demo bundle holds only 109 of the 143 registry grants.** The 22 adapter grants and the 2 constitutional-engine grants are not in it, because those services are not issued in Demo. They therefore cost Demo nothing. All ten WC-220 grants are between issued services, so they do count.
- With the ten WC-220 grants the real bundle would be about 23,900 bytes (10 grants at about 85 bytes each is about 850), leaving about 1,700 free. About 20 more grants, or one more signing service, reaches the cap.

## 3. Why this matters for deployment

The deployment workflow (`.github/workflows/deploy.yaml`, named Environment Deployment) has a step "Issue workload credentials and prove Business Platform uses them". It runs `scripts/goal006_wid_gate.py`, which runs the issuer. The issuer raises an error and publishes nothing if the bundle is over 25 KiB (`workload_identity_issuance.py`, the two `MAX_SECRET_BYTES` checks). A bundle that is too big would fail the deployment at that step.

The real bundle would still fit with this branch, with about 1.7 KB to spare. That is too thin to rely on.

## 4. How it differs from the industry standard

| Job | Standard (SPIFFE, with policy kept apart) | What we do | Consequence |
|---|---|---|---|
| Trust: who is the authority | A trust bundle holds only the trust domain's authority keys. The SPIFFE spec describes it as "an object containing a trust domain's cryptographic keys" (spiffe.io, SPIFFE Trust Domain and Bundle). It changes rarely and stays small. | The same secret also carries every service's certificates, and its size grows with each renewal in the test. | The shared secret grows with every service and every renewal in the test. |
| Identity: who is this service | Each service holds its own short-lived certificate. Others validate it against the trust bundle. | We already publish a per-service secret (`wid-bundle-*`), but the shared bundle repeats certificates too. | Duplication, and growth for every consumer. |
| Authorisation: who may ask what | Kept in a separate policy that each service loads for itself, such as a mesh authorisation policy or a policy engine. | All 143 grants, for every caller and every target, sit in the one shared secret. | Every service carries every other service's rules. Each new feature grows the shared secret. |
| Storage | Small items with their own lifecycle. | One secret against a hard platform cap. | The cap sits on the critical path of every deployment. |

This is a design consequence, not a mistake in one change. The structure is sound for a handful of services and stops scaling as features add routes.

## 5. Options

| | What changes | Effort and risk | Room gained | Recommendation |
|---|---|---|---|---|
| **A. Compact the grant format** | A shared route prefix in the grouped form. The five readers of the format change: Python in billing-engine, ai-runtime, agent-adapters, professional-runtime, and C# `InferenceWorkloadValidator`. | Medium. Security-sensitive parsers in two languages. | About 1.8 KB | A stopgap only. |
| **B. Move the rules out of the shared secret** | One small policy secret per target service (`wid-policy-<service>`), holding only the grants that target it. The shared bundle keeps authority keys, and certificates only if they are still needed. Each service loads its own policy. | Larger: issuer, five readers, the manifest signature, and the tests. Needs an ADR-046 amendment. | Takes the grant list (about 9 KB) out of the shared secret and removes its growth. | **Recommended target.** |
| **C. Smaller steady-state parts** | (1) Keep two delegation certificates per signing service instead of three (about 2.8 KB), if the rotation overlap allows it. (2) Write the authority certificates once instead of twice (about 1.3 KB); the readers in all five services use both forms today, so they change too. | (1) Small to medium and changes rotation behaviour, to be verified against ADR-046. (2) Medium: format change across the readers. | Up to about 4 KB combined | Worth checking first, alongside B. |
| **D. Relax or ignore the 4 KiB rule** | Change the test threshold. | One line, but it removes a safeguard and the cap stays on the deploy path. | None | Not recommended. |

## 6. What is not junk

The trading-adapter grants (11) and digital-marketing adapter grants (11) are not junk. A contract test (`tests/contract/test_agent_runtime_adapter_contract.py::test_openapi_operations_have_exact_pr_only_route_grants`) requires exactly these grants. The adapter qualification script uses them as well. They are not in the real Demo bundle (see section 2), so they cost Demo nothing today. Removing them is a contract change, so this review leaves them alone.

The 29 grant names that appear in no code are mostly names that live only in API spec files. The routes themselves are in the code. No grant was proven unused.

## 7. Decisions needed

- **Founder:** which direction (B recommended, C first), and whether a Demo deployment of the WC-220 branch waits for this.
- **Enterprise Architect:** record the ADR-046 amendment for the chosen option. This review is an input to that, not a substitute.
- **Not decided here:** whether the rotation overlap can safely drop from three delegation certificates to two; it needs the issuer settings and ADR-046.

## 8. Verification limits

- The real Demo size and structure come from one reading (23,057 bytes, 2026-12-18), pasted by the Founder and analysed in Docker; the value itself is not stored in the repository. The Key Vault version list shows 25 versions since 2026-11-24, so the size over time was not read.
- The WC-220 figure (about 23,900) is the real size plus ten grants at about 85 bytes each, not a measurement.
- The fixture tables in section 2 use the repository test setup and are kept for comparison.
- Whether the shared bundle's certificates are all needed by readers other than the per-service secrets was not traced.
