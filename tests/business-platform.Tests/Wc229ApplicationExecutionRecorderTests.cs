// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.7 (WC229-R047: execution recorded from an authoritative receipt, by work identity)
// Authored with the implementation; executed in the consolidated verification phase.

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229ApplicationExecutionRecorderTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly string WorkRef = Guid.NewGuid() + ":2";

    private sealed class Fixture
    {
        public InMemoryLedgerStore Store { get; } = new();
        public RealWorkArtifactService Artifacts { get; } =
            new(new InMemoryRealWorkLedger(), TimeProvider.System);
        public LedgerScope Scope { get; } = new(Tenant, Relationship);
        public LedgerApplicationExecutionRecorder Recorder { get; }

        public Fixture()
        {
            var ledger = new ImprovementLedgerService(
                Store,
                new OperationGoalBaselineSource(new InMemoryAgentOperationStore()),
                new Wc213RecordingDenials(),
                TimeProvider.System
            );
            Recorder = new LedgerApplicationExecutionRecorder(Artifacts, ledger);
        }

        public async Task<ArtifactView> ApprovedAsync(string? workRef, string text = "a post")
        {
            var proposed = Artifacts.Propose(
                Tenant,
                Relationship,
                new ArtifactProposal(
                    "CONTENT",
                    JsonSerializer.SerializeToElement(new { text }),
                    "A post",
                    WorkRef: workRef
                )
            );
            var lesson = new LessonRecord(
                "ls_" + Guid.NewGuid().ToString("N")[..12],
                "marketing.plan",
                "a lesson",
                null,
                null,
                null,
                DateTimeOffset.UtcNow
            );
            await Store.AddLessonAsync(Scope, lesson, default);
            if (workRef is not null)
                await Store.AddLessonApplicationsAsync(
                    Scope,
                    [lesson.LessonId],
                    workRef,
                    DateTimeOffset.UtcNow,
                    default
                );
            return Artifacts.Lock(
                Tenant,
                Relationship,
                proposed.ArtifactId,
                proposed.Digest,
                Guid.NewGuid()
            );
        }
    }

    [Fact]
    public async Task ExecutionIsRecordedFromTheReceiptByArtifactAndByDigestAndTheFirstReceiptStands()
    {
        var fixture = new Fixture();
        var artifact = await fixture.ApprovedAsync(WorkRef);

        await fixture.Recorder.RecordAsync(
            Tenant,
            Relationship,
            artifact.ArtifactId,
            "verified:r1",
            default
        );
        await fixture.Recorder.RecordByDigestAsync(
            Tenant,
            Relationship,
            artifact.Digest,
            "accepted:r2",
            default
        );

        var executed = await fixture.Store.ApplicationExecutionsAsync(fixture.Scope, default);
        Assert.Equal("verified:r1", Assert.Single(executed).Value);
        Assert.Equal(WorkRef, Assert.Single(executed).Key);
    }

    [Fact]
    public async Task AnArtifactWithoutAWorkReferenceABlankReceiptAnUnknownDigestOrAnotherRelationshipRecordsNothing()
    {
        var fixture = new Fixture();
        var plain = await fixture.ApprovedAsync(null, "plain");
        var tracked = await fixture.ApprovedAsync(WorkRef, "tracked");

        await fixture.Recorder.RecordAsync(
            Tenant,
            Relationship,
            plain.ArtifactId,
            "verified:x",
            default
        );
        await fixture.Recorder.RecordAsync(Tenant, Relationship, tracked.ArtifactId, " ", default);
        await fixture.Recorder.RecordByDigestAsync(
            Tenant,
            Relationship,
            "not-a-known-digest",
            "accepted:y",
            default
        );
        await fixture.Recorder.RecordByDigestAsync(
            Tenant,
            Guid.NewGuid(),
            tracked.Digest,
            "accepted:z",
            default
        );

        Assert.Empty(await fixture.Store.ApplicationExecutionsAsync(fixture.Scope, default));
    }

    [Fact]
    public async Task AnArtifactThatIsOnlyProposedIsNeverRecordedByDigestBecauseNothingWasApprovedOrExecuted()
    {
        var fixture = new Fixture();
        var proposed = fixture.Artifacts.Propose(
            Tenant,
            Relationship,
            new ArtifactProposal(
                "CONTENT",
                JsonSerializer.SerializeToElement(new { text = "only proposed" }),
                "A post",
                WorkRef: WorkRef
            )
        );

        await fixture.Recorder.RecordByDigestAsync(
            Tenant,
            Relationship,
            proposed.Digest,
            "accepted:p",
            default
        );

        Assert.Empty(await fixture.Store.ApplicationExecutionsAsync(fixture.Scope, default));
    }
}
