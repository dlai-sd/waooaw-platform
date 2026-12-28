// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R046, WC216-R047, WC216-R049 (GK-R014, GK-R015; the BP half of the exit)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063, FD-22, FD-23, FD-24

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;
using ArtifactPolicyVerdict = Waooaw.BusinessPlatform.Services.RealWork.PolicyVerdict;
using HarnessClock = Waooaw.BusinessPlatform.Tests.AgentOperation.FixedClock;
using PolicyVerdictKind = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The planner's slot is a proposal written by the scheduler, never publishable until the owner confirms it; publish-due is the owner's
/// publish run as the system actor with every refusal intact. The scheduler holds no authority: it cannot approve or confirm.
/// </summary>
public sealed class Wc216SlotsAndPublishDueTests
{
    private static readonly Guid Tenant = Harness.Tenant;
    private static readonly Guid Relationship = Harness.Relationship;
    private static readonly DateOnly SlotDay = new(2026, 12, 1); // the harness clock's own date: the slot's window is open

    private sealed class RecordingGateway : IRelationshipConstitutionalGateway
    {
        public sealed record Call(string ActionType, Guid CorrelationId, JsonElement Parameters);

        public List<Call> Attempts { get; } = [];
        public Dictionary<Guid, string> Evidence { get; } = [];

        public IEnumerable<Call> Calls(string actionType) =>
            Attempts.Where(call => call.ActionType == actionType);

        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            CancellationToken cancellationToken
        ) =>
            AuthorizeAndRecordAsync(
                tenantId,
                relationshipId,
                professionalType,
                actionType,
                correlationId,
                actionParameters,
                1,
                cancellationToken
            );

        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            int decisionSpaceVersion,
            CancellationToken cancellationToken
        )
        {
            Attempts.Add(
                new Call(
                    actionType,
                    correlationId,
                    JsonSerializer.SerializeToElement(actionParameters)
                )
            );
            var evidenceId = Guid.NewGuid();
            Evidence[evidenceId] = actionType;
            return Task.FromResult(evidenceId);
        }

        // Like the engine under CE-2: both evidence ids must be records it really issued, of the right kind.
        public Task<Guid> ValidateExecuteStepAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid artifactId,
            string artifactDigest,
            string artifactStatus,
            Guid approvalEvidenceId,
            Guid scopeEvidenceId,
            int approvalWindowHours,
            long decisionSpaceVersion,
            CancellationToken cancellationToken
        ) =>
            Evidence.GetValueOrDefault(approvalEvidenceId) == "EMPLOYMENT_ACCEPT_ARTIFACT_VERSION"
            && Evidence.GetValueOrDefault(scopeEvidenceId) == "EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY"
                ? Task.FromResult(artifactId)
                : Task.FromException<Guid>(
                    new ConstitutionalActionDeniedException("EVIDENCE_NOT_FOUND")
                );
    }

    private sealed class FixedVersions : IDecisionSpaceVersions
    {
        public long? Current(Guid tenantId, Guid relationshipId) => 7;
    }

    /// <summary>A fake policy service that also serves the verdict WC-215's approval reads, so a check and an approval meet.</summary>
    private sealed class FakePolicy : IPolicyCheckService, IArtifactPolicyVerdicts
    {
        public bool Enabled => true;
        public PolicyVerdictKind Outcome { get; set; } = PolicyVerdictKind.Allow;
        public List<PolicyCheckRequest> Requests { get; } = [];

        public Task<PolicyCheckResult> CheckAsync(PolicyCheckRequest request, CancellationToken ct)
        {
            Requests.Add(request);
            return Task.FromResult(
                new PolicyCheckResult(
                    Outcome,
                    "rules-1",
                    request.ArtifactDigest,
                    [new PolicyFinding("claims.domain", "pass", null, null, null)],
                    [],
                    [],
                    null,
                    null
                )
            );
        }

        public Task<PolicyCheckResult> RecheckAsync(
            PolicyCheckRequest request,
            CancellationToken ct
        ) => CheckAsync(request, ct);

        public ArtifactPolicyVerdict? For(
            Guid tenantId,
            Guid relationshipId,
            Guid artifactId,
            string digest
        ) => new(PolicyVerdicts.Wire(Outcome), "rules-1");
    }

    private sealed class Rig
    {
        public RecordingGateway Gateway { get; } = new();
        public InMemoryApprovedArtifactLinkStore Links { get; } = new();
        public ApprovalArtifactService Approvals { get; }
        public PublishEvidenceGuard Guard { get; }
        public HarnessClock Clock { get; }

        public Rig(HarnessClock clock, IArtifactPolicyVerdicts? policy = null)
        {
            Clock = clock;
            var versions = new FixedVersions();
            var windows = new ApprovalWindows(
                ApprovalWindowOptions.From(
                    new ConfigurationBuilder()
                        .AddInMemoryCollection(
                            new Dictionary<string, string?>
                            {
                                [ApprovalWindowOptions.HoursKey] = "24",
                                [ApprovalWindowOptions.ExtendedHoursKey] = "72",
                            }
                        )
                        .Build()
                )
            );
            var ledger = new InMemoryRealWorkLedger();
            var artifacts = new RealWorkArtifactService(ledger, clock);
            var decisions = new RealWorkDecisionService(
                ledger,
                artifacts,
                Gateway,
                clock,
                versions,
                null,
                new ApprovalExpiryPolicy(false, windows)
            );
            Approvals = new ApprovalArtifactService(
                artifacts,
                decisions,
                Links,
                new InMemoryApprovedOfferStore(),
                versions,
                clock,
                new ApprovalArtifactOptions(true),
                policy
            );
            Guard = new PublishEvidenceGuard(
                new ApprovedArtifactLinks(Links),
                windows,
                decisions,
                Gateway,
                versions,
                new PublishGuardOptions(true)
            );
        }

        public AgentOperationService Operation(Harness harness, bool scheduler = true) =>
            new(
                harness.Store,
                harness.Relationships,
                harness.Limits,
                harness.Connections,
                harness.Alerts,
                Clock,
                false,
                null,
                null,
                Guard,
                Approvals,
                new SchedulerOptions(scheduler)
            );
    }

    private static OperationCaller Scheduler() =>
        new(Tenant, Relationship, Guid.Empty, SchedulerActor.Name, WorkbenchAudiences.Delegate);

    private static async Task<(
        Harness Harness,
        Rig Rig,
        AgentOperationService Operation
    )> ReadyAsync(IArtifactPolicyVerdicts? policy = null, bool scheduler = true)
    {
        var harness = new Harness();
        var rig = new Rig(harness.Clock, policy);
        await harness.ReadyAsync();
        return (harness, rig, rig.Operation(harness, scheduler));
    }

    private static async Task<ItemView> ApprovedAsync(
        Harness harness,
        AgentOperationService operation,
        string key
    )
    {
        var proposed = await harness.ProposeOneAsync(Harness.Content(key));
        return await operation.ApproveAsync(
            harness.Caller,
            proposed.ItemId,
            proposed.VersionNo,
            null,
            CancellationToken.None
        );
    }

    private static Task<ItemView> PlanAsync(
        AgentOperationService operation,
        ItemView content,
        DateOnly? day = null,
        string? reason = null
    ) =>
        operation.ProposeSlotAsync(
            Scheduler(),
            new SlotProposal(
                content.ItemId,
                content.ApprovedVersionNo,
                "FACEBOOK",
                day ?? SlotDay,
                reason
            ),
            CancellationToken.None
        );

    private static Task<PublishDueResult> DueAsync(
        AgentOperationService operation,
        Guid itemId,
        int version
    ) => operation.PublishDueAsync(Scheduler(), itemId, version, CancellationToken.None);

    // ───────────────────────── R046: a proposal until the owner confirms it ─────────────────────────

    [Fact]
    public async Task ThePlannersSlotIsOnTheCalendarAsAProposalWrittenBySchedulerAndIsNotPublishableUntilTheOwnerConfirmsIt()
    {
        var (harness, rig, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        await operation.SetPublishAuthorityAsync(harness.Caller, true, CancellationToken.None);

        var slot = await PlanAsync(operation, content, reason: SlotPlannerReasons.QuietWindow);

        Assert.Equal(OperationVocabulary.Kinds.Slot, slot.Kind);
        Assert.Equal(OperationVocabulary.States.Scheduled, slot.State);
        Assert.Equal(OperationVocabulary.AuthorStates.AgentSuggested, slot.AuthorState);
        Assert.Equal(OperationVocabulary.Origins.Agent, slot.Origin);
        Assert.Equal(content.ItemId, slot.ParentId);
        Assert.True(slot.Payload.GetProperty("slotProposal").GetBoolean());
        Assert.Equal(SchedulerActor.Name, slot.Payload.GetProperty("proposedBy").GetString());
        var calendar = await operation.GetCalendarAsync(
            harness.Caller,
            SlotDay,
            SlotDay,
            false,
            CancellationToken.None
        );
        Assert.Contains(calendar.Entries, entry => entry.ItemId == slot.ItemId);
        Assert.Empty(rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY"));

        var before = await harness.RefusedAsync(() =>
            operation.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );
        Assert.Equal(SlotProposalCodes.NotConfirmed, before.Code);
        Assert.Empty(harness.Connections.Messages);

        var confirmed = await operation.ConfirmScopeAsync(
            harness.Caller,
            slot.ItemId,
            null,
            CancellationToken.None
        );
        var published = await operation.PublishAsync(
            harness.Caller,
            slot.ItemId,
            CancellationToken.None
        );

        Assert.Equal("page-1", confirmed.Steps!.ConfirmedTo!.AccountId);
        Assert.Equal(OperationVocabulary.States.Published, published.State);
        Assert.Single(harness.Connections.Messages);
        Assert.Single(rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY"));
    }

    [Fact]
    public async Task TheSchedulerCanNeitherApproveNorConfirmNorProposeWithTheSwitchOffOrAsAnyoneElse()
    {
        var (harness, rig, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        var waiting = await harness.ProposeOneAsync(Harness.Content("c2"));
        var slot = await PlanAsync(operation, content);

        var approve = await harness.RefusedAsync(() =>
            operation.ApproveAsync(
                Scheduler(),
                waiting.ItemId,
                waiting.VersionNo,
                null,
                CancellationToken.None
            )
        );
        var confirm = await harness.RefusedAsync(() =>
            operation.ConfirmScopeAsync(Scheduler(), slot.ItemId, null, CancellationToken.None)
        );
        var byOwner = await harness.RefusedAsync(() =>
            operation.ProposeSlotAsync(
                harness.Caller,
                new SlotProposal(
                    content.ItemId,
                    content.ApprovedVersionNo,
                    "FACEBOOK",
                    SlotDay,
                    null
                ),
                CancellationToken.None
            )
        );
        var off = rig.Operation(harness, scheduler: false);
        var switchedOff = await harness.RefusedAsync(() => PlanAsync(off, content));
        var dueOff = await harness.RefusedAsync(() =>
            DueAsync(off, slot.ItemId, content.ApprovedVersionNo)
        );

        Assert.Equal(AgentOperationCodes.ActNotPermitted, approve.Code);
        Assert.Equal(AgentOperationCodes.ActNotPermitted, confirm.Code);
        Assert.Equal(AgentOperationCodes.ActNotPermitted, byOwner.Code);
        Assert.Equal(404, switchedOff.Status);
        Assert.Equal(404, dueOff.Status);
        Assert.Single(rig.Gateway.Calls("EMPLOYMENT_ACCEPT_ARTIFACT_VERSION"));
        Assert.Empty(rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY"));
    }

    [Fact]
    public async Task AProposalIsRefusedForAnItemNotApprovedAtThatVersionAndNeverWithoutTheApprovalRecord()
    {
        var (harness, _, operation) = await ReadyAsync();
        var unapproved = await harness.ProposeOneAsync(Harness.Content("c1"));
        var approved = await ApprovedAsync(harness, operation, "c2");

        var notApproved = await harness.RefusedAsync(() =>
            operation.ProposeSlotAsync(
                Scheduler(),
                new SlotProposal(unapproved.ItemId, 1, "FACEBOOK", SlotDay, null),
                CancellationToken.None
            )
        );
        var staleVersion = await harness.RefusedAsync(() =>
            operation.ProposeSlotAsync(
                Scheduler(),
                new SlotProposal(
                    approved.ItemId,
                    approved.ApprovedVersionNo + 1,
                    "FACEBOOK",
                    SlotDay,
                    null
                ),
                CancellationToken.None
            )
        );
        var unknownReason = await harness.RefusedAsync(() =>
            PlanAsync(operation, approved, reason: "ANYTHING_ELSE")
        );

        Assert.Equal(AgentOperationCodes.NotApproved, notApproved.Code);
        Assert.Equal(AgentOperationCodes.NotApproved, staleVersion.Code);
        Assert.Equal(AgentOperationCodes.Invalid, unknownReason.Code);
        Assert.Empty(
            await harness.Service.ListAsync(harness.Caller, "SLOT", CancellationToken.None)
        );
    }

    [Fact]
    public async Task TheOwnerCanMoveAProposalAndTheSameProposalAgainNeverMovesItBack()
    {
        var (harness, _, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        var slot = await PlanAsync(operation, content);

        var moved = await operation.MoveAsync(
            harness.Caller,
            slot.ItemId,
            SlotDay.AddDays(1),
            null,
            null,
            CancellationToken.None
        );
        var again = await PlanAsync(operation, content);

        Assert.Equal(SlotDay.AddDays(1), moved.StartDate);
        Assert.Equal(slot.ItemId, again.ItemId);
        Assert.Equal(SlotDay.AddDays(1), again.StartDate);
        Assert.Single(
            await harness.Service.ListAsync(harness.Caller, "SLOT", CancellationToken.None)
        );
    }

    [Fact]
    public async Task ABatchFromTheDigestConfirmsEachProposedSlotWithItsOwnScopeRecord()
    {
        var (harness, rig, operation) = await ReadyAsync();
        var first = await PlanAsync(operation, await ApprovedAsync(harness, operation, "c1"));
        var second = await PlanAsync(
            operation,
            await ApprovedAsync(harness, operation, "c2"),
            SlotDay.AddDays(1)
        );

        var outcome = await operation.ConfirmScopeBatchAsync(
            harness.Caller,
            [first.ItemId, second.ItemId],
            null,
            CancellationToken.None
        );

        Assert.Equal(2, outcome.Confirmed.Count);
        Assert.Empty(outcome.Refused);
        Assert.Equal(2, rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY").Count());
    }

    // ───────────────────────── R047: publish-due is the owner's publish, run as the system actor ─────────────────────────

    [Fact]
    public async Task PublishDueAppliesEveryRefusalOfTheOwnersPublishInOrderAndPostsNothingUntilAllHold()
    {
        var (harness, _, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        var slot = await PlanAsync(operation, content);
        var version = content.ApprovedVersionNo;

        var noAuthority = await DueAsync(operation, slot.ItemId, version);
        await operation.SetPublishAuthorityAsync(harness.Caller, true, CancellationToken.None);
        await harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default,
            CancellationToken.None
        );
        var notSandbox = await DueAsync(operation, slot.ItemId, version);
        await harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default with
            {
                SandboxAccountIds = ["page-1"],
            },
            CancellationToken.None
        );
        var notConfirmed = await DueAsync(operation, slot.ItemId, version);
        var staleVersion = await DueAsync(operation, slot.ItemId, version + 1);

        Assert.Equal(PublishDueCodes.PublishAuthorityMissing, noAuthority.Code);
        Assert.Equal(PublishDueCodes.SandboxOnly, notSandbox.Code);
        Assert.Equal(PublishDueCodes.ScopeNotConfirmed, notConfirmed.Code);
        Assert.Equal(PublishDueCodes.NotApproved, staleVersion.Code);
        Assert.All(
            new[] { noAuthority, notSandbox, notConfirmed, staleVersion },
            result => Assert.Equal(PublishDueResult.Refused, result.State)
        );
        Assert.Empty(harness.Connections.Messages);

        await operation.ConfirmScopeAsync(
            harness.Caller,
            slot.ItemId,
            null,
            CancellationToken.None
        );
        var published = await DueAsync(operation, slot.ItemId, version);
        var replay = await DueAsync(operation, slot.ItemId, version);

        Assert.Equal(PublishDueResult.Published, published.State);
        Assert.Null(published.Code);
        Assert.Equal("post-1", published.ReceiptRef);
        Assert.Equal(PublishDueResult.Published, replay.State);
        Assert.Equal("post-1", replay.ReceiptRef);
        Assert.Single(harness.Connections.Messages);
    }

    [Fact]
    public async Task PublishDueDispatchesNothingBeforeTheSlotsDateAndOnItsDateItPublishes()
    {
        var (harness, _, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        await operation.SetPublishAuthorityAsync(harness.Caller, true, CancellationToken.None);
        var slot = await PlanAsync(operation, content, SlotDay.AddDays(1));
        await operation.ConfirmScopeAsync(
            harness.Caller,
            slot.ItemId,
            null,
            CancellationToken.None
        );

        var early = await DueAsync(operation, slot.ItemId, content.ApprovedVersionNo);

        Assert.Equal(PublishDueResult.Refused, early.State);
        Assert.Equal(PublishDueCodes.NotDue, early.Code);
        Assert.Empty(harness.Connections.Messages); // no one-day tolerance: the exact date comparison the schedule was accepted under

        harness.Clock.Value = harness.Clock.Value.AddDays(1);
        var onTheDay = await DueAsync(operation, slot.ItemId, content.ApprovedVersionNo);
        Assert.NotEqual(PublishDueCodes.NotDue, onTheDay.Code);
    }

    [Fact]
    public async Task PublishDueNamedByTheApprovedItemFindsItsOneSlotAndASlotMovedOutOfTheConfirmedDayIsRefused()
    {
        var (harness, _, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        await operation.SetPublishAuthorityAsync(harness.Caller, true, CancellationToken.None);
        var slot = await PlanAsync(operation, content);
        await operation.ConfirmScopeAsync(
            harness.Caller,
            slot.ItemId,
            null,
            CancellationToken.None
        );
        await operation.MoveAsync(
            harness.Caller,
            slot.ItemId,
            SlotDay.AddDays(3),
            null,
            null,
            CancellationToken.None
        );

        var moved = await DueAsync(operation, content.ItemId, content.ApprovedVersionNo);
        await operation.MoveAsync(
            harness.Caller,
            slot.ItemId,
            SlotDay,
            null,
            null,
            CancellationToken.None
        );
        var back = await DueAsync(operation, content.ItemId, content.ApprovedVersionNo);

        Assert.Equal(PublishDueCodes.NotDue, moved.Code); // moved to a later day: its window is not open yet (G-34)
        Assert.Equal(PublishDueResult.Published, back.State);
        Assert.Single(harness.Connections.Messages);
    }

    [Fact]
    public async Task PublishDueNeedsTheSchedulerAndAnItemOfTheRelationship()
    {
        var (harness, _, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        var slot = await PlanAsync(operation, content);

        var notTheScheduler = await harness.RefusedAsync(() =>
            operation.PublishDueAsync(
                harness.Caller,
                slot.ItemId,
                content.ApprovedVersionNo,
                CancellationToken.None
            )
        );
        var unknown = await DueAsync(operation, Guid.NewGuid(), content.ApprovedVersionNo);

        Assert.Equal(AgentOperationCodes.ActNotPermitted, notTheScheduler.Code);
        Assert.Equal(PublishDueResult.Refused, unknown.State);
        Assert.Equal(PublishDueCodes.NotFound, unknown.Code);
    }

    // ───────────────────────── R049: the BP half of the exit ─────────────────────────

    [Fact]
    public async Task ExitAPolicyCheckedProposalIsApprovedPlannedAsAProposalAndOnlyPublishedAfterConfirmationAndARevokedConnectionStopsAQueuedItem()
    {
        var policy = new FakePolicy();
        var (harness, rig, operation) = await ReadyAsync(policy);
        await operation.SetPublishAuthorityAsync(harness.Caller, true, CancellationToken.None);

        // A proposed post is policy-checked; a verdict that asks for changes keeps it from being approved.
        var held = await harness.ProposeOneAsync(Harness.Content("held"));
        policy.Outcome = PolicyVerdictKind.AllowWithChanges;
        var checkedHeld = await policy.CheckAsync(Request(held), CancellationToken.None);
        var notApproved = await harness.RefusedAsync(() =>
            operation.ApproveAsync(
                harness.Caller,
                held.ItemId,
                held.VersionNo,
                null,
                CancellationToken.None
            )
        );
        policy.Outcome = PolicyVerdictKind.Allow;
        var first = await harness.ProposeOneAsync(Harness.Content("first"));
        var checkedFirst = await policy.CheckAsync(Request(first), CancellationToken.None);
        var approved = await operation.ApproveAsync(
            harness.Caller,
            first.ItemId,
            first.VersionNo,
            null,
            CancellationToken.None
        );

        Assert.Equal(PolicyVerdictKind.AllowWithChanges, checkedHeld.Verdict);
        Assert.Equal("REAL_WORK_POLICY_NOT_ALLOWED", notApproved.Code);
        Assert.Equal(PolicyVerdictKind.Allow, checkedFirst.Verdict);
        Assert.True(approved.IsApproved);
        Assert.Equal(2, policy.Requests.Count);

        // The approved item is planned into a slot proposal; it is not published until the owner confirms it.
        var slot = await PlanAsync(operation, approved, reason: SlotPlannerReasons.CapReached);
        var beforeConfirm = await DueAsync(operation, slot.ItemId, approved.ApprovedVersionNo);
        await operation.ConfirmScopeAsync(
            harness.Caller,
            slot.ItemId,
            null,
            CancellationToken.None
        );
        var afterConfirm = await DueAsync(operation, slot.ItemId, approved.ApprovedVersionNo);

        Assert.Equal(PublishDueCodes.ScopeNotConfirmed, beforeConfirm.Code);
        Assert.Equal(PublishDueResult.Published, afterConfirm.State);
        Assert.Single(harness.Connections.Messages);

        // A queued, confirmed item stops when the connection is revoked: nothing is posted and the owner is told.
        var second = await ApprovedAsync(harness, operation, "second");
        var queued = await PlanAsync(operation, second, SlotDay.AddDays(1));
        await operation.ConfirmScopeAsync(
            harness.Caller,
            queued.ItemId,
            null,
            CancellationToken.None
        );
        harness.Connections.NeedsRepairOnPublish = true;
        harness.Clock.Value = new DateTimeOffset(2026, 12, 2, 0, 0, 0, TimeSpan.Zero); // the queued slot's own day: its window is open (G-34), inside the approval window
        var revoked = await DueAsync(operation, queued.ItemId, second.ApprovedVersionNo);

        Assert.Equal(PublishDueResult.Refused, revoked.State);
        Assert.Equal(PublishDueCodes.NotConnected, revoked.Code);
        Assert.Single(harness.Connections.Messages);
        Assert.Contains("CONNECTION_NEEDS_REPAIR", harness.Alerts.Signals);
        Assert.Equal(2, rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY").Count());
    }

    private static PolicyCheckRequest Request(ItemView content) =>
        new(
            Tenant,
            Relationship,
            content.ItemId,
            new string('a', 64),
            Guid.NewGuid().ToString("N"),
            "CONTENT",
            "facebook",
            null,
            "en",
            content.Body ?? content.Title,
            null,
            "marketing",
            null,
            Harness.Now,
            JsonSerializer.SerializeToElement(new { text = content.Body ?? content.Title })
        );
}
