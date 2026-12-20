# Customer journey acceptance: FAIL

Environment **demo**, journey **slice-8-ai-native-trial**, commit `dc99229b70dc`.

## Not tested
- S41 blocked by flag: Founder switch trial_end_hire_enabled is off, so the trial chips have no billing days to show (owner: Founder, Feature switches)
- AE-01-S02 not covered by this run
- AE-01-S05 not covered by this run
- AE-01-S06 not covered by this run
- AE-01-S07 not covered by this run
- AE-01-S08 not covered by this run
- AE-01-S10 not covered by this run
- AE-02-S01 not covered by this run
- AE-02-S02 not covered by this run
- AE-02-S03 not covered by this run
- AE-02-S04 not covered by this run
- AE-02-S05 not covered by this run
- PG-02 not covered by this run
- PG-03 not covered by this run
- PG-04 not covered by this run
- PG-08 not covered by this run
- PG-09 not covered by this run
- PG-10 not covered by this run
- PG-11 not covered by this run
- PG-12 not covered by this run
- PG-15 not covered by this run
- PG-16 not covered by this run
- PG-17 not covered by this run
- PG-18 not covered by this run
- PG-19 not covered by this run
- PG-20 not covered by this run
- PG-21 not covered by this run
- PG-22 not covered by this run
- PG-23 not covered by this run
- WC107-R009 not covered by this run
- WC107-R010 not covered by this run
- WC107-R011 not covered by this run
- WC107-R012 not covered by this run
- WC107-R013 not covered by this run
- WC107-R014 not covered by this run
- WC107-R015 not covered by this run
- WC107-R016 not covered by this run
- WC107-R019 not covered by this run
- WC149-R007 not covered by this run
- WC149-R008 not covered by this run
- WC149-R009 not covered by this run
- WC149-R010 not covered by this run
- WC170-R001 not covered by this run
- WC170-R002 not covered by this run
- WC170-R003 not covered by this run
- WC170-R004 not covered by this run
- WC170-R005 not covered by this run
- WC170-R006 not covered by this run
- WC170-R007 not covered by this run
- WC170-R008 not covered by this run
- WC170-R009 not covered by this run
- WC170-R010 not covered by this run
- WC170-R011 not covered by this run
- WC170-R012 not covered by this run
- WC171-R001 not covered by this run
- WC171-R002 not covered by this run
- WC171-R004 not covered by this run
- WC220-R031 not covered by this run
- Limit: Google and Facebook first-login linking is not exercised by local synthetic users (NOT-COVERED).
- Limit: The trial verified-identity hash binding is not exercised because synthetic users carry no such claim (NOT-COVERED).
- Limit: Playwright trace and video are not captured in v1 because they cannot be masked reliably; screenshots are not captured either; a redacted network log is kept.

## Failed
- S48: step raised: locator.click: Timeout 45000ms exceeded.
Call log:
[2m  - waiting for locator('button.conversation-launcher')[22m
[2m    - locator resolved to <button type="button" aria-expanded="false" data-surface="RELATIONSHIP" class="conversation-launcher" aria-label="Open conversation" aria-controls="persistent-conversation">…</button>[22m
[2m  - attempting click action[22m
[2m    2 × waiting for element to be visible, enabled and stable[22m
[2m      - element is visible, enabled and stable[22m
[2m      - scrolling into view if needed[22m
[2m      - done scrolling[22m
[2m      - <aside aria-label="Guide" class="guide-strip">…</aside> from <main tabindex="-1" id="main-content" class="main-content">…</main> subtree intercepts pointer events[22m
[2m    - retrying click action[22m
[2m    - waiting 20ms[22m
[2m    2 × waiting for element to be visible, enabled and stable[22m
[2m      - element is visible, enabled and stable[22m
[2m      - scrolling into view if needed[22m
[2m      - done scrolling[22m
[2m      - <aside aria-label="Guide" class="guide-strip">…</aside> from <main tabindex="-1" id="main-content" class="main-content">…</main> subtree intercepts pointer events[22m
[2m    - retrying click action[22m
[2m      - waiting 100ms[22m
[2m    87 × waiting for element to be visible, enabled and stable[22m
[2m       - element is visible, enabled and stable[22m
[2m       - scrolling into view if needed[22m
[2m       - done scrolling[22m
[2m       - <aside aria-label="Guide" class="guide-strip">…</aside> from <main tabindex="-1" id="main-content" class="main-content">…</main> subtree intercepts pointer events[22m
[2m     - retrying click action[22m
[2m       - waiting 500ms[22m

- S51: witness disagrees with the claim: W1 (typed yes on where: 200, platform CONFIRMED with value "Viman Nagar, Pune" (was "Viman Nagar, Pune"); typed no on name: 200, platform ASKING; the Yes chip "Yes, that is right" on who: 200 [expected {"chipYesTileGreen":true,"quickAnswersOffered":true,"typedNoClearedOnBoard":true,"typedYesTileGreenInPlace":true,"valueShownUnchanged":true}; observed {"chipYesTileGreen":false,"quickAnswersOffered":true,"typedNoClearedOnBoard":false,"typedYesTileGreenInPlace":true,"valueShownUnchanged":true}])
- S54: witness disagrees with the claim: W1 (codes on screen: none; the card's trial chip read "Free trial · paused", the workspace's trial line "Free trial · paused"; the relationship page ended at /relationships/dd331173-148d-4d45-9a38-fd8b7ec362b1/native; the stop control was offered 1 time(s) after the stop [expected {"cardSaysStopped":true,"noInternalCodeOnAnyCustomerPage":true,"relationshipPageSaysStopped":true,"restartPathShown":true,"stopControlReplaced":true,"trialLineSaysPaused":true,"workspaceSaysStopped":true}; observed {"cardSaysStopped":true,"noInternalCodeOnAnyCustomerPage":true,"relationshipPageSaysStopped":true,"restartPathShown":true,"stopControlReplaced":false,"trialLineSaysPaused":true,"workspaceSaysStopped":true}]), W2 (the platform reports the relationship state PROPOSED [expected {"platformStateIsStopped":true}; observed {"platformStateIsStopped":false}])
- S55: witness disagrees with the claim: W1 (html lang "mr"; lines in Devanagari or brand words: /marketplace 61% of 28; /professionals/mine 75% of 32; /relationships/{id}/native 64% of 66; /alerts 30% of 10; light theme violations: none; dark theme violations: none [expected {"atLeast80PercentDevanagari":true,"darkThemeZeroViolations":true,"lightThemeApplied":true,"lightThemeZeroViolations":true,"pageLanguageIsMarathi":true}; observed {"atLeast80PercentDevanagari":false,"darkThemeZeroViolations":true,"lightThemeApplied":true,"lightThemeZeroViolations":true,"pageLanguageIsMarathi":true}])
- S58: witness disagrees with the claim: W1 (/marketplace: load 690ms, shift 0.005, title "Marketplace | WAOOAW"; /professionals/mine: load 715ms, shift 0.005, title "My agents | WAOOAW"; /alerts: load 343ms, shift 0.005, title "Alerts | WAOOAW"; /settings: load 633ms, shift 0.126, title "Settings | WAOOAW"; /profile: load 387ms, shift 0.005, title "Profile | WAOOAW"; /billing: load 220ms, shift 0.005, title "Billing | WAOOAW"; /relationships/{id}/native: load 536ms, shift 0.038, title "Our professional at work | WAO" [expected {"everyPageHasItsOwnTabTitle":true,"everyPageLoadsUnder2500ms":true,"workspaceAndSettingsShiftUnder01":true}; observed {"everyPageHasItsOwnTabTitle":true,"everyPageLoadsUnder2500ms":true,"workspaceAndSettingsShi)
- Guard personal_data_leakage at A GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at A GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at A GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at B GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at B GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at B GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at B GET /professionals/mine: email on non-synthetic domain dlaisd.com
- Guard personal_data_leakage at B GET /professionals/mine: email on non-synthetic domain dlaisd.com
- Guard personal_data_leakage at B GET /relationships/dd331173-148d-4d45-9a38-fd8b7ec362b1/native: email on non-synthetic domain dlaisd.com
- Guard personal_data_leakage at B GET /relationships/dd331173-148d-4d45-9a38-fd8b7ec362b1/native: email on non-synthetic domain dlaisd.com
- Guard personal_data_leakage at B GET /professionals/mine: email on non-synthetic domain dlaisd.com
- Guard personal_data_leakage at B GET /professionals/mine: email on non-synthetic domain dlaisd.com
- Guard personal_data_leakage at B GET /relationships/dd331173-148d-4d45-9a38-fd8b7ec362b1/native: email on non-synthetic domain dlaisd.com

Telemetry (none): No telemetry was read: the environment profile has no telemetry workspace, so service reach is NOT-WITNESSED and WC107-R018 stays unproven.

## Passed
- S40
- S42
- S43
- S44
- S45
- S46
- S47
- S49
- S50
- S52
- S53
- S56
- S57
