# WC-185 - The Founder Switches On The Six Starter Components

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-185 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-134 (Demo rollout recovery), follows WC-183 |
| Status | BUILT and tested in Docker; live read-back needs a Founder-started deployment |
| Founder decision | Current conversation, 2026-11-30: "yes, i want six components switched on" (the answer to the WC-183 R002 question: the six components the Digital Marketing Starter package sells) |
| Baseline | Branch `ib/185/precheck-fail-fast` (PR #674), stacked on PR #673 (WC-183) and PR #672 (WC-182) |
| Constitutional basis | C-005, C-023, C-049, C-059, C-065 |

## Why This Contract Exists

WC-183 R002 proved on real tables that the Starter package cannot go on sale: billing puts a package on sale only when every component it sells is declared AVAILABLE, and the admitted Digital Marketing declaration marked all six DEFAULT_OFF. WC-169 R014 reserved that switch-on for the Founder; the Founder has now decided.

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC185-R001 | The six components the Starter package sells (`CONTENT_PLAN`, `CONTENT_DRAFT`, `CONTENT_ASSET`, `SOCIAL_PUBLICATION`, `SOCIAL_OBSERVATION`, `PROACTIVE_MESSAGE`) are declared AVAILABLE with the Founder's decision recorded as their activation authority; `AD_BOOST` stays UNAVAILABLE; nothing else changes availability. |
| WC185-R002 | The declaration stays admissible: the Business Platform admits the changed manifest (every AVAILABLE component names the skill that delivers it) and every pin of its version and of the referenced component catalogue is consistent. |
| WC185-R003 | The Founder's publish chain runs against the real, unmodified manifest on a database built from the real init files: the Starter package goes on sale and a Hire price appears in the catalogue. |

## Decisions Taken In The Build

| Decision | Reason |
|---|---|
| The declaration is a new manifest version, `1.3.0` (was `1.2.0`), and its component catalogue `1.1.0` with a new digest; the agent version stays `1.0.0` | The Business Platform binds the latest admitted manifest per relationship (ADR-057), so a new manifest version is the designed way to change a declaration without rewriting what earlier relationships were admitted against. A new agent version (1.0.1) would also need a new image identity, a new Founder approval and new packages for no extra safety on a declaration-only change. WC-169 R014 says "new agent version"; this is the lighter reading and is recorded for the Founder to overrule |
| `PROACTIVE_MESSAGE` names the skill `MARKETING_PERFORMANCE_AND_IMPROVEMENT` | The Business Platform refuses an AVAILABLE component with no skill (`EXPERIENCE_COMPONENT_THREAD_MISSING`), which would have made the whole manifest inadmissible and broken every Trial workspace on deploy. The proactive alerts the component carries (pace below target by day 15, consecutive monthly misses) come from that skill's monthly goal check. The local run found this; no earlier test combined the switch-on with admission |
| `activationAuthority` of the six is `FOUNDER_DECISION_2026_11_30` | The declaration records who decided and when, as WC-168 R015 asks |

## What Was Built

- `src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json`, `experience-components.v1.json` (and its digest pin) and `compatibility-tuple.v1.json`.
- The adapter's `MANIFEST_VERSION` and the Business Platform's admitted manifest binding in `appsettings.json` move to `1.3.0` together; the platform's own configuration check fails if they differ.
- Tests that pin the version or the old availability were updated to the decided state (contract, DMA, configuration, Business Platform, billing). The chain test now uses the real manifest and adds a guard that only the six are available.

## Authority And Scope

In scope: the declaration and the pins listed above. Out of scope: publishing or authorizing a package, prices, any other component (paid boosts stay unavailable), Production.

## Stop Conditions

- A change would switch on a component the Founder did not name.
- A pin would disagree between the adapter and the Business Platform.

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-11-30 | Build | R001 to R003 |
| 2026-11-30 | Docker validation | Business Platform full project 4,695 passed (-warnaserror); contract, DMA and configuration tests 485 passed; Professional Runtime 618 passed; billing pricing tests passed; the real-database chain script 7 passed (publish chain on the real manifest) |
| 2026-11-30 | After deployment | Existing Demo Trials were admitted against `1.2.0`; the adapter now serves `1.3.0`, so throwaway customers from earlier walks must be deleted and re-created. The Founder then repeats the rate and package authorization (needs the WC-183 billing fix deployed) |
| 2026-11-30 | Disclosure | A few `python_unused=1` shell assignments (no-ops) in my commands are outside the Docker-only rule and changed nothing |
