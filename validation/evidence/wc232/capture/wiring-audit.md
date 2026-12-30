# WC-232 wiring audit

Switches: `WC232_EXPERIENCE_ENABLED=true` (server, default off) unless stated. Mount roots: `relationships/[relationshipId]/page.tsx` (RelationshipShell + ExperienceOutcome), `.../native/page.tsx`, the dock, HandoffEntry.

| Component | Mounted where | Switch / status |
|---|---|---|
| RelationshipShell, RightsDock, StatusChip | `relationships/[relationshipId]/page.tsx` | WC232_EXPERIENCE_ENABLED |
| ExperienceOutcome -> ProactiveBriefing, CreativeWorkspace (ArtifactView, DecisionPanel, FeedbackForm), LearningLedgerPanel | `relationships/[relationshipId]/page.tsx` | WC232_EXPERIENCE_ENABLED |
| ExperienceHirePanels -> InductionWelcome, ContinuityPanel (-> ExperienceDeclarationRenderer), PackageFitCard (+ useHireContinuity, usePackageFit) | `.../native/page.tsx` | WC232_EXPERIENCE_ENABLED |
| **ExperienceNativePanels -> TileList** (new; selection calls `setPointTarget`, same as a board tile) | `.../native/page.tsx`, beside NativeWorkspace (unchanged) | WC232_EXPERIENCE_ENABLED |
| **ExperienceNativePanels -> ProfileAuthority** (new; `readProfile`/`readGoals` of the already-loaded outputs, dimension click sets the point target) | `.../native/page.tsx`, beside NativeWorkspace | WC232_EXPERIENCE_ENABLED |
| Composer | dock via ConversationExperience | NEXT_PUBLIC_WC232_INTENT_FIRST |
| HandoffSurface | HandoffEntry | existing HandoffEntry gate |
| InductionStage | EXCEPTION: not mounted. It wraps the existing PuzzleBoard, which NativeWorkspace already draws; mounting would duplicate the board. Its only unique user-facing part (TileList) is mounted directly. | n/a |
| FreeProfilingEntry | EXCEPTION: not mounted. The live entry is `components/acquisition/TrialStart` -> `AcquisitionContinuation` (marketplace and disclosure pages). It auto-starts on mount and owns payment, billing, registration and queue polling; replacing it with this presentational component would change the acquisition flow. `readStartOutcome` already maps the same `/api/acquisition/continue` responses, so wiring needs a deliberate acquisition-flow change. | n/a |
| MetricEvidenceList | EXCEPTION: not mounted. It needs `MetricInput[]` and no page or route loads metrics yet; adding one would be a new data source. | n/a |

Proof: `web/components/experience/ExperienceNativePanels.test.tsx` renders the wrapper, checks both regions, point-target set/release and empty case.
