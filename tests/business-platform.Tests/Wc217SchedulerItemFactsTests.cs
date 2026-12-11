// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §9, §12 GK-R006 (WC217-R200: the scheduler reads the item's facts instead of trusting its caller)
// Constitutional basis: C-001, C-023, C-059, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>The scheduler's item-facts read: the locked digest exists only for the exact approved version with both records, and nothing is written.</summary>
public sealed class Wc217SchedulerItemFactsTests
{
    private const string Digest =
        "a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90";

    private sealed class FakeApprovals : ApprovalArtifactService
    {
        private readonly bool confirmed;
        private readonly bool enabled;

        public FakeApprovals(bool confirmed, bool enabled)
            : base(
                null!,
                null!,
                null!,
                null!,
                null!,
                TimeProvider.System,
                new ApprovalArtifactOptions(enabled)
            )
        {
            this.confirmed = confirmed;
            this.enabled = enabled;
        }

        public override bool Enabled => enabled;

        public override Task<ApprovedArtifactLink?> FindLinkAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid itemId,
            int approvedVersionNo,
            CancellationToken ct
        ) => Task.FromResult<ApprovedArtifactLink?>(new(Guid.NewGuid(), Digest, "SOCIAL_POST"));

        public override Task<ApprovalSteps> StepsAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid itemId,
            int approvedVersionNo,
            CancellationToken ct
        ) =>
            Task.FromResult(
                new ApprovalSteps(
                    true,
                    confirmed
                        ? new ScopeBinding("FACEBOOK", "page-1", new(2026, 12, 5), new(2026, 12, 5))
                        : null,
                    null
                )
            );
    }

    private static OperationCaller Scheduler() =>
        new(
            Harness.Tenant,
            Harness.Relationship,
            Guid.Empty,
            SchedulerActor.Name,
            WorkbenchAudiences.Delegate
        );

    private static async Task<(Harness Harness, ItemView Content)> ApprovedAsync()
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        return (harness, await harness.ApprovedContentAsync());
    }

    private static SchedulerItemFacts Facts(Harness harness, bool confirmed, bool enabled = true) =>
        new(harness.Store, harness.Connections, new FakeApprovals(confirmed, enabled));

    [Fact]
    public async Task TheLockedDigestIsTheApprovedVersionWithBothRecordsAndTheChannelIsReady()
    {
        var (harness, content) = await ApprovedAsync();

        var facts = await Facts(harness, confirmed: true)
            .ReadAsync(
                Scheduler(),
                content.ItemId,
                content.ApprovedVersionNo,
                CancellationToken.None
            );

        Assert.Equal(Digest, facts.LockedDigest);
        Assert.Equal(content.ApprovedVersionNo, facts.ItemVersion);
        Assert.Equal(content.ApprovedVersionNo, facts.ApprovedVersionNo);
        Assert.Equal("facebook", facts.Channel);
        Assert.Equal("FACEBOOK", facts.PlatformId);
        Assert.True(facts.ChannelReady);
        Assert.Equal(content.State, facts.State);
        Assert.Equal(content.ItemId, facts.ItemId);
    }

    [Fact]
    public async Task NoLockedDigestWithoutTheScopeConfirmationOrForAVersionThatIsNotTheApprovedOne()
    {
        var (harness, content) = await ApprovedAsync();

        var unconfirmed = await Facts(harness, confirmed: false)
            .ReadAsync(
                Scheduler(),
                content.ItemId,
                content.ApprovedVersionNo,
                CancellationToken.None
            );
        var otherVersion = await Facts(harness, confirmed: true)
            .ReadAsync(
                Scheduler(),
                content.ItemId,
                content.ApprovedVersionNo + 1,
                CancellationToken.None
            );
        var approvalsOff = await Facts(harness, confirmed: true, enabled: false)
            .ReadAsync(
                Scheduler(),
                content.ItemId,
                content.ApprovedVersionNo,
                CancellationToken.None
            );
        var noApprovals = await new SchedulerItemFacts(
            harness.Store,
            harness.Connections
        ).ReadAsync(Scheduler(), content.ItemId, content.ApprovedVersionNo, CancellationToken.None);

        Assert.Null(unconfirmed.LockedDigest);
        Assert.Null(otherVersion.LockedDigest);
        Assert.Equal(content.ApprovedVersionNo, otherVersion.ItemVersion);
        Assert.Null(approvalsOff.LockedDigest);
        Assert.Null(noApprovals.LockedDigest);
    }

    [Fact]
    public async Task ASlotIsReadThroughItsContentAndAMovedVersionLocksNothing()
    {
        var (harness, content) = await ApprovedAsync();
        var slotId = Guid.NewGuid();
        var staleSlotId = Guid.NewGuid();
        var now = DateTimeOffset.UnixEpoch;
        OperationItem Slot(Guid id, int version) =>
            new(
                Harness.Tenant,
                Harness.Relationship,
                id,
                OperationVocabulary.Kinds.Slot,
                null,
                null,
                content.ItemId,
                content.Title,
                null,
                new DateOnly(2026, 12, 5),
                null,
                OperationVocabulary.States.Scheduled,
                OperationVocabulary.AuthorStates.AgentSuggested,
                1,
                0,
                OperationVocabulary.Origins.Agent,
                null,
                null,
                null,
                "FACEBOOK",
                null,
                JsonSerializer.SerializeToElement(
                    new { contentVersion = version, slotProposal = true }
                ),
                now,
                now,
                SchedulerActor.Name
            );
        Assert.True(
            await harness.Store.InsertAsync(
                Slot(slotId, content.ApprovedVersionNo),
                CancellationToken.None
            )
        );
        Assert.True(
            await harness.Store.InsertAsync(
                Slot(staleSlotId, content.ApprovedVersionNo + 1),
                CancellationToken.None
            )
        );
        var reader = Facts(harness, confirmed: true);

        var current = await reader.ReadAsync(
            Scheduler(),
            slotId,
            content.ApprovedVersionNo,
            CancellationToken.None
        );
        var stale = await reader.ReadAsync(
            Scheduler(),
            staleSlotId,
            content.ApprovedVersionNo,
            CancellationToken.None
        );

        Assert.Equal(Digest, current.LockedDigest);
        Assert.Equal(OperationVocabulary.States.Scheduled, current.State);
        Assert.Null(stale.LockedDigest);
    }

    [Fact]
    public async Task AChannelThatIsNotConnectedIsNotReadyAndOnlyTheSchedulerMayRead()
    {
        var (harness, content) = await ApprovedAsync();
        harness.Connections.Facts.Clear();
        var reader = Facts(harness, confirmed: true);

        var disconnected = await reader.ReadAsync(
            Scheduler(),
            content.ItemId,
            content.ApprovedVersionNo,
            CancellationToken.None
        );
        var byOwner = await harness.RefusedAsync(() =>
            reader.ReadAsync(
                harness.Caller,
                content.ItemId,
                content.ApprovedVersionNo,
                CancellationToken.None
            )
        );
        var unknown = await harness.RefusedAsync(() =>
            reader.ReadAsync(Scheduler(), Guid.NewGuid(), 1, CancellationToken.None)
        );

        Assert.False(disconnected.ChannelReady);
        Assert.Equal(403, byOwner.Status);
        Assert.Equal(404, unknown.Status);
    }
}
