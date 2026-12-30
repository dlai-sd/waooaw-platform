// Implements: work-contracts/WC-215-trusted-approval-for-publishing.md WC215-R016, WC215-R017, WC215-R018, WC215-R019, WC215-R020, WC215-R021, WC215-R022, WC215-R023, WC215-R024, WC215-R025, WC215-R026, WC215-R027, WC215-R028, WC215-R031, WC215-R032, WC215-R034, WC215-R035, WC215-R036, WC215-R037, WC215-R038, WC215-R039, WC215-R040
// Constitutional basis: C-001, C-005, C-023, C-059, C-063, ADR-071

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;
using HarnessClock = Waooaw.BusinessPlatform.Tests.AgentOperation.FixedClock;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc215ApprovalArtifactTests
{
    private static readonly Guid Tenant = Harness.Tenant;
    private static readonly Guid Relationship = Harness.Relationship;
    private static readonly DateOnly SlotDay = new(2026, 12, 5);

    private sealed class RecordingGateway : IRelationshipConstitutionalGateway
    {
        public sealed record Call(
            string ActionType,
            Guid CorrelationId,
            JsonElement Parameters,
            int DecisionSpaceVersion
        );

        public List<Call> Attempts { get; } = [];
        public Exception? Fail { get; set; }
        public bool ReturnEmpty { get; set; }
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
                    JsonSerializer.SerializeToElement(actionParameters),
                    decisionSpaceVersion
                )
            );
            if (Fail is not null)
                return Task.FromException<Guid>(Fail);
            var evidenceId = ReturnEmpty ? Guid.Empty : Guid.NewGuid();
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
        public long? Value { get; set; } = 7;

        public long? Current(Guid tenantId, Guid relationshipId) => Value;
    }

    private sealed class FakePolicy(string? outcome) : IArtifactPolicyVerdicts
    {
        public PolicyVerdict? For(
            Guid tenantId,
            Guid relationshipId,
            Guid artifactId,
            string digest
        ) => outcome is null ? null : new PolicyVerdict(outcome, "rules-1");
    }

    private sealed class Rig
    {
        public InMemoryRealWorkLedger Ledger { get; } = new();
        public HarnessClock Clock { get; }
        public RecordingGateway Gateway { get; } = new();
        public FixedVersions Versions { get; } = new();
        public InMemoryApprovedArtifactLinkStore Links { get; } = new();
        public InMemoryApprovedOfferStore Offers { get; } = new();
        public ApprovalWindows Windows { get; }
        public RealWorkArtifactService Artifacts { get; }
        public RealWorkDecisionService Decisions { get; }
        public ApprovalArtifactService Approvals { get; }

        public Rig(
            bool expiry = false,
            HarnessClock? clock = null,
            IArtifactPolicyVerdicts? policy = null
        )
        {
            Clock = clock ?? new HarnessClock(Harness.Now);
            Windows = new ApprovalWindows(
                ApprovalWindowOptions.From(
                    Settings(
                        (ApprovalWindowOptions.HoursKey, "24"),
                        (ApprovalWindowOptions.ExtendedHoursKey, "72")
                    )
                )
            );
            Artifacts = new RealWorkArtifactService(Ledger, Clock);
            Decisions = new RealWorkDecisionService(
                Ledger,
                Artifacts,
                Gateway,
                Clock,
                Versions,
                null,
                new ApprovalExpiryPolicy(expiry, Windows)
            );
            Approvals = new ApprovalArtifactService(
                Artifacts,
                Decisions,
                Links,
                Offers,
                Versions,
                Clock,
                new ApprovalArtifactOptions(true),
                policy
            );
        }

        public PublishEvidenceGuard Guard() =>
            new(
                new ApprovedArtifactLinks(Links),
                Windows,
                Decisions,
                Gateway,
                Versions,
                new PublishGuardOptions(true)
            );

        public AgentOperationService Operation(Harness harness, bool guarded = true) =>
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
                guarded ? Guard() : null,
                Approvals
            );
    }

    private static IConfiguration Settings(params (string Key, string Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.ToDictionary(item => item.Key, item => (string?)item.Value)
            )
            .Build();

    private static JsonElement Json(object value) => JsonSerializer.SerializeToElement(value);

    private static ApprovalActor Owner(string audience = WorkbenchAudiences.CustomerOwner) =>
        new(Tenant, Relationship, Guid.NewGuid(), audience, "TEST_PROFESSIONAL");

    private static ApprovedItemFacts Item(
        string kind = "CONTENT",
        string title = "Festival post",
        string? body = "Happy festival from the clinic.",
        string? platform = "FACEBOOK",
        int version = 2,
        Guid? id = null,
        object? payload = null
    ) => new(id ?? Guid.NewGuid(), kind, title, body, platform, Json(payload ?? new { }), version);

    private static async Task<DateTimeOffset> NowAfterAsync(Rig rig, TimeSpan span)
    {
        await Task.CompletedTask;
        rig.Clock.Value = rig.Clock.Value + span;
        return rig.Clock.Value;
    }

    private static ScopeTarget Target(
        ApprovedItemFacts item,
        string platform = "FACEBOOK",
        string account = "page-1",
        DateOnly? day = null,
        Guid? slot = null
    ) =>
        new(
            item.ItemId,
            item.ApprovedVersionNo,
            slot ?? Guid.NewGuid(),
            platform,
            account,
            day ?? SlotDay,
            day ?? SlotDay
        );

    // ───────────────────────── mapping and digest (R016, R017, R018, R024) ─────────────────────────

    [Fact]
    public void TheSameContentGivesTheSameDigestWhateverTheOrderOfItsProperties()
    {
        var one = RealWorkDigest.Of(
            JsonDocument.Parse("""{"a":1,"b":{"c":2,"d":[1,2]}}""").RootElement
        );
        var other = RealWorkDigest.Of(
            JsonDocument.Parse("""{ "b": {"d":[1,2], "c":2}, "a":1 }""").RootElement
        );
        var reorderedArray = RealWorkDigest.Of(
            JsonDocument.Parse("""{"a":1,"b":{"c":2,"d":[2,1]}}""").RootElement
        );

        Assert.Equal(one, other);
        Assert.NotEqual(one, reorderedArray);
    }

    [Fact]
    public async Task ApprovingAnItemVersionCreatesTheExactArtifactTheLinkAndTheApprovalEvidenceInOneAct()
    {
        var rig = new Rig();
        var owner = Owner();
        var item = Item(
            payload: new
            {
                payloadType = "POST",
                media = new[] { new { assetId = "asset-1", digest = "sha256:aa" } },
            }
        );

        var link = await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);

        var artifact = rig.Artifacts.Get(Tenant, Relationship, link.ArtifactId)!;
        Assert.Equal(ArtifactStatus.Locked, artifact.Status);
        Assert.Equal("CONTENT", artifact.ArtifactType);
        var expectedContent = JsonSerializer.Serialize(
            new
            {
                itemId = item.ItemId.ToString("D"),
                kind = "CONTENT",
                payloadType = "POST",
                text = "Happy festival from the clinic.",
                platform = "FACEBOOK",
                media = new[] { new { assetId = "asset-1", digest = "sha256:aa" } },
            }
        );
        Assert.Equal(
            RealWorkDigest.Canonical(JsonDocument.Parse(expectedContent).RootElement),
            RealWorkDigest.Canonical(artifact.Content)
        );
        // The digest is BP's own, over the type and the exact content; no client value reaches it.
        Assert.Equal(
            RealWorkDigest.Of(Json(new { artifactType = "CONTENT", content = artifact.Content })),
            link.ArtifactDigest
        );
        var stored = await rig.Links.FindAsync(
            Tenant,
            Relationship,
            item.ItemId,
            item.ApprovedVersionNo,
            CancellationToken.None
        );
        Assert.Equal(link.ArtifactId, stored!.ArtifactId);
        Assert.Equal(owner.ParticipantId, stored.ApprovedBy);
        var call = Assert.Single(rig.Gateway.Calls("EMPLOYMENT_ACCEPT_ARTIFACT_VERSION"));
        Assert.Equal(7, call.DecisionSpaceVersion);
        Assert.Equal(owner.ParticipantId, call.Parameters.GetProperty("actorId").GetGuid());
        Assert.Equal(stored.ApprovalEvidenceId, rig.Gateway.Evidence.Single().Key);
    }

    [Fact]
    public async Task ChangingAnyByteOfTextOrAnyMediaDigestChangesTheDigest()
    {
        var rig = new Rig();
        var id = Guid.NewGuid();
        async Task<string> DigestOf(string body, string mediaDigest, int version) =>
            (
                await rig.Approvals.RecordApprovalAsync(
                    Owner(),
                    Item(
                        body: body,
                        id: id,
                        version: version,
                        payload: new
                        {
                            media = new[] { new { assetId = "a", digest = mediaDigest } },
                        }
                    ),
                    CancellationToken.None
                )
            ).ArtifactDigest;

        var baseline = await DigestOf("Happy festival.", "d1", 2);
        var text = await DigestOf("Happy festival!", "d1", 4);
        var media = await DigestOf("Happy festival.", "d2", 6);
        var same = await DigestOf("Happy festival.", "d1", 8);

        Assert.Equal(3, new[] { baseline, text, media }.Distinct().Count());
        Assert.Equal(baseline, same);
    }

    [Fact]
    // covers M04-A10-02
    public async Task ApprovingTheSameVersionTwiceReturnsTheSameArtifactAndTheSameEvidence()
    {
        var rig = new Rig();
        var owner = Owner();
        var item = Item();

        var first = await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);
        var again = await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);

        Assert.Equal(first, again);
        Assert.Single(rig.Artifacts.List(Tenant, Relationship));
        Assert.Single(rig.Gateway.Calls("EMPLOYMENT_ACCEPT_ARTIFACT_VERSION"));
    }

    [Fact]
    // covers M04-A07-02
    public async Task AnEditedItemHasANewDigestAndANewArtifactAndTheOldApprovalDoesNotApplyToIt()
    {
        var rig = new Rig();
        var id = Guid.NewGuid();
        var original = await rig.Approvals.RecordApprovalAsync(
            Owner(),
            Item(id: id, version: 2),
            CancellationToken.None
        );
        var edited = Item(id: id, body: "A different sentence.", version: 4);
        var newContent = ApprovalArtifactService.ExactContent(edited);
        var proposedOnly = rig.Artifacts.Propose(
            Tenant,
            Relationship,
            new ArtifactProposal("CONTENT", newContent, "Festival post")
        );

        var oldApproval = rig.Decisions.Check(
            Tenant,
            Relationship,
            proposedOnly.ArtifactId,
            proposedOnly.Digest
        );

        Assert.NotEqual(original.ArtifactDigest, proposedOnly.Digest);
        Assert.NotEqual(original.ArtifactId, proposedOnly.ArtifactId);
        Assert.False(oldApproval.Executable);
        Assert.Equal("ARTIFACT_PROPOSED", oldApproval.BlockedReason);
        Assert.Null(oldApproval.Approval);
    }

    // ───────────────────────── decisions (R019, R020, R026) ─────────────────────────

    [Fact]
    public async Task AnApprovalWithAWrongDigestIsRefusedAndAScopeBeforeApprovalIsRefused()
    {
        var rig = new Rig();
        var artifact = rig.Artifacts.Propose(
            Tenant,
            Relationship,
            new ArtifactProposal("CONTENT", Json(new { text = "x" }), "A post")
        );

        var wrongDigest = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            rig.Decisions.ApproveAsync(
                Tenant,
                Relationship,
                Guid.NewGuid(),
                "TEST_PROFESSIONAL",
                artifact.ArtifactId,
                new string('0', 64),
                Guid.NewGuid(),
                7,
                CancellationToken.None
            )
        );
        var scopeFirst = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            rig.Decisions.ConfirmScopeAsync(
                Tenant,
                Relationship,
                Guid.NewGuid(),
                "TEST_PROFESSIONAL",
                artifact.ArtifactId,
                artifact.Digest,
                Guid.NewGuid(),
                7,
                CancellationToken.None
            )
        );

        Assert.Equal("REAL_WORK_DIGEST_MISMATCH", wrongDigest.Code);
        Assert.Equal("REAL_WORK_APPROVAL_REQUIRED_FIRST", scopeFirst.Code);
        Assert.Empty(rig.Gateway.Attempts);
    }

    [Theory]
    [InlineData("agent")]
    [InlineData("system")]
    [InlineData(WorkbenchAudiences.Steward)]
    [InlineData(WorkbenchAudiences.Beneficiary)]
    // covers M04-A10-04
    public async Task ApprovalAndScopeAreRefusedForAgentStewardBeneficiaryAndSystemAudiences(
        string audience
    )
    {
        var rig = new Rig();
        var item = Item();
        var refused = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            rig.Approvals.RecordApprovalAsync(Owner(audience), item, CancellationToken.None)
        );
        await rig.Approvals.RecordApprovalAsync(Owner(), item, CancellationToken.None);
        var scopeRefused = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            rig.Approvals.ConfirmScopeAsync(Owner(audience), Target(item), CancellationToken.None)
        );

        Assert.Equal(ApprovalActCodes.ActorNotPermitted, refused.Code);
        Assert.Equal(ApprovalActCodes.ActorNotPermitted, scopeRefused.Code);
        Assert.Empty(rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY"));
        Assert.Single(rig.Gateway.Calls("EMPLOYMENT_ACCEPT_ARTIFACT_VERSION"));
    }

    [Fact]
    public async Task AnActWithoutARealParticipantIsRefused()
    {
        var rig = new Rig();
        var systemInOwnersClothes = new ApprovalActor(
            Tenant,
            Relationship,
            Guid.Empty,
            WorkbenchAudiences.CustomerOwner,
            "TEST_PROFESSIONAL"
        );

        var refused = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            rig.Approvals.RecordApprovalAsync(systemInOwnersClothes, Item(), CancellationToken.None)
        );

        Assert.Equal(ApprovalActCodes.ActorNotPermitted, refused.Code);
        Assert.Empty(rig.Gateway.Attempts);
    }

    [Fact]
    public async Task AnEmptyEvidenceIdNeverLocksTheArtifactOrConfirmsTheScope()
    {
        var rig = new Rig();
        var item = Item();
        rig.Gateway.ReturnEmpty = true;

        var approval = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            rig.Approvals.RecordApprovalAsync(Owner(), item, CancellationToken.None)
        );

        Assert.Equal("REAL_WORK_APPROVAL_EVIDENCE_REQUIRED", approval.Code);
        var artifact = Assert.Single(rig.Artifacts.List(Tenant, Relationship));
        Assert.Equal(ArtifactStatus.Proposed, artifact.Status);
        Assert.Empty(rig.Ledger.List(Tenant, Relationship, RealWorkKinds.Decision));
        Assert.Null(
            await rig.Links.FindAsync(
                Tenant,
                Relationship,
                item.ItemId,
                item.ApprovedVersionNo,
                CancellationToken.None
            )
        );

        rig.Gateway.ReturnEmpty = false;
        await rig.Approvals.RecordApprovalAsync(Owner(), item, CancellationToken.None);
        rig.Gateway.ReturnEmpty = true;
        var scope = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            rig.Approvals.ConfirmScopeAsync(Owner(), Target(item), CancellationToken.None)
        );
        Assert.Equal("REAL_WORK_SCOPE_EVIDENCE_REQUIRED", scope.Code);
        Assert.DoesNotContain(
            rig.Ledger.List(Tenant, Relationship, RealWorkKinds.Decision),
            record =>
                record.IdempotencyKey.StartsWith(
                    DecisionKinds.ScopeConfirmation,
                    StringComparison.Ordinal
                )
        );
    }

    // ───────────────────────── scope act (R025, R027, R028) ─────────────────────────

    [Fact]
    // covers M04-A09-01, M04-A09-02, M04-A09-03, M04-A09-04
    public async Task ScopeComesOnlyFromTheOwnersSeparateActAndBindsArtifactDigestVersionPlatformAccountAndWindow()
    {
        var rig = new Rig();
        var owner = Owner();
        var item = Item();
        var link = await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);

        var beforeTheAct = rig.Decisions.Check(
            Tenant,
            Relationship,
            link.ArtifactId,
            link.ArtifactDigest
        );
        rig.Versions.Value = 9;
        var scope = await rig.Approvals.ConfirmScopeAsync(
            owner,
            Target(item),
            CancellationToken.None
        );

        Assert.Equal("SCOPE_CONFIRMATION_MISSING", beforeTheAct.BlockedReason);
        Assert.Equal(DecisionKinds.ScopeConfirmation, scope.Kind);
        Assert.Equal(link.ArtifactId, scope.ArtifactId);
        Assert.Equal(link.ArtifactDigest, scope.ArtifactDigest);
        Assert.Equal(9, scope.DecisionSpaceVersion);
        Assert.Equal(new ScopeBinding("FACEBOOK", "page-1", SlotDay, SlotDay), scope.Scope);
        Assert.Equal(owner.ParticipantId, scope.ActorId);
        var sent = Assert.Single(rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY"));
        Assert.Equal(9, sent.DecisionSpaceVersion);
        Assert.Equal("page-1", sent.Parameters.GetProperty("accountId").GetString());
        Assert.Equal("FACEBOOK", sent.Parameters.GetProperty("platform").GetString());
        Assert.Equal(
            link.ArtifactDigest,
            sent.Parameters.GetProperty("artifactDigest").GetString()
        );
        Assert.NotEqual(
            scope.EvidenceId,
            rig.Decisions.Check(
                Tenant,
                Relationship,
                link.ArtifactId,
                link.ArtifactDigest
            ).Approval!.EvidenceId
        );
    }

    [Fact]
    public async Task AChangedAccountOrAMovedSlotGivesScopeTargetChangedAndNeedsAFreshOwnerAct()
    {
        var rig = new Rig();
        var owner = Owner();
        var item = Item();
        await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);
        await rig.Approvals.ConfirmScopeAsync(owner, Target(item), CancellationToken.None);

        async Task<ScopeTargetVerdict> Check(string platform, string account, DateOnly day) =>
            await rig.Approvals.CheckScopeTargetAsync(
                Tenant,
                Relationship,
                item.ItemId,
                item.ApprovedVersionNo,
                platform,
                account,
                day,
                CancellationToken.None
            );

        Assert.True((await Check("FACEBOOK", "page-1", SlotDay)).Unchanged);
        Assert.Equal(
            ApprovalActCodes.ScopeTargetChanged,
            (await Check("FACEBOOK", "page-2", SlotDay)).Reason
        );
        Assert.Equal(
            ApprovalActCodes.ScopeTargetChanged,
            (await Check("FACEBOOK", "page-1", SlotDay.AddDays(4))).Reason
        );
        Assert.Equal(
            ApprovalActCodes.ScopeTargetChanged,
            (await Check("INSTAGRAM", "page-1", SlotDay)).Reason
        );

        var fresh = await rig.Approvals.ConfirmScopeAsync(
            owner,
            Target(item, account: "page-2"),
            CancellationToken.None
        );

        Assert.Equal("page-2", fresh.Scope!.AccountId);
        Assert.True((await Check("FACEBOOK", "page-2", SlotDay)).Unchanged);
        Assert.Equal(2, rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY").Count());
    }

    [Fact]
    // covers M04-A09-05, M04-A10-01
    public async Task AChangedDecisionSpaceVersionGivesScopeConfirmationStale()
    {
        var rig = new Rig();
        var owner = Owner();
        var item = Item();
        await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);
        await rig.Approvals.ConfirmScopeAsync(owner, Target(item), CancellationToken.None);
        rig.Versions.Value = 8;

        var verdict = await rig.Approvals.CheckScopeTargetAsync(
            Tenant,
            Relationship,
            item.ItemId,
            item.ApprovedVersionNo,
            "FACEBOOK",
            "page-1",
            SlotDay,
            CancellationToken.None
        );

        Assert.False(verdict.Unchanged);
        Assert.Equal("SCOPE_CONFIRMATION_STALE", verdict.Reason);
    }

    // ───────────────────────── expiry (R021, R031, R037) ─────────────────────────

    [Fact]
    public async Task AnApprovalOlderThanItsWindowGivesApprovalExpiredAndTheArtifactIsBackToProposed()
    {
        var rig = new Rig(expiry: true);
        var owner = Owner();
        var item = Item();
        var link = await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);
        await rig.Approvals.ConfirmScopeAsync(owner, Target(item), CancellationToken.None);
        ArtifactDecisionState Check() =>
            rig.Decisions.Check(Tenant, Relationship, link.ArtifactId, link.ArtifactDigest);

        Assert.True(Check().Executable);
        await NowAfterAsync(rig, TimeSpan.FromHours(24));
        Assert.True(Check().Executable);
        await NowAfterAsync(rig, TimeSpan.FromSeconds(1));
        var expired = Check();

        Assert.False(expired.Executable);
        Assert.Equal("APPROVAL_EXPIRED", expired.BlockedReason);
        Assert.Equal(ArtifactStatus.Proposed, expired.ArtifactStatus);
        var verdict = await rig.Guard()
            .VerifyAsync(
                Tenant,
                Relationship,
                item.ItemId,
                item.ApprovedVersionNo,
                null,
                CancellationToken.None
            );
        Assert.False(verdict.Allowed);
        Assert.Equal("APPROVAL_EXPIRED", verdict.Reason);
    }

    [Fact]
    public async Task AFreshOwnerActAfterExpiryRecordsANewApprovalAndNeedsANewScope()
    {
        var rig = new Rig(expiry: true);
        var owner = Owner();
        var first = Item(version: 2);
        var link = await rig.Approvals.RecordApprovalAsync(owner, first, CancellationToken.None);
        await rig.Approvals.ConfirmScopeAsync(owner, Target(first), CancellationToken.None);
        await NowAfterAsync(rig, TimeSpan.FromHours(25));

        var again = await rig.Approvals.RecordApprovalAsync(
            owner,
            Item(id: first.ItemId, version: 4),
            CancellationToken.None
        );
        var state = rig.Decisions.Check(Tenant, Relationship, link.ArtifactId, link.ArtifactDigest);

        Assert.Equal(link.ArtifactId, again.ArtifactId);
        Assert.Equal(2, rig.Gateway.Calls("EMPLOYMENT_ACCEPT_ARTIFACT_VERSION").Count());
        Assert.Equal("SCOPE_CONFIRMATION_MISSING", state.BlockedReason);
        await rig.Approvals.ConfirmScopeAsync(
            owner,
            Target(Item(id: first.ItemId, version: 4)),
            CancellationToken.None
        );
        Assert.True(
            rig.Decisions.Check(
                Tenant,
                Relationship,
                link.ArtifactId,
                link.ArtifactDigest
            ).Executable
        );
    }

    [Fact]
    public async Task WithTheExpirySwitchOffNothingExpires()
    {
        var rig = new Rig(expiry: false);
        var owner = Owner();
        var item = Item();
        var link = await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);
        await rig.Approvals.ConfirmScopeAsync(owner, Target(item), CancellationToken.None);
        await NowAfterAsync(rig, TimeSpan.FromDays(30));

        Assert.True(
            rig.Decisions.Check(
                Tenant,
                Relationship,
                link.ArtifactId,
                link.ArtifactDigest
            ).Executable
        );
    }

    [Fact]
    public void TheWindowIsTwentyFourHoursForRepliesSendsOffersAndBookingsAndSeventyTwoForBriefsAndPlans()
    {
        var windows = new Rig().Windows;

        foreach (
            var kind in new[]
            {
                "MESSAGE_REPLY",
                "MESSAGE_OUTBOUND",
                "OFFER",
                "BOOKING_REQUEST",
                "CONTENT",
            }
        )
            Assert.Equal(24, windows.HoursFor(kind));
        foreach (var kind in new[] { "CAMPAIGN_BRIEF", "PLAN_NODE" })
            Assert.Equal(72, windows.HoursFor(kind));
        foreach (var kind in new[] { "EVENT", "SPEND_PLAN", "HANDOVER", "NOT_A_KIND" })
            Assert.Null(windows.HoursFor(kind));
        Assert.Null(new ApprovalWindows(Settings()).HoursFor("CONTENT"));
    }

    [Fact]
    public async Task EachWindowExpiresOnItsOwnClockAndASequencePlanApprovalCoversNoSend()
    {
        var rig = new Rig(expiry: true);
        var owner = Owner();
        var offer = await rig.Approvals.RecordApprovalAsync(
            owner,
            Item("OFFER"),
            CancellationToken.None
        );
        var brief = await rig.Approvals.RecordApprovalAsync(
            owner,
            Item("CAMPAIGN_BRIEF"),
            CancellationToken.None
        );
        var plan = await rig.Approvals.RecordApprovalAsync(
            owner,
            Item("PLAN_NODE"),
            CancellationToken.None
        );
        var send = rig.Artifacts.Propose(
            Tenant,
            Relationship,
            new ArtifactProposal("MESSAGE_OUTBOUND", Json(new { text = "Hello" }), "A reminder")
        );
        async Task Scope(ApprovedArtifactLink link, ApprovedItemFacts _) =>
            await rig.Decisions.ConfirmScopeAsync(
                Tenant,
                Relationship,
                owner.ParticipantId,
                "TEST_PROFESSIONAL",
                link.ArtifactId,
                link.ArtifactDigest,
                Guid.NewGuid(),
                7,
                CancellationToken.None
            );
        await Scope(offer, Item());
        await Scope(brief, Item());
        await Scope(plan, Item());
        string? Reason(ApprovedArtifactLink link) =>
            rig
                .Decisions.Check(Tenant, Relationship, link.ArtifactId, link.ArtifactDigest)
                .BlockedReason;

        await NowAfterAsync(rig, TimeSpan.FromHours(30));
        Assert.Equal("APPROVAL_EXPIRED", Reason(offer));
        Assert.Null(Reason(brief));
        Assert.Null(Reason(plan));
        await NowAfterAsync(rig, TimeSpan.FromHours(43));
        Assert.Equal("APPROVAL_EXPIRED", Reason(brief));
        Assert.Equal("APPROVAL_EXPIRED", Reason(plan));
        Assert.Equal(
            "ARTIFACT_PROPOSED",
            rig.Decisions.Check(Tenant, Relationship, send.ArtifactId, send.Digest).BlockedReason
        );
    }

    [Fact]
    public async Task AnEnvironmentWithoutAWindowRefusesInsteadOfFallingBackToANumber()
    {
        var rig = new Rig(expiry: true);
        var owner = Owner();
        var item = Item();
        var link = await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);
        await rig.Approvals.ConfirmScopeAsync(owner, Target(item), CancellationToken.None);
        var noWindows = new RealWorkDecisionService(
            rig.Ledger,
            rig.Artifacts,
            rig.Gateway,
            rig.Clock,
            rig.Versions,
            null,
            new ApprovalExpiryPolicy(true, new ApprovalWindows(Settings()))
        );

        var state = noWindows.Check(Tenant, Relationship, link.ArtifactId, link.ArtifactDigest);

        Assert.False(state.Executable);
        Assert.Equal("APPROVAL_WINDOW_NOT_CONFIGURED", state.BlockedReason);
    }

    // ───────────────────────── policy, offers, kinds, pauses (R022, R035, R038, R039, R040) ─────────────────────────

    [Theory]
    [InlineData("ALLOW_WITH_CHANGES", false)]
    [InlineData("BLOCK", false)]
    [InlineData("ALLOW", true)]
    [InlineData(null, true)]
    public async Task AnArtifactWithAChangesOrBlockVerdictIsNotReadyToApproveAndCannotBeApproved(
        string? outcome,
        bool ready
    )
    {
        var rig = new Rig(policy: new FakePolicy(outcome));
        var item = Item();
        var content = ApprovalArtifactService.ExactContent(item);
        var artifact = rig.Artifacts.Propose(
            Tenant,
            Relationship,
            new ArtifactProposal(
                "CONTENT",
                content,
                item.Title,
                [],
                "Only this exact content, to the platform and account confirmed when it is scheduled."
            )
        );

        Assert.Equal(
            ready,
            rig.Approvals.ReadyToApprove(Tenant, Relationship, artifact.ArtifactId, artifact.Digest)
        );
        if (ready)
            await rig.Approvals.RecordApprovalAsync(Owner(), item, CancellationToken.None);
        else
        {
            var refused = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
                rig.Approvals.RecordApprovalAsync(Owner(), item, CancellationToken.None)
            );
            Assert.Equal("REAL_WORK_POLICY_NOT_ALLOWED", refused.Code);
            Assert.Empty(rig.Gateway.Attempts);
        }
    }

    [Fact]
    public async Task ApprovingAnOfferItemMakesThePlatformWriteAnApprovedOfferAndAChangeNeedsAFreshApproval()
    {
        var rig = new Rig();
        var owner = Owner();
        var id = Guid.NewGuid();
        var offer = Item(
            "OFFER",
            "Spring cleaning",
            "Teeth cleaning for 999 rupees until 31 December.",
            null,
            2,
            id
        );

        var link = await rig.Approvals.RecordApprovalAsync(owner, offer, CancellationToken.None);
        await rig.Approvals.RecordApprovalAsync(owner, offer, CancellationToken.None);
        var written = Assert.Single(
            await rig.Offers.ListAsync(Tenant, Relationship, CancellationToken.None)
        );

        Assert.Equal(link.ArtifactId, written.OfferId);
        Assert.Equal(link.ArtifactDigest, written.ArtifactDigest);
        Assert.Equal(
            "Teeth cleaning for 999 rupees until 31 December.",
            written.Terms.GetProperty("text").GetString()
        );
        Assert.Equal(owner.ParticipantId, written.ApprovedBy);

        var changed = await rig.Approvals.RecordApprovalAsync(
            owner,
            Item(
                "OFFER",
                "Spring cleaning",
                "Teeth cleaning for 799 rupees until 31 December.",
                null,
                4,
                id
            ),
            CancellationToken.None
        );
        var all = await rig.Offers.ListAsync(Tenant, Relationship, CancellationToken.None);

        Assert.Equal(2, all.Count);
        Assert.NotEqual(link.ArtifactId, changed.ArtifactId);
        await rig.Approvals.RecordApprovalAsync(owner, Item("CONTENT"), CancellationToken.None);
        await rig.Approvals.RecordApprovalAsync(
            owner,
            Item("MESSAGE_REPLY"),
            CancellationToken.None
        );
        Assert.Equal(
            2,
            (await rig.Offers.ListAsync(Tenant, Relationship, CancellationToken.None)).Count
        );
    }

    [Theory]
    [InlineData("SPEND_PLAN", ApprovalActCodes.KindNotEnabled)]
    [InlineData("BOOKING_REQUEST", ApprovalActCodes.KindNotEnabled)]
    [InlineData("BOGUS_KIND", ApprovalActCodes.KindUnknown)]
    [InlineData("PREDICTION", ApprovalActCodes.KindNotApprovable)]
    [InlineData("HANDOVER", ApprovalActCodes.KindNotApprovable)]
    public async Task ADormantUnknownOrNonApprovableKindCreatesNoArtifact(string kind, string code)
    {
        var rig = new Rig();

        var refused = await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            rig.Approvals.RecordApprovalAsync(Owner(), Item(kind), CancellationToken.None)
        );

        Assert.Equal(code, refused.Code);
        Assert.Empty(rig.Artifacts.List(Tenant, Relationship));
        Assert.Empty(rig.Gateway.Attempts);
    }

    [Fact]
    public void TheApprovalClassTableHoldsTheEighteenClosedKindsAndNoKindIsEligibleForAStandingRule()
    {
        string[] closed =
        [
            "EVENT",
            "PLAN_NODE",
            "CONTENT",
            "PROFILE_LABEL",
            "FINDING",
            "DIGEST",
            "GOAL",
            "PREDICTION",
            "LESSON",
            "MESSAGE_REPLY",
            "MESSAGE_OUTBOUND",
            "OFFER",
            "CAMPAIGN_BRIEF",
            "SPEND_PLAN",
            "BOOKING_REQUEST",
            "HANDOVER",
            "LEAD_TRANSITION",
            "CONTACT_FACT",
        ];

        Assert.Equal(closed.Order(), ApprovalClasses.All.Select(item => item.Kind).Order());
        Assert.All(closed, kind => Assert.False(ApprovalClasses.StandingRuleEligible(kind)));
        foreach (var kind in new[] { "MESSAGE_OUTBOUND", "SPEND_PLAN", "BOOKING_REQUEST" })
            Assert.True(ApprovalClasses.NeverEligibleForStandingRule(kind));
        Assert.False(ApprovalClasses.NeverEligibleForStandingRule("CONTENT"));
        // A skill 2 calendar post (CONTENT) and a skill 11c rotation (a SPEND_PLAN successor) each need both owner acts.
        foreach (
            var kind in new[]
            {
                "CONTENT",
                "MESSAGE_REPLY",
                "MESSAGE_OUTBOUND",
                "SPEND_PLAN",
                "BOOKING_REQUEST",
            }
        )
            Assert.True(ApprovalClasses.NeedsBothOwnerActs(kind));
        Assert.True(ApprovalClasses.Find("SPEND_PLAN")!.Dormant);
        Assert.True(ApprovalClasses.Find("BOOKING_REQUEST")!.Dormant);
    }

    [Fact]
    public async Task ACalendarPostNeedsBothOwnerActsBeforeItCanExecute()
    {
        var rig = new Rig();
        var item = Item();
        var link = await rig.Approvals.RecordApprovalAsync(Owner(), item, CancellationToken.None);

        var afterApproval = rig.Decisions.Check(
            Tenant,
            Relationship,
            link.ArtifactId,
            link.ArtifactDigest
        );

        Assert.False(afterApproval.Executable);
        Assert.Equal("SCOPE_CONFIRMATION_MISSING", afterApproval.BlockedReason);
    }

    [Theory]
    [InlineData(PauseCause.StopRuleInApprovedArtifact, false)]
    [InlineData(PauseCause.KillSwitch, false)]
    [InlineData(PauseCause.EmergencyStop, false)]
    [InlineData(PauseCause.ApprovalExpiry, false)]
    [InlineData(PauseCause.Discretionary, true)]
    [InlineData(PauseCause.SkillBudgetChange, true)]
    [InlineData(PauseCause.SkillCreativeChange, true)]
    public void OnlyADiscretionaryPauseOrASkillBudgetOrCreativeChangeNeedsNewOwnerActs(
        PauseCause cause,
        bool needsNewApproval
    )
    {
        Assert.Equal(needsNewApproval, PauseRules.NeedsNewApproval(cause));
        Assert.Equal(
            needsNewApproval
                ? PauseOutcome.SuccessorWithNewOwnerActs
                : PauseOutcome.ExecutesApprovedArtifact,
            PauseRules.OutcomeOf(cause)
        );
    }

    [Fact]
    // covers M04-A07-03
    public async Task ASuccessorOfAnApprovedArtifactInheritsNeitherItsApprovalNorItsScope()
    {
        var rig = new Rig();
        var owner = Owner();
        var item = Item();
        var link = await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None);
        await rig.Approvals.ConfirmScopeAsync(owner, Target(item), CancellationToken.None);

        var successor = rig.Artifacts.Propose(
            Tenant,
            Relationship,
            new ArtifactProposal(
                "CONTENT",
                Json(new { text = "Changed by a skill" }),
                "A changed post",
                SupersedesArtifactId: link.ArtifactId
            )
        );
        var state = rig.Decisions.Check(
            Tenant,
            Relationship,
            successor.ArtifactId,
            successor.Digest
        );

        Assert.False(state.Executable);
        Assert.Equal("ARTIFACT_PROPOSED", state.BlockedReason);
        Assert.Null(state.Approval);
        Assert.Null(state.ScopeConfirmation);
    }

    [Fact]
    public async Task ACrossPostIsTwoItemsEachWithItsOwnArtifactDigestAccountAndTimeAndABatchRecordsOnePerItem()
    {
        var rig = new Rig();
        var owner = Owner();
        var facebook = Item(platform: "FACEBOOK", body: "Same words.");
        var instagram = Item(platform: "INSTAGRAM", body: "Same words.");
        var sameWordsNoPlatform = Item(platform: null, body: "Same words.");

        var links = new List<ApprovedArtifactLink>();
        foreach (var item in new[] { facebook, instagram, sameWordsNoPlatform })
            links.Add(await rig.Approvals.RecordApprovalAsync(owner, item, CancellationToken.None));
        await rig.Approvals.ConfirmScopeAsync(owner, Target(facebook), CancellationToken.None);
        await rig.Approvals.ConfirmScopeAsync(
            owner,
            Target(instagram, "INSTAGRAM", "ig-1", SlotDay.AddDays(1)),
            CancellationToken.None
        );

        Assert.Equal(3, links.Select(link => link.ArtifactId).Distinct().Count());
        Assert.Equal(3, links.Select(link => link.ArtifactDigest).Distinct().Count());
        var decisions = rig.Ledger.List(Tenant, Relationship, RealWorkKinds.Decision);
        var views = decisions
            .Select(record =>
                record.Payload.Deserialize<DecisionView>(
                    new JsonSerializerOptions(JsonSerializerDefaults.Web)
                )!
            )
            .ToArray();
        Assert.Equal(3, views.Count(view => view.Kind == DecisionKinds.Approval));
        Assert.Equal(2, views.Count(view => view.Kind == DecisionKinds.ScopeConfirmation));
        Assert.All(
            views.GroupBy(view => (view.Kind, view.ArtifactId)),
            group => Assert.Single(group)
        );
        Assert.Equal(
            "ig-1",
            views
                .Single(view =>
                    view.Kind == DecisionKinds.ScopeConfirmation
                    && view.ArtifactId == links[1].ArtifactId
                )
                .Scope!.AccountId
        );
    }

    // ───────────────────────── through the Agent Operation service (R023, R028, R032, R034) ─────────────────────────

    private static async Task<(
        Harness Harness,
        Rig Rig,
        AgentOperationService Operation
    )> ReadyAsync(bool expiry = false)
    {
        var harness = new Harness();
        var rig = new Rig(expiry, harness.Clock);
        await harness.ReadyAsync();
        return (harness, rig, rig.Operation(harness));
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

    private static Task<ItemView> ScheduledAsync(
        Harness harness,
        AgentOperationService operation,
        ItemView content,
        DateOnly? day = null
    ) =>
        operation.ScheduleAsync(
            harness.Caller,
            Guid.NewGuid(),
            content.ItemId,
            "FACEBOOK",
            day ?? SlotDay,
            null,
            CancellationToken.None
        );

    [Fact]
    public async Task WalkthroughProposalOwnerApprovalScopeConfirmationDispatchRefusedBeforeAndAllowedAfter()
    {
        var (harness, rig, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        Assert.True(content.IsApproved);
        var slot = await ScheduledAsync(harness, operation, content);
        await operation.SetPublishAuthorityAsync(harness.Caller, true, CancellationToken.None);

        var before = await harness.RefusedAsync(() =>
            operation.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );
        Assert.Equal(PublishGuardCodes.EvidenceRefused, before.Code);
        Assert.Empty(harness.Connections.Messages);

        var confirmed = await operation.ConfirmScopeAsync(
            harness.Caller,
            slot.ItemId,
            null,
            CancellationToken.None
        );
        Assert.True(confirmed.Steps!.Approved);
        Assert.Equal("page-1", confirmed.Steps.ConfirmedTo!.AccountId);
        var published = await operation.PublishAsync(
            harness.Caller,
            slot.ItemId,
            CancellationToken.None
        );

        Assert.Equal(OperationVocabulary.States.Published, published.State);
        Assert.Single(harness.Connections.Messages);
        Assert.Single(rig.Gateway.Calls("EMPLOYMENT_ACCEPT_ARTIFACT_VERSION"));
        Assert.Single(rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY"));
    }

    [Fact]
    public async Task ASlotThePlannerWritesIsNotPublishableUntilTheOwnerConfirmsItAndASystemActorCannotConfirm()
    {
        var (harness, rig, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        var slot = await ScheduledAsync(harness, operation, content);
        var system = new OperationCaller(Tenant, Relationship, Guid.Empty, "system", "system");
        var agent = new OperationCaller(Tenant, Relationship, Guid.NewGuid(), "agent", "agent");

        var bySystem = await harness.RefusedAsync(() =>
            operation.ConfirmScopeAsync(system, slot.ItemId, null, CancellationToken.None)
        );
        var byAgent = await harness.RefusedAsync(() =>
            operation.ConfirmScopeAsync(agent, slot.ItemId, null, CancellationToken.None)
        );

        Assert.Equal(AgentOperationCodes.ActNotPermitted, bySystem.Code);
        Assert.Equal(AgentOperationCodes.ActNotPermitted, byAgent.Code);
        Assert.Empty(rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY"));
        Assert.Equal(
            "SCOPE_CONFIRMATION_MISSING",
            rig.Decisions.Check(
                Tenant,
                Relationship,
                (
                    await rig.Links.FindAsync(
                        Tenant,
                        Relationship,
                        content.ItemId,
                        content.ApprovedVersionNo,
                        CancellationToken.None
                    )
                )!.ArtifactId,
                (
                    await rig.Links.FindAsync(
                        Tenant,
                        Relationship,
                        content.ItemId,
                        content.ApprovedVersionNo,
                        CancellationToken.None
                    )
                )!.ArtifactDigest
            ).BlockedReason
        );
    }

    [Fact]
    public async Task ABatchFromTheDigestRecordsOneScopeConfirmationPerSlotAndARefusedSlotDoesNotStopTheOthers()
    {
        var (harness, rig, operation) = await ReadyAsync();
        var first = await ScheduledAsync(
            harness,
            operation,
            await ApprovedAsync(harness, operation, "c1")
        );
        var second = await ScheduledAsync(
            harness,
            operation,
            await ApprovedAsync(harness, operation, "c2"),
            SlotDay.AddDays(1)
        );
        var unknown = Guid.NewGuid();

        var outcome = await operation.ConfirmScopeBatchAsync(
            harness.Caller,
            [first.ItemId, unknown, second.ItemId, first.ItemId],
            null,
            CancellationToken.None
        );

        Assert.Equal(2, outcome.Confirmed.Count);
        Assert.Equal(unknown.ToString("N"), Assert.Single(outcome.Refused).ProposalKey);
        var scopes = rig.Gateway.Calls("EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY").ToArray();
        Assert.Equal(2, scopes.Length);
        Assert.Equal(
            2,
            scopes
                .Select(call => call.Parameters.GetProperty("artifactId").GetGuid())
                .Distinct()
                .Count()
        );
    }

    [Fact]
    public async Task ACardCarriesTwoLabelledStepsApprovedAndConfirmedToPublishAndOnlyTheSecondWaitsForTheScopeAct()
    {
        var (harness, _, operation) = await ReadyAsync();
        var content = await ApprovedAsync(harness, operation, "c1");
        var slot = await ScheduledAsync(harness, operation, content);

        var before = (
            await operation.ListAsync(harness.Caller, "CONTENT", CancellationToken.None)
        ).Single();
        await operation.ConfirmScopeAsync(
            harness.Caller,
            slot.ItemId,
            null,
            CancellationToken.None
        );
        var after = (
            await operation.ListAsync(harness.Caller, "CONTENT", CancellationToken.None)
        ).Single();

        Assert.True(before.Steps!.Approved);
        Assert.Null(before.Steps.ConfirmedTo);
        Assert.True(after.Steps!.Approved);
        Assert.Equal(
            new ScopeBinding("FACEBOOK", "page-1", SlotDay, SlotDay),
            after.Steps.ConfirmedTo
        );
    }

    [Fact]
    public async Task ACeFailureLeavesTheItemUnapprovedAndARetryReusesTheSameArtifactAndCommandIds()
    {
        var (harness, rig, operation) = await ReadyAsync();
        var proposed = await harness.ProposeOneAsync(Harness.Content("c1"));
        rig.Gateway.Fail = new InvalidOperationException("the engine is down");

        var failed = await harness.RefusedAsync(() =>
            operation.ApproveAsync(
                harness.Caller,
                proposed.ItemId,
                proposed.VersionNo,
                null,
                CancellationToken.None
            )
        );

        Assert.Equal(AgentOperationCodes.ApprovalBeingRecorded, failed.Code);
        var stillProposed = (
            await harness.Service.ListAsync(harness.Caller, "CONTENT", CancellationToken.None)
        ).Single();
        Assert.False(stillProposed.IsApproved);
        Assert.Equal(proposed.VersionNo, stillProposed.VersionNo);
        Assert.Equal(
            ArtifactStatus.Proposed,
            Assert.Single(rig.Artifacts.List(Tenant, Relationship)).Status
        );
        rig.Gateway.Fail = null;

        var approved = await operation.ApproveAsync(
            harness.Caller,
            proposed.ItemId,
            proposed.VersionNo,
            null,
            CancellationToken.None
        );
        var replay = await operation.ApproveAsync(
            harness.Caller,
            approved.ItemId,
            approved.VersionNo,
            null,
            CancellationToken.None
        );

        Assert.True(approved.IsApproved);
        Assert.Equal(approved.ApprovedVersionNo, replay.ApprovedVersionNo);
        Assert.Single(rig.Artifacts.List(Tenant, Relationship));
        var attempts = rig.Gateway.Calls("EMPLOYMENT_ACCEPT_ARTIFACT_VERSION").ToArray();
        Assert.Equal(2, attempts.Length);
        Assert.Equal(attempts[0].CorrelationId, attempts[1].CorrelationId);
        Assert.NotNull(
            await rig.Links.FindAsync(
                Tenant,
                Relationship,
                approved.ItemId,
                approved.ApprovedVersionNo,
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task AnItemApprovedWithoutTheArtifactLinkIsNotSchedulableAndOnlyTheOwnerOrDelegateApproves()
    {
        var (harness, rig, operation) = await ReadyAsync();
        var unlinked = await harness.ApprovedContentAsync("old");
        var refused = await harness.RefusedAsync(() =>
            ScheduledAsync(harness, operation, unlinked)
        );
        var proposed = await harness.ProposeOneAsync(Harness.Content("c2"));
        var steward = new OperationCaller(
            Tenant,
            Relationship,
            Guid.NewGuid(),
            "steward",
            WorkbenchAudiences.Steward
        );

        var byAgent = await harness.RefusedAsync(() =>
            operation.ApproveAsync(
                steward,
                proposed.ItemId,
                proposed.VersionNo,
                null,
                CancellationToken.None
            )
        );

        Assert.Equal(AgentOperationCodes.NotApproved, refused.Code);
        Assert.Equal(AgentOperationCodes.ActNotPermitted, byAgent.Code);
        Assert.False(
            (await harness.Service.ListAsync(harness.Caller, "CONTENT", CancellationToken.None))
                .Single(item => item.ItemId == proposed.ItemId)
                .IsApproved
        );
        Assert.Empty(rig.Gateway.Calls("EMPLOYMENT_ACCEPT_ARTIFACT_VERSION"));
    }

    [Fact]
    public async Task EditingAnApprovedItemMakesANewVersionDigestAndNoInheritedApprovalAndUndoNeverReappliesIt()
    {
        var (harness, rig, operation) = await ReadyAsync();
        var approved = await ApprovedAsync(harness, operation, "c1");
        var slot = await ScheduledAsync(harness, operation, approved);
        await operation.SetPublishAuthorityAsync(harness.Caller, true, CancellationToken.None);
        var firstLink = (
            await rig.Links.FindAsync(
                Tenant,
                Relationship,
                approved.ItemId,
                approved.ApprovedVersionNo,
                CancellationToken.None
            )
        )!;

        var edited = await operation.EditAsync(
            harness.Caller,
            approved.ItemId,
            new EditItemRequest(null, "A different sentence.", null, null, approved.VersionNo),
            null,
            CancellationToken.None
        );
        var oldVersionPublish = await harness.RefusedAsync(() =>
            operation.PublishAsync(harness.Caller, slot.ItemId, CancellationToken.None)
        );
        var reApproved = await operation.ApproveAsync(
            harness.Caller,
            edited.ItemId,
            edited.VersionNo,
            null,
            CancellationToken.None
        );
        var secondLink = (
            await rig.Links.FindAsync(
                Tenant,
                Relationship,
                reApproved.ItemId,
                reApproved.ApprovedVersionNo,
                CancellationToken.None
            )
        )!;
        var secondState = rig.Decisions.Check(
            Tenant,
            Relationship,
            secondLink.ArtifactId,
            secondLink.ArtifactDigest
        );

        Assert.False(edited.IsApproved);
        Assert.Equal(AgentOperationCodes.NotApproved, oldVersionPublish.Code);
        Assert.Empty(harness.Connections.Messages);
        Assert.NotEqual(firstLink.ArtifactDigest, secondLink.ArtifactDigest);
        Assert.NotEqual(firstLink.ArtifactId, secondLink.ArtifactId);
        Assert.Null(secondState.ScopeConfirmation);

        var undone = await operation.UndoAsync(
            harness.Caller,
            reApproved.ItemId,
            CancellationToken.None
        );
        Assert.False(undone.IsApproved);
        var again = await operation.ApproveAsync(
            harness.Caller,
            undone.ItemId,
            undone.VersionNo,
            null,
            CancellationToken.None
        );
        var thirdLink = (
            await rig.Links.FindAsync(
                Tenant,
                Relationship,
                again.ItemId,
                again.ApprovedVersionNo,
                CancellationToken.None
            )
        )!;
        // Undo restores the edited words but not the approval; the owner approves them again as a new version.
        Assert.Equal(secondLink.ArtifactId, thirdLink.ArtifactId);
        Assert.NotEqual(reApproved.ApprovedVersionNo, again.ApprovedVersionNo);
    }

    [Fact]
    public async Task AMovedSlotOrAReconnectedAccountNeedsAFreshOwnerActAndAnExpiredApprovalReturnsTheItemToNeedsApproval()
    {
        var (harness, rig, operation) = await ReadyAsync(expiry: true);
        var content = await ApprovedAsync(harness, operation, "c1");
        var slot = await ScheduledAsync(harness, operation, content);
        await operation.ConfirmScopeAsync(
            harness.Caller,
            slot.ItemId,
            null,
            CancellationToken.None
        );
        async Task Require(string account) =>
            await operation.RequireScopeTargetAsync(
                harness.Caller,
                (
                    await harness.Store.GetAsync(
                        Tenant,
                        Relationship,
                        slot.ItemId,
                        CancellationToken.None
                    )
                )!,
                (
                    await harness.Store.GetAsync(
                        Tenant,
                        Relationship,
                        content.ItemId,
                        CancellationToken.None
                    )
                )!,
                account,
                CancellationToken.None
            );

        await Require("page-1");
        var otherAccount = await harness.RefusedAsync(() => Require("page-2"));
        await operation.MoveAsync(
            harness.Caller,
            slot.ItemId,
            SlotDay.AddDays(4),
            null,
            null,
            CancellationToken.None
        );
        var moved = await harness.RefusedAsync(() => Require("page-1"));
        await operation.ConfirmScopeAsync(
            harness.Caller,
            slot.ItemId,
            null,
            CancellationToken.None
        );
        await Require("page-1");
        rig.Versions.Value = 8;
        var stale = await harness.RefusedAsync(() => Require("page-1"));
        rig.Versions.Value = 7;
        await NowAfterAsync(rig, TimeSpan.FromHours(25));
        var expired = await harness.RefusedAsync(() => Require("page-1"));

        Assert.Equal(AgentOperationCodes.ScopeTargetChanged, otherAccount.Code);
        Assert.Equal(AgentOperationCodes.ScopeTargetChanged, moved.Code);
        Assert.Equal("SCOPE_CONFIRMATION_STALE", stale.Code);
        Assert.Equal(AgentOperationCodes.NotApproved, expired.Code);
        var item = (
            await harness.Service.ListAsync(harness.Caller, "CONTENT", CancellationToken.None)
        ).Single();
        Assert.False(item.IsApproved);
        Assert.Equal(OperationVocabulary.States.Proposed, item.State);
    }

    [Fact]
    public async Task AnApprovalOlderThanItsWindowIsNotSchedulableAndGoesBackToNeedsApprovalExactlyAtTheWindowItStillStands()
    {
        var (harness, rig, operation) = await ReadyAsync(expiry: true);
        var content = await ApprovedAsync(harness, operation, "c1");

        await NowAfterAsync(rig, TimeSpan.FromHours(24));
        var onTheEdge = await ScheduledAsync(harness, operation, content, SlotDay.AddDays(3));
        await NowAfterAsync(rig, TimeSpan.FromSeconds(1));
        var late = await harness.RefusedAsync(() =>
            ScheduledAsync(harness, operation, content, SlotDay.AddDays(4))
        );

        Assert.Equal(OperationVocabulary.States.Scheduled, onTheEdge.State);
        Assert.Equal(AgentOperationCodes.NotApproved, late.Code);
        var item = (
            await harness.Service.ListAsync(harness.Caller, "CONTENT", CancellationToken.None)
        ).Single();
        Assert.False(item.IsApproved);
    }
}
