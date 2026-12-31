# Defects and findings

Findings are not kept here. Each one is a GitHub issue labelled `synthetic-finding`, which holds the finding, PIE's engineering response and the Dot's
independent retest evidence in one thread (`../README.md`, "Findings live in GitHub Issues").

- Open and waiting: `https://github.com/dlai-sd/waooaw-platform/issues?q=is%3Aissue+label%3Asynthetic-finding+is%3Aopen`
- Waiting for the Dot's retest: `https://github.com/dlai-sd/waooaw-platform/issues?q=is%3Aissue+label%3Aawaiting%3Adot-retest`
- Closed (regression knowledge): `https://github.com/dlai-sd/waooaw-platform/issues?q=is%3Aissue+label%3Asynthetic-finding+is%3Aclosed`

## Known observations that are not findings

These come from the WC-234 qualification (`validation/evidence/wc234/qualification-report.md`). They are listed so nobody reports them as new.

- A request to start sign-in without a CSRF token answers 503 `IDENTITY_DEPENDENCY_UNAVAILABLE`; the code name is misleading for a missing token. Expected behaviour, recorded as an observation.
- Session idle (30 minutes) and absolute (8 hours) expiry were simulated, not waited for; an independent run that meets a real expiry should say what happens.
