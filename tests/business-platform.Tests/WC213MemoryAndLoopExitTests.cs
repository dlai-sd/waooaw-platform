// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R068 (with WC213-R027, WC213-R028, WC213-R037, WC213-R038, WC213-R041, WC213-R047, WC213-R050, WC213-R055, WC213-R064, WC213-R067)
// Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-22, FD-23

using System.Text.Json;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// Story 8 exit (R068), replayed with fakes and no database: a proposal with provenance, the owner's digest in her language, her
/// approval before any artifact, a prediction before acting, a platform result that reconciles it into a lesson, and the lesson
/// read at the next run, with no credential-like text in anything that leaves the platform.
/// </summary>
public sealed class WC213MemoryAndLoopExitTests
{
    private static readonly Guid Tenant = Harness.Tenant;
    private static readonly Guid Relationship = Harness.Relationship;

    private sealed class AllowingGateway : IRelationshipConstitutionalGateway
    {
        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            CancellationToken cancellationToken
        ) => Task.FromResult(Guid.NewGuid());
    }

    private sealed class RecordingPublisher : IApprovalDecidedPublisher
    {
        private readonly TaskCompletionSource _arrived = new(
            TaskCreationOptions.RunContinuationsAsynchronously
        );

        public List<ApprovalDecidedNotice> Notices { get; } = [];

        public Task Arrived => _arrived.Task;

        public Task<bool> PublishAsync(
            ApprovalDecidedNotice notice,
            CancellationToken cancellationToken
        )
        {
            lock (Notices)
                Notices.Add(notice);
            _arrived.TrySetResult();
            return Task.FromResult(true);
        }
    }

    private sealed class FixedLanguage(string? language) : IOwnerLanguageSource
    {
        public Task<string?> GetAsync(
            Guid tenantId,
            Guid? relationshipId,
            CancellationToken cancellationToken
        ) => Task.FromResult(language);
    }

    /// <summary>The items the owner has not yet approved, read from her own records: what she sees waiting on her calendar.</summary>
    private sealed class WaitingItemsSource(IAgentOperationStore store) : IApprovalDigestSource
    {
        public async Task<IReadOnlyList<ApprovalDigestItem>> ListWaitingAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken cancellationToken
        ) =>
            (await store.ListAsync(tenantId, relationshipId, cancellationToken))
                .Where(OperationPlanRules.IsWaiting)
                .Select(item => new ApprovalDigestItem(item.ItemId, item.Kind, item.Title))
                .ToArray();
    }

    [Fact]
    public async Task MemoryAndLoopExit_ProposalDigestApprovalPredictionResultLessonAndNextRun()
    {
        var rig = new Wc213Rig(provenance: true, ledger: true);
        var scenario = Wc213Fixtures.Scenario(2, 5);
        var request = scenario.GetProperty("rq");
        var later = scenario.GetProperty("rs").GetProperty("later");
        var skill = request.GetProperty("skill").GetString()!;
        var metric = request.GetProperty("metric").GetString()!;
        var outbound = new List<string>();

        var realWork = new InMemoryRealWorkLedger();
        var artifacts = new RealWorkArtifactService(realWork, rig.H.Clock);
        var publisher = new RecordingPublisher();
        var decisions = new RealWorkDecisionService(
            realWork,
            artifacts,
            new AllowingGateway(),
            rig.H.Clock,
            null,
            new ApprovalDecidedNotifier(publisher, (_, _) => Task.CompletedTask)
        );

        // 1. A finding from a replayed skill is stored with its provenance; the same finding without one is refused.
        var proposed = await rig.ProposeAsync(
            Wc213Rig.Proposal(
                "find1",
                "FINDING",
                new { provenance = "INFERRED" },
                sourceRef: "observation:obs_demo1"
            ),
            Wc213Rig.Proposal("find2", "FINDING", null)
        );
        Assert.Equal(1, proposed.Stored);
        var refusal = Assert.Single(proposed.Refused);
        Assert.Equal(("find2", "DMA_PROVENANCE_MISSING"), (refusal.ProposalKey, refusal.Code));
        var finding = Assert.Single(await rig.H.Store.ListAsync(Tenant, Relationship, default));
        Assert.Equal(
            ("FINDING", "AGENT", "AGENT_SUGGESTED"),
            (finding.Kind, finding.Origin, finding.AuthorState)
        );
        Assert.Equal("INFERRED", finding.Payload.GetProperty("provenance").GetString());

        // 2. The skill's draft waits for the owner; her digest names a count and titles only, in her language.
        Assert.Equal(1, (await rig.ProposeAsync(Harness.Content("c1"))).Stored);
        var waiting = new WaitingItemsSource(rig.H.Store);
        var marathi = await new ApprovalDigestBuilder(
            waiting,
            new FixedLanguage("mr-IN")
        ).BuildAsync(Tenant, Relationship, "2026-12-10", default);
        var unsupported = await new ApprovalDigestBuilder(
            waiting,
            new FixedLanguage("fr-FR")
        ).BuildAsync(Tenant, Relationship, "2026-12-10", default);
        Assert.NotNull(marathi);
        Assert.Equal(1, marathi.Count);
        Assert.Equal(("mr-IN", false), (marathi.Body.Language, marathi.Body.FellBackToEnglish));
        Assert.Contains("तुमच्या मंजुरीसाठी", marathi.Body.Text);
        Assert.Contains("Festival post c1", marathi.Body.Text);
        Assert.Contains("review_all", marathi.Body.Actions);
        Assert.Equal(
            ("en-IN", true),
            (unsupported!.Body.Language, unsupported.Body.FellBackToEnglish)
        );
        outbound.Add(JsonSerializer.Serialize(marathi));
        outbound.Add(JsonSerializer.Serialize(unsupported));

        // 3. No artifact exists until she approves a version; then the platform records the approval of exactly that version.
        var draft = (await rig.H.Store.ListAsync(Tenant, Relationship, default)).Single(item =>
            item.Kind == "CONTENT"
        );
        Assert.Equal(
            ("AGENT", "AGENT_SUGGESTED", false),
            (draft.Origin, draft.AuthorState, draft.IsApproved)
        );
        Assert.Empty(artifacts.List(Tenant, Relationship));
        Assert.Null(
            await new ApprovalDigestBuilder(
                new ArtifactApprovalDigestSource(artifacts),
                new FixedLanguage("mr-IN")
            ).BuildAsync(Tenant, Relationship, "2026-12-10", default)
        );
        var approved = await rig.Service.ApproveAsync(
            rig.H.Caller,
            draft.ItemId,
            draft.VersionNo,
            null,
            default
        );
        Assert.True(approved.IsApproved);
        Assert.Null(
            await new ApprovalDigestBuilder(waiting, new FixedLanguage("mr-IN")).BuildAsync(
                Tenant,
                Relationship,
                "2026-12-10",
                default
            )
        );
        var artifact = artifacts.Propose(
            Tenant,
            Relationship,
            new ArtifactProposal(
                "CONTENT",
                JsonSerializer.SerializeToElement(new { text = draft.Body }),
                "A festival post for the clinic."
            )
        );
        var decision = await decisions.ApproveAsync(
            Tenant,
            Relationship,
            Guid.NewGuid(),
            "agent",
            artifact.ArtifactId,
            artifact.Digest,
            Guid.NewGuid(),
            7,
            default
        );
        await publisher.Arrived.WaitAsync(TimeSpan.FromSeconds(5));
        var locked = Assert.Single(artifacts.List(Tenant, Relationship));
        Assert.Equal(ArtifactStatus.Locked, locked.Status);
        Assert.Equal(decision.EvidenceId, locked.ApprovalEvidenceId);
        var notice = Assert.Single(publisher.Notices);
        Assert.Equal(
            (artifact.ArtifactId, decision.EvidenceId),
            (notice.ArtifactId, notice.EvidenceId)
        );
        outbound.Add(JsonSerializer.Serialize(notice));

        // 4. Before acting, the skill states what it expects: a range, a confidence and a horizon.
        var predicted = await rig.ProposeAsync(
            Wc213Rig.Proposal(
                "pred1",
                "PREDICTION",
                new
                {
                    skillId = skill,
                    metric,
                    low = request.GetProperty("low").GetDecimal(),
                    high = request.GetProperty("high").GetDecimal(),
                    unit = "enquiries",
                    confidence = request.GetProperty("confidence").GetString(),
                    horizonDays = request.GetProperty("horizonDays").GetInt32(),
                    basis = request
                        .GetProperty("basis")
                        .EnumerateArray()
                        .Select(item => item.GetString())
                        .ToArray(),
                },
                title: "Prediction"
            )
        );
        Assert.Equal(1, predicted.Stored);
        Assert.Empty(await rig.Ledger.ResultsAsync(rig.Scope, default));
        var prediction = Assert.Single(await rig.Ledger.PredictionsAsync(rig.Scope, default));
        Assert.Equal(
            (7m, 12m, "low", 28),
            (prediction.Low, prediction.High, prediction.Confidence, prediction.HorizonDays)
        );

        // 5. The platform acts and reports events. A result with no prediction is flagged; the measured one reconciles outside its range.
        var publisherOfResults = new ResultEventPublisher(rig.LedgerService);
        rig.H.Clock.Value = Harness.Now.AddDays(1);
        var unpredicted = await publisherOfResults.PublishAsync(
            rig.Scope,
            new PlatformResultEvent(
                "event_published",
                1,
                ResultEventKinds.Published,
                Harness.Now.AddDays(1),
                "timeline",
                "work_1",
                "evidence_2"
            ),
            default
        );
        Assert.True(unpredicted.PredictionMissing);
        Assert.Null(unpredicted.Reconciliation);
        rig.H.Clock.Value = Harness.Now.AddDays(12);
        var measured = await publisherOfResults.PublishAsync(
            rig.Scope,
            new PlatformResultEvent(
                "event_measured",
                1,
                ResultEventKinds.Measured,
                Harness.Now.AddDays(11),
                "insights_read",
                "work_1",
                "evidence_3",
                Metric: metric,
                Value: later.GetProperty("actual").GetDecimal(),
                Unit: "enquiries"
            ),
            default
        );
        var reconciled = measured.Reconciliation!;
        Assert.True(prediction.CreatedAt < Harness.Now.AddDays(11));
        Assert.Equal(
            (false, 2m, prediction.PredictionId),
            (reconciled.InRange, reconciled.ErrorSize, reconciled.PredictionId)
        );
        var lesson = await rig.ProposeAsync(
            Wc213Rig.Proposal(
                "lesson1",
                "LESSON",
                new { skillId = skill, reconciliationId = reconciled.ReconciliationId },
                title: "Lesson",
                body: later.GetProperty("lesson").GetProperty("proposed").GetString()
            )
        );
        Assert.Equal(1, lesson.Stored);

        // 6. At the next run the skill reads the lesson, and what the platform knows, for this relationship only.
        var next = await rig.LedgerService.ContextAsync(rig.Scope, Relationship, skill, default);
        var storedLesson = Assert.Single(next.Lessons);
        Assert.Equal(
            later.GetProperty("lesson").GetProperty("proposed").GetString(),
            storedLesson.Text
        );
        Assert.Equal(reconciled.ReconciliationId, storedLesson.CreatedFromReconciliationId);
        Assert.Equal(
            (1, 0, 1),
            (next.Calibration.Reconciled, next.Calibration.InRange, next.ResultsWithoutPrediction)
        );
        Assert.Equal(
            later.GetProperty("actual").GetDecimal(),
            Assert.Single(next.Reconciliations).Actual
        );
        var context = await new ContextReadService(
            new InMemoryContextFactStore(),
            new Wc213FakeObserved(),
            rig.H.Store,
            rig.H.Connections,
            rig.Denials,
            rig.H.Clock
        ).ReadAsync(
            new ContextScope(Tenant, Relationship),
            Relationship,
            ContextKinds.All,
            default
        );
        Assert.Equal(0, context.Withheld);
        await Assert.ThrowsAsync<MemoryScopeDeniedException>(() =>
            rig.LedgerService.ContextAsync(rig.Scope, Guid.NewGuid(), skill, default)
        );
        outbound.Add(JsonSerializer.Serialize(next));
        outbound.Add(JsonSerializer.Serialize(context.Kinds));

        // 7. Nothing that left the platform looks like a credential, and the scan would catch one.
        outbound.Add(JsonSerializer.Serialize(rig.H.Alerts.Raised));
        Assert.All(outbound, text => Assert.False(ContextCredentialScan.LooksLikeCredential(text)));
        Assert.True(ContextCredentialScan.LooksLikeCredential("api_" + "key=" + "abcdef123456"));
    }
}
