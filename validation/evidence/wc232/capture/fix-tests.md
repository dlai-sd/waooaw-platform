# WC-232 gap closure F2: server-side evidence

13 GAP rows closed (5 COVERED by existing tests, 8 ADDED with a small test or an extended existing test, 0 EXCEPTION). Rows are updated in `registers/binding-A.csv`, `binding-B.csv`, `binding-C.csv`.

Python (Docker, `src/digital-marketing-agent/tests/test_wc220_understanding.py`): 78 passed; `ruff format --check` and `ruff check` clean. The .NET tests below are written, not run (the lead runs the suite once; `.cs` formatting is the lead's).

| Row | Verdict | Test (file :: name) |
|---|---|---|
| M02-A02-01 | ADDED | `test_wc220_understanding.py::test_a_natural_contribution_updates_the_same_piece_as_the_tile_directed_one_and_no_other` |
| M02-A04-01 | COVERED | `test_wc220_understanding.py::test_t9_09_the_declaration_matches_the_spec_and_validates_against_the_closed_schema` (+ `test_t9_02_an_owner_only_fact_is_confirmed_at_once`) |
| J02-02 | COVERED | `test_wc220_understanding.py::test_t9_01_a_fact_without_its_quote_in_the_message_is_dropped` (+ `test_t9_02_a_publicly_checkable_fact...`) |
| M06-A04-01-a | COVERED | `test_t9_09_the_declaration_matches_the_spec...` (only fee lands, inPlace 1 of 22) |
| M06-A04-01-b | ADDED | the M02-A02-01 test (no other piece confirmed or valued); also `test_t9_03_an_inference_never_overwrites...` |
| CSA-A04-02 | ADDED | `Wc231EvidenceExportTests.AnErasedLessonsTextIsInNoServedLessonNor...NoCredentialIsExported` (serialised bundle has no credential-like value); the memory writer refusal is already in `WC213ContextReadTests` |
| CSA-A05-04 | ADDED | same test: served lessons empty, export (reconciliations, applications, facts) lacks the erased text |
| M04-A10-03 | ADDED | `Wc216RoleCheckTests.TheDecisionCommandsOfAMemberWhoIsNeitherOwnerNorDelegate...` extended with a REVOKED former owner on approval and scope |
| M03-A12-02 | ADDED | `TrialHireTests.T6_10_the_plan_is_ready_to_approve_only_when_active_and_not_yet_confirmed` extended: Active relationship records no confirmation until the explicit phrase |
| M03-A10-03 | COVERED | `TrialHireTests.T6_11_the_carry_over_is_idempotent...` + `T6_11_the_trial_picture_is_carried...` (trial scope kept) |
| R01-04 | ADDED | `CeFit01CanonicalContinuityTests.ConfirmedProfileFactIsRetainedAfterTheConversationMovesAcrossChannels` |
| M06-A15-02 | COVERED | `TrialHireTests.T6_09_a_trial_of_another_professional_type_or_version_is_refused` |
| M06-A09-01 | ADDED | `WorkbenchProjectionBuildTests.Build_ForWhatsAppShowsAWebRevisionOnTheNextInteraction` (projection read afresh each call, the responder's path) |

Limits stated in the CSV notes: M03-A10-03 and R01-04 prove the carried and relationship-keyed profile, not a real interrupted payment; M06-A09-01 proves the projection the responder reads, not the rendered WhatsApp text; CSA-A04-02 proves no credential-like value in the export plus the absence of custody fields in the bundle type. No productive code changed.
