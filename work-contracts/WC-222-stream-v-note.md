# WC-222 Stream V note: View as customer (WC222-R002)

Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
Constitutional basis: C-001, C-059, C-063

## What it does

A Founder opens **View as customer** (Founder menu, Customers and money), chooses one registered customer (masked name and
contact, from the Operations customers read) and sees My agents, Marketplace, Alerts, Profile, Billing, Settings and the
relationship pages as that customer sees them. A banner names the customer (masked), says the page is read only, links the
customer pages and has an **Exit view** button. The customer is not told and sees nothing.

## How it is made safe

| Rule | Where it is held |
|---|---|
| Founder only | Business Platform: the stored grant from `PlatformAccess:Founders` (the `waooaw.platform-access` identity), never a role the token claims. A customer, an administrator or a token-claimed role gets 403 `VIEW_AS_FOUNDER_ONLY`. |
| Switch off by default | `founder_view_as_enabled` (config key `FounderViewAs:Enabled`), in the closed Founder catalogue, group Safety, live. Off: a request that carries the header is refused 403 `VIEW_AS_DISABLED`, never quietly served as the Founder. |
| GET and HEAD only | Gate: any other method with the header is 403 `VIEW_AS_READ_ONLY` before the customer is resolved. The web sends the header on every method, so a change can never reach the customer. |
| Time limited | The ticket is signed by the platform data protection keys and ends 15 minutes after issue; the web cookie ends at the same time. Expired or changed: 403 `VIEW_AS_ENDED`. |
| Audited | Every start, end, viewed request and refusal (see below). A view that cannot be audited is not served. |
| No secrets or payment, OTP or session material | Blocked routes (403 `VIEW_AS_ROUTE_NOT_AVAILABLE`): identity registrations, login methods, provider links, phone changes, account links, memberships, mobile verifications, customer data requests, billing documents, evidence exports, and any path with otp, secret, credential, token, payment-method or checkout. The ticket is never in the audit or the browser (httpOnly cookie). |
| Customer token can never use it | The ticket names the Founder subject; the gate checks it against the caller. |

## Business Platform

- `Services/FounderViewAs/`: `FounderViewAsSwitch`, `ViewAsTicketService`, `FounderViewAsGate`, `IdentityViewAsCustomerResolver`,
  `ViewAsAuditRecord` and `LoggingViewAsAudit`, `FounderViewAsRegistration` (registered in `Program.cs`).
- `Controllers/FounderViewAsController.cs`: `GET/POST/DELETE /api/v1/founder/view-as` (staff route, Founder only). The viewed customer is
  chosen by the **registration id** the Operations customers list already returns. It is resolved to the account through the existing
  `identity.operator_relink_subject` capability, then the membership is resolved as the customer's own request would be. No new SQL.
- `Infrastructure/CustomerMembershipMiddleware.cs`: on the customer routes that need a membership, a request carrying `x-waooaw-view-as`
  is served with the viewed customer's membership (tenant fence and participant follow it) or refused. Without the header nothing changes.
- `Services/FounderSwitches/FounderSwitchCatalogue.cs`: the switch entry. There is no infrastructure default to add (the other Founder
  switches have none: absent means off); `scripts/goal006_deployment_inputs.py` does not list `trial_end_hire_enabled` either.
- No OpenAPI change: the Founder routes are not in `business-platform.openapi.yaml` (nor are the other Founder routes). **No digest refresh.**

## Audit record shape

One structured log record per event, event id 2220 `FounderViewAsAudit`, category `LoggingViewAsAudit`:
`event` (started | ended | request | refused), `actor` (the Founder subject; for a refusal, whoever asked), `registration`, `account`
(once resolved), `method`, `route` (the path only, at most 200 characters, never the query or a body), `outcome` (allowed or the
refusal code), `at`. No name, contact detail, token or ticket. This is the repository's existing audit practice for Founder reads
(structured log with the request trace); a durable table is not added.

## Web

- `lib/view-as.ts` (shared rules), `lib/view-as-server.ts` (signed httpOnly cookie, Business Platform calls, `viewAsFetch`),
  `app/api/view-as/route.ts` (GET state for the banner, POST start, DELETE end; same-origin and Founder checks),
  `app/(founder)/founder/view-as/page.tsx`, `components/founder/ViewAsPicker.tsx`, `ViewAsStartButton.tsx`,
  `components/shell/ViewAsBanner.tsx` (+ `.css`), banner wired in `ProtectedAppShell.tsx` for a Founder session on customer pages.
- Menu entry `navigation-model.ts`, page `page-registry.ts` (60 characters or fewer). `lib/oidc-transaction.ts` return-path pattern
  gained `view-as` (the existing test "accepts every Founder page the menus can open" needs it) and `navigation-model.test.ts` lists it.
- There is no central Business Platform call wrapper in the web (about twenty direct `fetch` sites and generated clients). `installViewAsFetch()`
  wraps `globalThis.fetch` once per server process (the repository already does the same in `instrumentation.ts`): it adds the ticket to a
  signed-in `/api/v1/` call to the Business Platform, except the Founder's own routes (`founder`, `platform`, `operations`, `admin`).
  It is installed from `lib/api/identity.ts`, which every customer page loads first, and is off under jest.

## Turn it on

Founder screen, Feature switches, `founder_view_as_enabled` on (live; or `FounderViewAs__Enabled=true`). Then Founder menu, View as customer.

## V2: the viewed customer's identity (Demo finding)

Demo showed every viewed page failing with "couldn't load your workspace preferences" (404 on workspace layout and on the
business-name reads, which are the customer profile). Cause: identity routes key on the token's `iss` and `sub` together with the
membership, so the Founder's subject met the viewed customer's membership. Fixed once, in the middleware, not per route:

- `IViewAsCustomerResolver` now returns `ViewedCustomer` (membership plus the actor issuer and subject read by the same
  `identity.operator_relink_subject` capability; no new SQL).
- `ViewAsPrincipal.For` (new `FounderViewAsPrincipal.cs`) builds a copy of the Founder's principal for that request only: `sub`,
  name identifier, `iss` and `participant_id` become the viewed customer's; name, email, `participant_id`, roles, `tenant_id`,
  `sid`, `jti`, `external_subject_hash` and the platform-roles identity are dropped. Token facts that are not about a person
  (`exp`, `iat`, `auth_time`, `azp`, `aud`, `acr`, `idp`, `email_verified`) are kept so `ValidateActor` and the portal session checks
  still pass. The copy carries `waooaw_view_as=read-only` and is never a Founder (it cannot start a view or reach a Founder route).
- `CustomerMembershipMiddleware` sets `context.User` to the copy once the gate has accepted the ticket. Every consumer (identity
  routes, relationships, alerts, billing, workspace, conversation) then reads the viewed customer, and the Founder's own subject,
  email and roles are never read as customer data. The profile's email is empty in a view (the Founder's is not shown as the
  customer's). Read-only, 15 minutes and the audit (still naming the Founder as actor) are unchanged.
- Tests: `Wc222ViewAsIdentityTests.cs`.
- Not run: the Demo walk of My agents, Marketplace, Alerts, Profile, Billing, Settings and relationships, to confirm each now answers
  200 under a view.

## What remains

- **Known routes list**: `web/config/known-routes.ts` (stream C, generated by `scripts/generate_web_route_list.py`) must gain `/founder/view-as`, or
  the new Founder page answers 404 and the route-list test fails. Regenerate it after all streams land.

- Optional: call `installViewAsFetch()` from `web/instrumentation.ts` `register()` (not an owned file) so API route handlers are wrapped even
  before a customer page has loaded in that process.
- The middleware is covered by the gate tests, not by an end-to-end middleware test (it needs the identity journey service).
- Customer routes that read the caller from token claims instead of the membership would show the Founder's data; not found in the
  customer routes sampled, to be walked by the synthetic Founder (R009).
- A step-up is not required to start a view; it can be added with `FounderAdminGate.Refuse(User, write: true, ...)` if the Founder wants it.
