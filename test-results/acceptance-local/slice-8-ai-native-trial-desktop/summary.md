# Customer journey acceptance: FAIL

Environment **demo**, journey **slice-8-ai-native-trial**, commit `96af35c69112`.

## Not tested
- S44 not covered: prerequisite step S43 did not pass (FAIL)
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
- Limit: Google and Facebook first-login linking is not exercised by local synthetic users (NOT-COVERED).
- Limit: The trial verified-identity hash binding is not exercised because synthetic users carry no such claim (NOT-COVERED).
- Limit: Playwright trace and video are not captured in v1 because they cannot be masked reliably; screenshots are not captured either; a redacted network log is kept.

## Failed
- S40: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S41: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S42: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S43: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S46: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S47: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S48: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S49: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S50: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S52: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S51: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S54: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S55: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- S57: step raised: locator.fill: Timeout 45000ms exceeded.
Call log:
[2m  - waiting for locator('#username')[22m

- S58: step raised: page.waitForResponse: Timeout 90000ms exceeded while waiting for event "response"
- Guard personal_data_leakage at A GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at A GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at A GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at B GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at B GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg
- Guard personal_data_leakage at B GET /resources/smpsn/common/keycloak/node_modules/@patternfly/patternfly/patternfly.min.css: email on non-synthetic domain 2x.jpg

Telemetry (none): No telemetry was read: the environment profile has no telemetry workspace, so service reach is NOT-WITNESSED and WC107-R018 stays unproven.

## Passed
- S45
- S53
- S56
