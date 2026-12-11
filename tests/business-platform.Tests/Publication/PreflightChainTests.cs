// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R001, WC217-R002, WC217-R012, WC217-R017, WC217-R018, WC217-R024
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Publication;

public sealed class PreflightChainTests
{
    private sealed class ScriptedCheck(int position, PreflightResult result, List<int> ran)
        : IPreflightCheck
    {
        public int Position => position;

        public Task<PreflightResult> RunAsync(
            ExecutorRequest request,
            PreflightScratch scratch,
            CancellationToken ct
        )
        {
            ran.Add(position);
            if (position == 1 && result.Passed)
                scratch.DecisionRef = PublicationKit.Decision;
            return Task.FromResult(result);
        }
    }

    private static PreflightChain Scripted(int failAt, List<int> ran) =>
        new(
            Enumerable
                .Range(1, 7)
                .Select(position =>
                    (IPreflightCheck)
                        new ScriptedCheck(
                            position,
                            position == failAt
                                ? PreflightResult.Refuse($"code-{position}")
                                : PreflightResult.Pass,
                            ran
                        )
                )
                // The chain orders by position, so the order they arrive in does not matter.
                .Reverse()
        );

    [Theory]
    [InlineData(1)]
    [InlineData(2)]
    [InlineData(3)]
    [InlineData(4)]
    [InlineData(5)]
    [InlineData(6)]
    [InlineData(7)]
    public async Task TheSevenChecksRunInOrderAndTheFirstFailureStopsTheActionWithItsCode(
        int failAt
    )
    {
        var ran = new List<int>();

        var outcome = await Scripted(failAt, ran)
            .RunWithClearanceAsync(PublicationKit.Request(), default);

        Assert.False(outcome.Result.Passed);
        Assert.Equal($"code-{failAt}", outcome.Result.Code);
        Assert.Null(outcome.Clearance);
        Assert.Equal(Enumerable.Range(1, failAt), ran);
    }

    [Fact]
    public async Task WhenAllSevenPassTheClearanceCarriesTheEngineReferenceAndTheOperation()
    {
        var ran = new List<int>();

        var outcome = await Scripted(0, ran)
            .RunWithClearanceAsync(PublicationKit.Request(), default);

        Assert.True(outcome.Result.Passed);
        Assert.Equal(Enumerable.Range(1, 7), ran);
        Assert.Equal(
            new ExecutorClearance(PublicationKit.Decision, ExecutorOperations.InstagramPostContent),
            outcome.Clearance
        );
    }

    [Fact]
    public void TheChainDoesNotBuildWithoutAllSevenChecksOnce()
    {
        var ran = new List<int>();
        var six = Enumerable
            .Range(1, 6)
            .Select(position =>
                (IPreflightCheck)new ScriptedCheck(position, PreflightResult.Pass, ran)
            );
        var doubled = Enumerable
            .Range(1, 7)
            .Append(7)
            .Select(position =>
                (IPreflightCheck)new ScriptedCheck(position, PreflightResult.Pass, ran)
            );

        Assert.Throws<ArgumentException>(() => new PreflightChain(six));
        Assert.Throws<ArgumentException>(() => new PreflightChain(doubled));
    }

    [Fact]
    public void TheRealChecksSitInTheOrderOfPackGSection3()
    {
        var rig = new PublicationRig();
        var families = new FamilyPreflights([]);

        IPreflightCheck[] checks =
        [
            new ApprovalEvidenceCheck(rig.Approvals, rig.Guard),
            new PolicyVerdictCheck(rig.Policy),
            new CostReservationCheck(rig.Cost),
            new ConnectionReadinessCheck(families),
            new TargetAndAuthorityCheck(families, rig.Authority),
            new StopCheck(rig.Stop),
            new IdempotencyCheck(rig.Store),
        ];

        Assert.Equal(Enumerable.Range(1, 7), checks.Select(check => check.Position));
    }

    [Fact]
    public async Task EveryFamilyPartRunsThroughTheChainInTheOrderGuardPolicyCostConnectionSandboxScopeAuthorityStop()
    {
        var rig = new PublicationRig();

        var outcome = await rig.Chain.RunWithClearanceAsync(PublicationKit.Request(), default);

        Assert.True(outcome.Result.Passed);
        Assert.Equal(
            ["guard", "policy", "cost", "connection", "sandbox", "scope", "authority", "stop"],
            rig.Log
        );
    }

    [Fact]
    public async Task TheFirstRefusalStopsEveryLaterCheck()
    {
        var rig = new PublicationRig();
        rig.Policy.Result = PreflightResult.Refuse(PublicationCodes.PolicyBlocked);

        var result = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal(PublicationCodes.PolicyBlocked, result.Code);
        Assert.Equal(["guard", "policy"], rig.Log);
    }

    [Theory]
    [InlineData("instagram.delete_content")]
    [InlineData("email.broadcast")] // WC-219 (WC219-R023) admits email.send; a name beside it stays unlisted
    [InlineData("meta.ads.boost.delete")]
    [InlineData("made.up")]
    [InlineData("")]
    public async Task AMissingOrUnlistedOperationIsRefusedBeforeTheEngineIsAsked(string operation)
    {
        var rig = new PublicationRig();

        var result = await rig.Chain.RunAsync(
            PublicationKit.Request(operation: operation),
            default
        );

        Assert.Equal(PublicationCodes.OperationNotAdmitted, result.Code);
        Assert.Empty(rig.Guard.Operations);
    }

    [Fact]
    public async Task PreflightOneAsksTheEngineWithTheClosedOperationBeforeAnythingElseRuns()
    {
        var rig = new PublicationRig();

        await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal([ExecutorOperations.InstagramPostContent], rig.Guard.Operations);
        Assert.Equal("guard", rig.Log[0]);
    }

    [Theory]
    [InlineData("SCOPE_CONFIRMATION_MISSING")]
    [InlineData("SCOPE_CONFIRMATION_STALE")]
    [InlineData("APPROVAL_EXPIRED")]
    public async Task AMissingOrStaleScopeConfirmationRefusesPublicationWithItsCode(string reason)
    {
        var rig = new PublicationRig();
        rig.Guard.Verdict = new PublishGuardVerdict(false, reason);

        var result = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal(reason, result.Code);
        Assert.Equal(["guard"], rig.Log);
    }

    [Fact]
    public async Task AnEngineReasonThatIsFreeTextIsNeverShownAsACode()
    {
        var rig = new PublicationRig();
        rig.Guard.Verdict = new PublishGuardVerdict(false, "The artifact is not locked.");

        var result = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal(PublishGuardCodes.EvidenceRefused, result.Code);
    }

    [Fact]
    public async Task AnAllowedStepWithoutAnEngineReferenceDoesNotPass()
    {
        var rig = new PublicationRig();
        rig.Guard.Verdict = new PublishGuardVerdict(true, null);

        var result = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.False(result.Passed);
    }

    [Fact]
    public async Task WithTheGuardOffNothingVerifiesTheEvidenceSoPublicationIsRefused()
    {
        var rig = new PublicationRig();
        rig.Guard.Enabled = false;

        var result = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal(MetaPublishCodes.EvidenceVerificationRequired, result.Code);
        Assert.Empty(rig.Guard.Operations);
    }

    [Fact]
    public async Task AnApprovedItemEditedAfterApprovalIsRefusedAsNotApprovedOrDigestMismatch()
    {
        var rig = new PublicationRig();

        rig.Approvals.Facts = new PublicationApprovalFacts(
            false,
            1,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );
        var edited = await rig.Chain.RunAsync(PublicationKit.Request(), default);
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            2,
            PublicationKit.Artifact,
            PublicationKit.Digest
        );
        var newerVersion = await rig.Chain.RunAsync(PublicationKit.Request(), default);
        rig.Approvals.Facts = new PublicationApprovalFacts(
            true,
            1,
            PublicationKit.Artifact,
            new string('c', 64)
        );
        var otherDigest = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal(PublicationCodes.NotApproved, edited.Code);
        Assert.Equal(PublicationCodes.NotApproved, newerVersion.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, otherDigest.Code);
        Assert.Empty(rig.Guard.Operations);
    }

    [Fact]
    public async Task AChangedConnectedAccountOrASlotOutsideTheWindowIsRefusedAsScopeTargetChanged()
    {
        var rig = new PublicationRig();
        rig.Scope.Result = PreflightResult.Refuse(PublicationCodes.ScopeTargetChanged);

        var result = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal(PublicationCodes.ScopeTargetChanged, result.Code);
        Assert.DoesNotContain("authority", rig.Log);
    }

    [Fact]
    public async Task PublishAuthorityIsReadAgainAtEveryDispatch()
    {
        var rig = new PublicationRig();
        rig.Authority.Granted = false;

        var refused = await rig.Chain.RunAsync(PublicationKit.Request(), default);
        rig.Authority.Granted = true;
        var allowed = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal(PublicationCodes.PublishAuthorityMissing, refused.Code);
        Assert.True(allowed.Passed);
        Assert.Equal(2, rig.Authority.Reads);
    }

    [Theory]
    [InlineData(MetaReadinessStates.NeedsRepair, PublicationCodes.NeedsRepair)]
    [InlineData(MetaReadinessStates.ScopeMissing, PublicationCodes.ScopeMissing)]
    [InlineData(MetaReadinessStates.NeedsConnection, PublicationCodes.NeedsConnection)]
    public async Task AConnectionThatIsNotReadyIsRefusedWithItsCodeBeforeTheSandboxIsAsked(
        string readiness,
        string code
    )
    {
        var rig = new PublicationRig();
        rig.Meta.Readiness = readiness;

        var result = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal(code, result.Code);
        Assert.DoesNotContain("sandbox", rig.Log);
    }

    [Fact]
    public async Task TheSandboxGuardIsAskedBeforeTheScopeTargetAndAnAccountOutsideTheListIsRefused()
    {
        var rig = new PublicationRig();
        rig.SandboxSettings.AccountIds = ["another-page"];

        var result = await rig.Chain.RunAsync(PublicationKit.Request(), default);

        Assert.Equal(PublicationCodes.SandboxOnly, result.Code);
        Assert.Equal("sandbox", rig.Log[^1]);
    }

    [Fact]
    public async Task AKillSwitchAnEmergencyStopOrAnUnreadableSwitchEachStopPublication()
    {
        var rig = new PublicationRig();
        var request = PublicationKit.Request();

        rig.Stop.State = new PublicationStopState(true, false, false);
        var held = await rig.Chain.RunAsync(request, default);
        rig.Stop.State = new PublicationStopState(false, true, false);
        var unknown = await rig.Chain.RunAsync(request, default);
        rig.Stop.State = new PublicationStopState(false, false, true);
        var stopped = await rig.Chain.RunAsync(request, default);
        rig.Stop.State = PublicationStopState.Clear;
        rig.Stop.Throws = true;
        var unreadable = await rig.Chain.RunAsync(request, default);

        Assert.Equal(PublicationCodes.KillSwitch, held.Code);
        Assert.Equal(PublicationCodes.KillSwitchUnknown, unknown.Code);
        Assert.Equal(PublicationCodes.Stopped, stopped.Code);
        Assert.Equal(PublicationCodes.KillSwitchUnknown, unreadable.Code);
    }

    [Fact]
    public async Task TheSameKeyWithAnotherRequestHashIsAConflictAtCheckSeven()
    {
        var rig = new PublicationRig();
        await rig.Store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            "slot-key-0001",
            "earlier-digest",
            default
        );

        var result = await rig.Chain.RunAsync(
            PublicationKit.Request(requestDigest: "later-digest"),
            default
        );

        Assert.Equal(PublicationCodes.IdempotencyConflict, result.Code);
    }
}
