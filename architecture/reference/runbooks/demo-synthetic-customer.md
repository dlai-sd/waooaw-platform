# Demo throwaway customers and customer walk

**Status:** tooling, report-only. Demo only. Nothing here changes a Production or UAT environment.

## Why this exists

The public identity edge denies the Keycloak admin API, so a test customer can only be created from inside the Demo
network. `scripts/demo_synthetic_customer.py` does that with a short-lived Container Apps job that runs as the existing Demo
deployment identity, then registers each customer as synthetic through the platform marker route and writes the sign-in
details to a private file outside the repository (`/workspaces/.synthetic-customers/<run>.json`, mode 600).

The utility runs only in Docker, through `scripts/run_demo_synthetic_customer.sh`: it starts `scripts/demo_synthetic_customer.py`
inside the Azure CLI image (`mcr.microsoft.com/azure-cli`, override with `WAOOAW_AZURE_CLI_IMAGE`) as the calling user
(`--user $(id -u):$(id -g)`, `HOME=/tmp`), so the sign-in files it writes belong to you and the walk can read them. Never run the
script with host `python3`, and never run the image as root: root-owned sign-in files cannot be read by the walk.

```bash
export WAOOAW_AZURE_CONFIG_DIR=/path/to/azure-config      # host folder that holds the Azure login (mounted as the container's az config)
scripts/run_demo_synthetic_customer.sh az login            # once, if that folder holds no login yet
scripts/run_demo_synthetic_customer.sh create --count 2    # about 3 minutes (an in-network job)
scripts/run_demo_synthetic_customer.sh list
scripts/run_demo_synthetic_customer.sh delete --run-id <run>   # or: delete --all
```

The wrapper mounts the Azure config folder and the private sign-in folder (`SYNTHETIC_CUSTOMER_DIRECTORY`, default
`/workspaces/.synthetic-customers`) and nothing else; `--harness-private DIR` also mounts `DIR`. `scripts/run_demo_synthetic_customer.sh az ...`
and `... jq ...` run those two tools in the same image (jq reads its input on stdin).

Add `--harness-private DIR` to also write `run-state.json` so the journey harness adopts these customers.

## Reusable tests

| Script | What it does |
|---|---|
| `scripts/run_demo_customer_walk.sh` | Signs in as a throwaway customer in a real browser, visits every customer and Founder route, records status, headings, tabs, buttons, console errors, failed requests and a screenshot per page, and probes which Founder pages can start a two-factor sign-in. |
| `JOURNEY=explore\|register\|trial scripts/run_demo_customer_walk.sh` | Runs `tests/demo-customer-walk/journey.mjs`: opens Register, signs in, opens the Trial review, and with `trial` confirms it, with `register` fills the profile and stops at the WhatsApp step. Records every API call, status and a screenshot per step. Needs a throwaway customer and the Founder's approval. |
| `JOURNEY=probe PROBE_PATHS=/api/alert-controls/alerts,/alerts scripts/run_demo_customer_walk.sh` | Signs in as a throwaway customer and calls the listed same-origin paths (read-only GETs), printing status, time and a short body for each. Finds which customer API a page depends on and why it fails. |
| `JOURNEY=workspace REL=<relationship> scripts/run_demo_customer_walk.sh` | Checks the current agent workspace: the "Your agent at work" heading, the calendar views, the guide panel, and that "Ask for anything" opens the conversation with its skill select, message box and Send button. Exits 1 when a control is missing. |
| `JOURNEY=firstmessage REL=<relationship> scripts/run_demo_customer_walk.sh` | Sends a first message. Exits 1 unless the send request itself is 2xx and a reply from the professional appears (later read acknowledgements do not count). |
| `JOURNEY=hire`, then `JOURNEY=hiresetup REL=<relationship>`, then `JOURNEY=lifecycle ACTION=Pause\|Resume\|"Change plan"\|"End this Hire"` | The paid Hire, its setup, and the lifecycle actions. The Billing invoice row is checked at the end of `hiresetup` (Billing says "Not started yet" until setup ends); `lifecycle` waits for the Billing heading and exits 1 when the state after the action (Paused, Active, Ending or Ended) is not shown. |
| `scripts/run_acceptance_with_synthetic_customers.sh JOURNEY` | Runs one customer-journey-acceptance journey locally in Docker against those customers; it reads the Key Vault secrets with `az` and `jq` through the same wrapper. `FAST=1` with `PLAYWRIGHT_ARGS="-g S7\scovers"` re-runs one step on the same customers in about 20 to 30 seconds (it keeps earlier results, sessions and the secrets for 30 minutes, and skips compile, probe and finalize; it produces no evidence report). |
| `JOURNEY=revisit scripts/run_demo_customer_walk.sh <persistent run file>` | Signs in again as each persistent customer and checks the platform still knows them: not shown as a visitor, and a Trial agent, an Active Hire or a Paused Hire is still there as its state says. Exit 1 when one is not recognised or has lost something. |

`WALK_USER` picks the customer (`A` or `B`); the wrapper passes it empty when unset and every script then uses its own default
(one shared helper, `tests/demo-customer-walk/signin.mjs`, which also signs in: one csrf fetch, one retry when the start answers 503 or
returns a URL without a state).

Both need `WAOOAW_RUNNER_TYPESCRIPT_IMAGE` (and the Python image for the journey runner).

## Rules the utility already follows (read before changing it)

- Usernames are `acc-<run>-<label>`; the run id is 8 to 12 lowercase letters or digits (the marker route needs 8 or more).
- Passwords satisfy the realm policy: 12 or more characters, an upper-case letter, a digit and a special character.
- The provisioning token lives about 60 seconds, so the in-network job fetches its own and the marker call uses a fresh one.
- In-network calls use only `X-Forwarded-*` headers. Forcing a `Host` header makes Container Apps answer 404.
- Deletion touches only users that carry the prefix and are in the `synthetic` group.

## How a throwaway customer passes the customer identity proof

Business Platform accepts a customer only when the token carries a broker `idp` claim and Keycloak holds exactly one
federated link to that provider. A password user has neither, so the first live run (2026-11-26) showed "Access not
permitted" on every customer page. The fix needs no Business Platform change:

- The Demo realm declares an admin-only user attribute `synthetic_idp` (only `google` or `facebook`; users cannot view or edit it).
- The `waooaw-web` client maps that attribute to the `idp` claim. The mapper exists only when the acceptance provisioner is enabled (Demo).
- The utility sets `synthetic_idp=google` and creates one fake federated link (`synthetic-<username>`) for each throwaway user.
- Real brokered users are unchanged: they have no such attribute, so their `idp` still comes from the broker session.

This works only after the deploy that carries the realm change has re-imported the realm.
The Founder-page step-up probe and the public pages do not depend on it.

## Registration code for a throwaway customer

A real customer's WhatsApp code is sent through Meta and costs money. A throwaway customer never uses it. When
`AcceptanceSyntheticTenants__Enabled` is true (Demo and test only; the platform refuses it in Production) and the customer
is registered as synthetic, Business Platform answers the WhatsApp registration step with the fixed test code
(`AcceptanceSyntheticTenants__TestVerificationCode`, default `123456`) and sends nothing, so no template and no budget is used.

- The check is server-side: the customer must be in the synthetic registry written by the marker route. A real customer is never affected.
- Each throwaway customer gets its own fictitious number in the `+1555xxxxxxx` range (stored in the sign-in file as `mobile`),
  so two throwaway customers never share a number.
- `JOURNEY=register scripts/run_demo_customer_walk.sh` enters that number and the code, confirms it and completes registration.
- The real WhatsApp delivery (`waooaw_registration_otp`) is a separate, Founder-approved live check with a real number.

## Returning customers (persistent customers)

Throwaway customers are created and deleted in one run, so they can never show what a deployment or a restart does to a person
who registered earlier. Persistent customers can (WC-190). They are kept by `delete --all` and checked after every deployment.

```bash
scripts/run_demo_synthetic_customer.sh create --persistent --count 4   # run id persistent01; states A registered, B trial, C hire, D paused
# Put each in its state once, with the walk journeys (WALK_USER picks the customer):
#   A: JOURNEY=register          B: JOURNEY=register then JOURNEY=trial
#   C: JOURNEY=register, JOURNEY=hire, JOURNEY=hiresetup REL=<relationship>      D: as C, then JOURNEY=lifecycle ACTION=Pause
# After every deployment and every Start:
scripts/run_demo_synthetic_customer.sh verify-persistent               # same Keycloak user id for each? exit 1 when one changed or is missing
JOURNEY=revisit scripts/run_demo_customer_walk.sh /workspaces/.synthetic-customers/persistent01.json test-results/revisit
scripts/run_demo_synthetic_customer.sh delete --all --include-persistent   # only when the Founder wants them gone
```

Why the id check matters: the platform binds a customer to the Keycloak user id (`sub`). A deployment that deletes and
recreates a user gives it a new id, and the registered customer is then shown as a visitor (the log says
`Customer session decision kind=registration-required`). The Keycloak migration job now stops a deployment that changes the id
of a kept user; `verify-persistent` and the revisit journey prove it from the outside.

When it happens to a real Demo customer: the Founder opens Operations, Customers, finds the customer, and presses
"Re-link sign-in" (a fresh sign-in is asked first). The platform asks Keycloak which one enabled, email-verified user holds the
customer's stored Google subject and binds the same account to it. If the customer has not signed in since the user was
recreated, the answer is "No new sign-in was found": ask them to sign in once with the same Google account, then press it again.
Every other answer changes nothing and says why.

Prefer restoring the original id (WC-192): a re-link to a NEW id leaves the customer's profile and settings under the original id,
so Profile, Settings and the layout answer 404 (log `IDENTITY_RESOURCE_NOT_ACCESSIBLE` on `/api/v1/identity/profile`). Instead,
create the Keycloak user again with its ORIGINAL id (`kcadm create partialImport` with `"id"` and the Google
`federatedIdentities` link; the original id is the registered subject shown by the earlier re-link log or the platform record)
and press "Re-link sign-in": when Keycloak holds the original id, the original sign-in is turned back on and the answer is "the
customer's original sign-in is back on".

## Secrets the Founder can see and check

Azure Key Vault screen (Founder, Azure sign-in): lists the secret names with their type, last update and who wrote them; an
identifier (a name ending in `key-id`, `client-id`, `app-id`, `account-id`, `tenant-id`, `username`, `url`, `host` or `domain`)
is shown in full; a credential is shown as its last four characters, length and a fingerprint (to compare with a provider
dashboard without showing it); "Show full value" needs a fresh Google or multi-factor sign-in and writes one audit line (name
and version, never the value); "Test Razorpay keys" makes one read-only call to Razorpay with the pair in the vault and says what
it answered. A changed value reaches an app only when that app restarts or is deployed again.

## Evidence of a professional reply (WC-191)

After a professional's reply finishes, the Business Platform asks the Constitutional Engine to record it (`PROFESSIONAL_REPLY`,
Executed, the reply's message id as the action instance id, a fingerprint and no reply text). The reply label changes from
"Evidence pending" to "Evidence recorded" within a few seconds; a customer who has the conversation open sees it without a
reload. When the engine is unavailable the reply is unchanged and the label stays pending while the recording is retried
(30 seconds, doubling, at most every hour). To check a reply on Demo: send a Trial message, wait for the answer, and confirm the
label; log line `Professional reply evidence recorded` carries the message id and the engine record id, and
`Professional reply evidence not recorded; will retry` carries the attempt count. Replies that were stopped or cancelled, and
system notices, are not recorded.

## WhatsApp lane (WC-196: channel parity, switch journeys J1 to J9)

The acceptance harness drives the customer's WhatsApp side without a phone and without Meta. Implemented by
`tests/journey-acceptance/lib/whatsapp.ts`; the journeys are steps `S28a` to `S28i` of
`validation/acceptance/plans/slice-6-agent-operation-dma-journey.v1.yaml`, run by `tests/journey-acceptance/specs/s28-agent-operation.spec.ts`.

**How the driver works.** It builds the Meta cloud-api inbound body (`messages[0]` with `from`, `id`, `timestamp`, `text.body`), signs the
raw body with the environment's webhook secret (`X-Hub-Signature-256: sha256=<hex HMAC-SHA256>`) and posts it to
`/api/v1/channels/whatsapp/webhook` on the WhatsApp callback host. The same provider message id always produces the same body and
signature, so a repeated delivery is a real replay. It then reads what the platform recorded as the reply to the synthetic tenant (delivery
to a non-sandbox number is suppressed, so the recorded text is the evidence).

**Rules (never relaxed).**

- The driver never calls Meta. It refuses a callback origin on a Meta domain (Graph, Facebook, WhatsApp, Meta) before sending anything.
- It sends only from the registered sandbox number and refuses any other sender.
- Nobody is asked for a real customer number or a code. The sandbox number and the webhook secret come from the acceptance Key Vault
  (`acceptance-whatsapp-sandbox-recipient`, `acceptance-whatsapp-webhook-secret`) through `ACCEPTANCE_WHATSAPP_SANDBOX_RECIPIENT` and
  `ACCEPTANCE_WHATSAPP_WEBHOOK_SECRET`; the callback origin, business-account id and phone-number id come from
  `ACCEPTANCE_WHATSAPP_CALLBACK_ORIGIN`, `ACCEPTANCE_WHATSAPP_WABA_ID` and `ACCEPTANCE_WHATSAPP_PHONE_NUMBER_ID`. A missing name makes the step
  BLOCKED-BY-FLAG naming it; no value is ever defaulted or committed.
- The seeding route and the outbound-read route exist only when acceptance mode is on (Demo). They answer 404 when it is off, and they are absent in UAT
  and Production; a Business Platform test proves it. A 404 from the seeding route makes the step BLOCKED-BY-FLAG.

**Routes** (Keycloak token with realm role `acceptance-provisioner`, the same guard as the other acceptance routes):

| Purpose | Route |
|---|---|
| Register the one sandbox recipient (existing) | `PUT /internal/v1/acceptance/runs/{runId}/sandbox-recipients` with `{"recipient":"+..."}`; done by each journey before it sends |
| Seed the synthetic customer's profile labels and a small plan (synthetic origin) | `POST /internal/v1/acceptance/runs/{runId}/operation-seed` with `relationshipId`, `labels` and `items` (kind `CONTENT` or `PLAN_NODE`). The platform finds the tenant itself among the run's synthetic tenants (the web exposes no tenant or participant id) and returns its `tenantId` for the outbound read; a relationship outside the run answers 403 |
| Read the recorded WhatsApp replies | `GET /internal/v1/acceptance/runs/{runId}/whatsapp-outbound?tenantId=<id>&limit=20`, newest last |
| End the run (cleanup, existing) | `DELETE /internal/v1/acceptance/runs/{runId}`: deactivates the run's synthetic subjects and recipients; the harness then removes the Keycloak users. Seeded items are hidden after each journey |

**WhatsApp words used.** `PLAN` (also `STATUS`, `NEXT`, `PENDING`) lists up to three waiting items as `1. Title (v2) - needs approval`. `APPROVE <number> V<version>`
approves a content item at once; for a plan node the platform asks `YES <number> V<version>` to confirm. A changed version is refused with the new version
shown. `EMERGENCY STOP` stops. Contract and payment decisions are answered with the secure web link and change nothing.

**The journeys.** One hired agent and its relationship are shared by the journeys of a run, so the run order is fixed: J4 first (the profile is not yet
confirmed, and J7's labels confirm it), then J7, J1, J2, J3, J5, J8, J9, and J6 last (it stops the relationship). Each journey seeds its own uniquely titled
items and hides them at the end. The portal allows 10 link actions an hour from one address, so a run that fails to link must not be repeated within the hour.

| Journey | Step | What it does | Expected readings |
|---|---|---|---|
| J1 | `S28a` | Lock the month theme on the web, `PLAN` and `APPROVE` item 1 on WhatsApp, open the web | WhatsApp lists the item with its version; the web shows it approved via WhatsApp; the platform records the version and channel `WHATSAPP` |
| J2 | `S28b` | Approve on WhatsApp, edit the page on the web as a new version, `PLAN` again | The WhatsApp approval is kept; the next `PLAN` lists the new version as waiting |
| J3 | `S28c` | Edit on the web, then approve the old version on WhatsApp | Refused with the new version shown; nothing approved |
| J4 | `S28d` | Profile not confirmed: `STATUS` on WhatsApp and the web conversation | Both say the profile is needed; the profile mode is not ready. The agent-side refusal needs a signed workload call and is proved by Business Platform tests |
| J5 | `S28e` | `APPROVE CONTRACT` and `PAY NOW` on WhatsApp | Each reply carries the secure link; no plan item changes |
| J6 | `S28f` | Emergency Stop on the web, then approve on WhatsApp | Refused with a reply that says approvals are stopped; the item stays unapproved; the platform shows the relationship stopped |
| J7 | `S28g` | Waiting plan item for a customer outside the 24-hour window | The portal alert is shown; WhatsApp carries the template text or the alert says why it was held; never silent |
| J8 | `S28h` | The same signed `APPROVE` delivered twice with one message id | Approved once; no second approval reply; the platform item is not written again |
| J9 | `S28i` | After J1, a separate second sign-in as the same customer (a returning customer, not a new one) | Sees the item approved via WhatsApp with version and channel. Satisfies WC-195 R019. The second-day leg is read only when this customer's state is from an earlier UTC day; on the same day the step is NOT-WITNESSED, never PASS |

**Run it.** Only after the Founder has started a deployment that carries the build and the driver names above are available to the acceptance
identity: `scripts/run_acceptance_with_synthetic_customers.sh slice-6-agent-operation-dma-journey`. Until then each journey reports BLOCKED-BY-FLAG with
"(owner: Founder deploys, author reads back)". Results are read from the acceptance report, not from this page.

## Social connections lane (WC-199: slice 7, steps S32 to S39)

Plan `validation/acceptance/plans/slice-7-social-connections.v1.yaml`, run by `tests/journey-acceptance/specs/s32-social-connections.spec.ts`. YouTube is
driven through the saved Google session of the Founder's test account (see `acceptance-sandbox-setup.md`); a stale session, a missing key or a
platform that the build does not offer reports BLOCKED-BY-FLAG with its owner, never a pass.

| Step | What the synthetic customer does | What must hold |
|---|---|---|
| S32 / S32b | Pastes the test channel id (then bad text and an unknown id) into the public lookup | Channel name and latest videos match YouTube; YouTube declares no posting; refusals are plain client errors with no key or stack trace |
| S33 / S33b | Reads the platform cards on `/connections`, then in Our Business | Four platforms declared; Connect only when offered and configured; honest "not available"; no sideways scroll; section above the business questions |
| S34 / S35 | Connects the test channel (consent), presses Test connection | Read-only scope only, test channel id, no token; titles match YouTube; Last checked moves |
| S36 | Signs in again in a new session, tests again | Same connection and connected time, no Google page |
| S37 | Second customer lists, tests and disconnects the first customer's connection | Nothing visible; both refused; first customer still Connected |
| S38 | Next-day run on the same customer, reading before any action | Still Connected and Last checked is newer than at the end of the earlier run |
| S39 | Disconnects | Connect offered again; stored access deleted; no active connection. Google's own revoke is not witnessed (the stored token is unreadable to the harness) |

**Two-day proof.** Day 1: run with `ACCEPTANCE_KEEP_YOUTUBE=1` (S39 then reports NOT-COVERED and the connection is kept). Day 2: run again on the same
customers (`HARNESS_PRIVATE` carries the recorded values) without the flag: S38 compares, S39 disconnects. A run less than six hours after the earlier one reports
NOT-COVERED for S38, because the daily health pass has had no time to act.

**Regression of the earlier journeys.** Run, in this order, on desktop and then on a phone: slice-1 (S6 and S6b now read the Facebook connection by provider, so a YouTube
connection on the same customer cannot be mistaken for it), slice-2, slice-3, slice-4, slice-5, slice-6 (J1 to J9), then slice-7. A Terraform deployment resets
`ProviderConnections__YouTube__VerificationRecorded`; if it is off, S34 reports BLOCKED-BY-FLAG ("YouTube Connect is not offered") and S33 still passes because the card says so honestly.

**Not covered by a synthetic customer, by design.** Posting through the broker (R009, R011), snapshots and their retention (R010), the quota guard (R012), YouTube posting (not built) and LinkedIn Connect (no LinkedIn test member). The Business Platform tests carry these.
