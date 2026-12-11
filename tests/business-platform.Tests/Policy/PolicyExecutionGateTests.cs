// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §2, §4.4, §9, §10 GI-R011, GI-R014, GI-R021 (WC216-R002, WC216-R023, WC216-R026)
// Constitutional basis: C-001, C-005, C-023, C-049, C-059, C-063

using Waooaw.BusinessPlatform.Services.Policy;
using Xunit;
using static Waooaw.BusinessPlatform.Tests.Policy.Wc216P2Kit;
using RealWork = Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Tests.Policy;

public sealed class PolicyExecutionGateTests
{
    private static readonly Guid Item = Guid.Parse("dddddddd-dddd-dddd-dddd-dddddddddddd");

    private sealed class FakeEngine(bool allowed, string? reason = null, bool throws = false)
        : RealWork.IPublishEvidenceGuard
    {
        public int Calls { get; private set; }

        public bool Enabled => true;

        public Task<RealWork.PublishGuardVerdict> VerifyAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid itemId,
            int approvedVersionNo,
            long? decisionSpaceVersion,
            CancellationToken ct
        )
        {
            Calls++;
            return throws
                ? throw new InvalidOperationException("engine down")
                : Task.FromResult(new RealWork.PublishGuardVerdict(allowed, reason));
        }
    }

    private sealed class FakePolicy(bool enabled, Func<PolicyCheckResult> recheck)
        : IPolicyCheckService
    {
        public bool Enabled => enabled;

        public int Rechecks { get; private set; }

        public Task<PolicyCheckResult> CheckAsync(
            PolicyCheckRequest request,
            CancellationToken ct
        ) => throw new InvalidOperationException("the gate never runs a first check");

        public Task<PolicyCheckResult> RecheckAsync(
            PolicyCheckRequest request,
            CancellationToken ct
        )
        {
            Rechecks++;
            return Task.FromResult(recheck());
        }
    }

    private static PolicyCheckResult Result(PolicyVerdict verdict, bool unavailable = false) =>
        new(
            verdict,
            "v1",
            Digest,
            [
                unavailable
                    ? new PolicyFinding(
                        "consent.optin",
                        "unavailable",
                        null,
                        null,
                        PolicyCodes.ServiceUnavailable
                    )
                    : new PolicyFinding(
                        "consent.optin",
                        verdict == PolicyVerdict.Allow ? "pass" : "fail",
                        null,
                        null,
                        null
                    ),
            ],
            [],
            [],
            null,
            "stored"
        );

    private static Task<ExecutionGateVerdict> Verify(PolicyExecutionGate gate) =>
        gate.VerifyAsync(Request(), Item, 1, null, default);

    [Fact]
    public async Task APolicyAllowThenAConstitutionalEngineDenyStopsTheAction()
    {
        var policy = new FakePolicy(true, () => Result(PolicyVerdict.Allow));
        var engine = new FakeEngine(false, "EVIDENCE_NOT_FOUND");

        var verdict = await Verify(new PolicyExecutionGate(policy, engine));

        Assert.False(verdict.Allowed);
        Assert.Equal("EVIDENCE_NOT_FOUND", verdict.Reason);
        Assert.Equal(PolicyVerdict.Allow, verdict.Policy);
        Assert.False(verdict.ConstitutionalAllowed);
        Assert.Equal(1, policy.Rechecks);
    }

    [Fact]
    public async Task AConstitutionalEngineAllowAfterAPolicyBlockStillBlocksAndTheEngineIsStillConsulted()
    {
        var policy = new FakePolicy(true, () => Result(PolicyVerdict.Block));
        var engine = new FakeEngine(true);

        var verdict = await Verify(new PolicyExecutionGate(policy, engine));

        Assert.False(verdict.Allowed);
        Assert.Equal(PolicyCodes.PolicyBlock, verdict.Reason);
        Assert.True(verdict.ConstitutionalAllowed);
        Assert.Equal(1, engine.Calls);
    }

    [Fact]
    public async Task AnAllowWithChangesAtExecutionTimeIsNeverExecuted()
    {
        var policy = new FakePolicy(true, () => Result(PolicyVerdict.AllowWithChanges));
        var engine = new FakeEngine(true);

        var verdict = await Verify(new PolicyExecutionGate(policy, engine));

        Assert.False(verdict.Allowed);
        Assert.Equal(PolicyCodes.PolicyAllowWithChangesNotExecutable, verdict.Reason);
        Assert.Equal(PolicyVerdict.AllowWithChanges, verdict.Policy);
        Assert.Equal(1, engine.Calls);
    }

    [Fact]
    public async Task AnOwnerHoldAndASystemHoldAreNotExecutedAndAreToldApart()
    {
        var owner = await Verify(
            new PolicyExecutionGate(
                new FakePolicy(true, () => Result(PolicyVerdict.HoldForOwner)),
                new FakeEngine(true)
            )
        );
        var system = await Verify(
            new PolicyExecutionGate(
                new FakePolicy(true, () => Result(PolicyVerdict.HoldForOwner, unavailable: true)),
                new FakeEngine(true)
            )
        );

        Assert.False(owner.Allowed);
        Assert.Equal(PolicyCodes.PolicyHoldForOwner, owner.Reason);
        Assert.False(system.Allowed);
        Assert.Equal(PolicyCodes.PolicyHoldSystem, system.Reason);
    }

    [Fact]
    public async Task OnlyAPolicyAllowTogetherWithAnEngineAllowExecutes()
    {
        var verdict = await Verify(
            new PolicyExecutionGate(
                new FakePolicy(true, () => Result(PolicyVerdict.Allow)),
                new FakeEngine(true)
            )
        );

        Assert.True(verdict.Allowed);
        Assert.Null(verdict.Reason);
        Assert.True(verdict.ConstitutionalAllowed);
        Assert.NotNull(verdict.Recheck);
    }

    [Fact]
    public async Task APolicyThatCannotAnswerOrNeverCheckedTheDigestIsAHoldAndAnEngineThatIsDownIsARefusal()
    {
        var throwing = new FakePolicy(true, () => throw new InvalidOperationException("down"));
        var missing = new FakePolicy(true, () => throw new PolicyArtifactNotFoundException());

        var down = await Verify(new PolicyExecutionGate(throwing, new FakeEngine(true)));
        var unchecked_ = await Verify(new PolicyExecutionGate(missing, new FakeEngine(true)));
        var engineDown = await Verify(
            new PolicyExecutionGate(
                new FakePolicy(true, () => Result(PolicyVerdict.Allow)),
                new FakeEngine(true, throws: true)
            )
        );

        Assert.Equal(PolicyCodes.PolicyHoldSystem, down.Reason);
        Assert.Equal(PolicyCodes.PolicyVerdictMissing, unchecked_.Reason);
        Assert.False(down.Allowed || unchecked_.Allowed);
        Assert.False(engineDown.Allowed);
        Assert.Equal(RealWork.PublishGuardReasons.EngineUnavailable, engineDown.Reason);
    }

    [Fact]
    public async Task WithThePolicySwitchOffTheEngineAnswersAloneAsItDoesToday()
    {
        var policy = new FakePolicy(false, () => Result(PolicyVerdict.Block));

        var allowed = await Verify(new PolicyExecutionGate(policy, new FakeEngine(true)));
        var denied = await Verify(
            new PolicyExecutionGate(policy, new FakeEngine(false, "NOT_EXECUTABLE"))
        );

        Assert.True(allowed.Allowed);
        Assert.Equal(0, policy.Rechecks);
        Assert.False(denied.Allowed);
        Assert.Equal("NOT_EXECUTABLE", denied.Reason);
    }
}
