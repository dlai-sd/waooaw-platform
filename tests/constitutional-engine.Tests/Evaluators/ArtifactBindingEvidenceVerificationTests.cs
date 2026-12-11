// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Behaviour authorized, CE-2 (WC215-R006 to WC215-R012)
// Constitutional basis: C-005, C-023, C-027, C-059, C-063

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.ConstitutionalEngine.Data;
using Waooaw.ConstitutionalEngine.Data.Entities;
using Waooaw.ConstitutionalEngine.Evaluators;
using Xunit;

namespace Waooaw.ConstitutionalEngine.Tests.Evaluators;

/// <summary>A clock the test moves by hand.</summary>
public sealed class ManualTimeProvider(DateTimeOffset now) : TimeProvider
{
    public override DateTimeOffset GetUtcNow() => now;
}

/// <summary>CE-2: an execute step is allowed only when both evidence records are genuine, bound and fresh.</summary>
public sealed class ArtifactBindingEvidenceVerificationTests
{
    private const string ApprovalType = "EMPLOYMENT_ACCEPT_ARTIFACT_VERSION";
    private const string ScopeType = "EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY";
    private static readonly string Digest = new('a', 64);
    private static readonly DateTimeOffset Now = new(2026, 12, 11, 12, 0, 0, TimeSpan.Zero);

    private sealed class Factory(DbContextOptions<ConstitutionalDbContext> options)
        : IDbContextFactory<ConstitutionalDbContext>
    {
        public ConstitutionalDbContext CreateDbContext() => new(options);
    }

    private sealed class ThrowingLookup : IEvidenceLookup
    {
        public Task<EvidenceRecord?> FindAsync(
            Guid tenantId,
            Guid evidenceId,
            CancellationToken ct
        ) => throw new InvalidOperationException("The ledger is unreachable.");
    }

    private sealed class CancellationAwareLookup : IEvidenceLookup
    {
        public async Task<EvidenceRecord?> FindAsync(
            Guid tenantId,
            Guid evidenceId,
            CancellationToken ct
        )
        {
            await Task.Delay(Timeout.Infinite, ct);
            return null;
        }
    }

    private sealed class Rig
    {
        private readonly Factory _factory;

        public Rig(double approvalAgeHours = 1, double scopeAgeHours = 1)
        {
            _factory = new Factory(
                new DbContextOptionsBuilder<ConstitutionalDbContext>()
                    .UseInMemoryDatabase(Guid.NewGuid().ToString())
                    .Options
            );
            ApprovalId = Add(ApprovalType, EvidenceRecordState.Approved, approvalAgeHours);
            ScopeId = Add(ScopeType, EvidenceRecordState.Approved, scopeAgeHours);
        }

        public Guid Tenant { get; } = Guid.NewGuid();
        public Guid Contract { get; } = Guid.NewGuid();
        public Guid Artifact { get; } = Guid.NewGuid();
        public Guid ApprovalId { get; }
        public Guid ScopeId { get; }

        public Guid Add(
            string actionType,
            EvidenceRecordState state,
            double ageHours = 1,
            Guid? tenant = null,
            Guid? contract = null,
            Guid? artifact = null,
            string? digest = null,
            int decisionSpaceVersion = 1,
            string? rawContent = null
        )
        {
            using var db = _factory.CreateDbContext();
            var id = Guid.NewGuid();
            db.Set<EvidenceRecord>()
                .Add(
                    new EvidenceRecord
                    {
                        Id = id,
                        TenantId = tenant ?? Tenant,
                        ContractId = contract ?? Contract,
                        ProfessionalId = Guid.NewGuid(),
                        ActionInstanceId = Guid.NewGuid(),
                        ActionType = actionType,
                        State = state,
                        // The JSON the Business Platform sends for a decision (RealWorkDecisionService).
                        ProposedContent =
                            rawContent
                            ?? JsonSerializer.Serialize(
                                new
                                {
                                    relationshipId = contract ?? Contract,
                                    artifactId = artifact ?? Artifact,
                                    artifactDigest = digest ?? Digest,
                                    actorId = Guid.NewGuid(),
                                }
                            ),
                        DecisionSpaceVersion = decisionSpaceVersion,
                        ConstitutionalBasis = "C-023",
                        CreatedAt = Now - TimeSpan.FromHours(ageHours),
                    }
                );
            db.SaveChanges();
            return id;
        }

        public ArtifactBindingEvaluator Evaluator(IEvidenceLookup? lookup = null) =>
            new(
                Options.Create(new ArtifactBindingOptions { VerifyEvidence = true }),
                new ManualTimeProvider(Now),
                lookup ?? new EfEvidenceLookup(_factory)
            );

        public Task<EvaluationResult> Execute(
            Guid? approval = null,
            Guid? scope = null,
            object? windowHours = null,
            bool omitWindow = false,
            string? digest = null,
            Guid? artifact = null,
            int decisionSpaceVersion = 1,
            Guid? tenant = null,
            IEvidenceLookup? lookup = null,
            CancellationToken cancellationToken = default
        )
        {
            var step = new Dictionary<string, object?>
            {
                ["artifactId"] = artifact ?? Artifact,
                ["artifactDigest"] = digest ?? Digest,
                ["artifactStatus"] = "LOCKED",
                ["approvalEvidenceId"] = approval ?? ApprovalId,
                ["scopeEvidenceId"] = scope ?? ScopeId,
            };
            if (!omitWindow)
                step["approvalWindowHours"] = windowHours ?? 24;
            return Evaluator(lookup)
                .EvaluateAsync(
                    new EvaluationContext(
                        Contract.ToString("D"),
                        ArtifactBindingEvaluator.ExecuteStep,
                        JsonSerializer.Serialize(step),
                        decisionSpaceVersion,
                        (tenant ?? Tenant).ToString("D")
                    ),
                    cancellationToken
                );
        }
    }

    private static void AssertDenied(EvaluationResult result, string reason)
    {
        Assert.Equal(EvaluationVerdict.Deny, result.Verdict);
        Assert.Equal(reason, result.Reason);
    }

    [Fact]
    public async Task AGenuineApprovedAndConfirmedPairIsAllowed()
    {
        var rig = new Rig();

        Assert.Equal(EvaluationVerdict.Allow, (await rig.Execute()).Verdict);
    }

    [Fact]
    public async Task ExecutionIsDeniedForUnknownOrOtherTenantEvidence()
    {
        var rig = new Rig();
        var foreign = rig.Add(ApprovalType, EvidenceRecordState.Approved, tenant: Guid.NewGuid());

        AssertDenied(await rig.Execute(approval: Guid.NewGuid()), "EVIDENCE_NOT_FOUND");
        AssertDenied(await rig.Execute(scope: Guid.NewGuid()), "EVIDENCE_NOT_FOUND");
        AssertDenied(await rig.Execute(approval: foreign), "EVIDENCE_NOT_FOUND");
        AssertDenied(await rig.Execute(tenant: Guid.NewGuid()), "EVIDENCE_NOT_FOUND");
    }

    [Fact]
    public async Task ExecutionIsDeniedWhenEvidenceBelongsToAnotherContract()
    {
        var rig = new Rig();
        var otherApproval = rig.Add(
            ApprovalType,
            EvidenceRecordState.Approved,
            contract: Guid.NewGuid()
        );
        var otherScope = rig.Add(ScopeType, EvidenceRecordState.Approved, contract: Guid.NewGuid());

        AssertDenied(await rig.Execute(approval: otherApproval), "EVIDENCE_CONTRACT_MISMATCH");
        AssertDenied(await rig.Execute(scope: otherScope), "EVIDENCE_CONTRACT_MISMATCH");
    }

    [Fact]
    public async Task ExecutionIsDeniedForWrongActionTypeOrState()
    {
        var rig = new Rig();
        var secondScope = rig.Add(ScopeType, EvidenceRecordState.Approved);
        var unrelated = rig.Add("MARKETING_POST", EvidenceRecordState.Approved);

        // The approval id points at a scope record.
        AssertDenied(
            await rig.Execute(approval: rig.ScopeId, scope: secondScope),
            "EVIDENCE_ACTION_TYPE_MISMATCH"
        );
        // The two are swapped.
        AssertDenied(
            await rig.Execute(approval: rig.ScopeId, scope: rig.ApprovalId),
            "EVIDENCE_ACTION_TYPE_MISMATCH"
        );
        AssertDenied(await rig.Execute(approval: unrelated), "EVIDENCE_ACTION_TYPE_MISMATCH");
        AssertDenied(await rig.Execute(scope: unrelated), "EVIDENCE_ACTION_TYPE_MISMATCH");

        foreach (
            var state in new[]
            {
                EvidenceRecordState.Proposed,
                EvidenceRecordState.AwaitingApproval,
                EvidenceRecordState.Rejected,
                EvidenceRecordState.Executed,
                EvidenceRecordState.Abandoned,
            }
        )
        {
            AssertDenied(
                await rig.Execute(approval: rig.Add(ApprovalType, state)),
                "EVIDENCE_STATE_INVALID"
            );
            AssertDenied(
                await rig.Execute(scope: rig.Add(ScopeType, state)),
                "EVIDENCE_STATE_INVALID"
            );
        }
    }

    [Fact]
    public async Task ExecutionIsDeniedWhenEvidenceNamesAnotherArtifactOrDigest()
    {
        var rig = new Rig();
        var otherArtifact = rig.Add(
            ApprovalType,
            EvidenceRecordState.Approved,
            artifact: Guid.NewGuid()
        );
        var oneHexDigitOff = rig.Add(
            ScopeType,
            EvidenceRecordState.Approved,
            digest: new string('a', 63) + "b"
        );

        // The step claims another artifact or digest than both records.
        AssertDenied(await rig.Execute(artifact: Guid.NewGuid()), "ARTIFACT_BINDING_MISMATCH");
        AssertDenied(
            await rig.Execute(digest: new string('a', 63) + "b"),
            "ARTIFACT_BINDING_MISMATCH"
        );
        // A record names another artifact or digest than the step.
        AssertDenied(await rig.Execute(approval: otherArtifact), "ARTIFACT_BINDING_MISMATCH");
        AssertDenied(await rig.Execute(scope: oneHexDigitOff), "ARTIFACT_BINDING_MISMATCH");
    }

    [Fact]
    public async Task ExecutionIsDeniedForAStaleDecisionSpaceVersion()
    {
        var rig = new Rig();

        AssertDenied(await rig.Execute(decisionSpaceVersion: 2), "SCOPE_CONFIRMATION_STALE");
        Assert.Equal(
            EvaluationVerdict.Allow,
            (
                await rig.Execute(
                    scope: rig.Add(
                        ScopeType,
                        EvidenceRecordState.Approved,
                        decisionSpaceVersion: 2
                    ),
                    decisionSpaceVersion: 2
                )
            ).Verdict
        );
    }

    [Theory]
    [InlineData(24, 24.0, 1.0, null)]
    [InlineData(24, 1.0, 24.0, null)]
    [InlineData(72, 72.0, 72.0, null)]
    [InlineData(1, 1.0, 0.5, null)]
    [InlineData(24, 24.01, 1.0, "APPROVAL_EXPIRED")]
    [InlineData(24, 1.0, 24.01, "SCOPE_CONFIRMATION_EXPIRED")]
    [InlineData(1, 1.5, 1.5, "APPROVAL_EXPIRED")]
    [InlineData(null, 1.0, 1.0, "APPROVAL_WINDOW_INVALID")]
    [InlineData(0, 1.0, 1.0, "APPROVAL_WINDOW_INVALID")]
    [InlineData(-5, 1.0, 1.0, "APPROVAL_WINDOW_INVALID")]
    [InlineData(73, 1.0, 1.0, "APPROVAL_WINDOW_INVALID")]
    [InlineData(168, 1.0, 1.0, "APPROVAL_WINDOW_INVALID")]
    public async Task ExecutionHonoursTheBoundedApprovalWindow(
        int? windowHours,
        double approvalAgeHours,
        double scopeAgeHours,
        string? deniedReason
    )
    {
        var rig = new Rig(approvalAgeHours, scopeAgeHours);

        var result = await rig.Execute(windowHours: windowHours, omitWindow: windowHours is null);

        if (deniedReason is null)
            Assert.Equal(EvaluationVerdict.Allow, result.Verdict);
        else
            AssertDenied(result, deniedReason);
    }

    [Fact]
    public async Task ALookupFailureFailsClosed()
    {
        var rig = new Rig();
        using var cancelled = new CancellationTokenSource();
        await cancelled.CancelAsync();

        AssertDenied(await rig.Execute(lookup: new ThrowingLookup()), "EVIDENCE_UNAVAILABLE");
        AssertDenied(
            await rig.Execute(
                lookup: new CancellationAwareLookup(),
                cancellationToken: cancelled.Token
            ),
            "EVIDENCE_UNAVAILABLE"
        );
        // No lookup wired while verification is on is also a refusal, never an allow.
        var withoutLookup = new ArtifactBindingEvaluator(
            Options.Create(new ArtifactBindingOptions { VerifyEvidence = true }),
            new ManualTimeProvider(Now),
            null
        );
        var result = await withoutLookup.EvaluateAsync(
            new EvaluationContext(
                rig.Contract.ToString("D"),
                ArtifactBindingEvaluator.ExecuteStep,
                JsonSerializer.Serialize(
                    new
                    {
                        artifactId = rig.Artifact,
                        artifactDigest = Digest,
                        artifactStatus = "LOCKED",
                        approvalEvidenceId = rig.ApprovalId,
                        scopeEvidenceId = rig.ScopeId,
                        approvalWindowHours = 24,
                    }
                ),
                1,
                rig.Tenant.ToString("D")
            )
        );
        AssertDenied(result, "EVIDENCE_UNAVAILABLE");
    }

    [Theory]
    [InlineData("24", false)]
    [InlineData("0", true)]
    [InlineData("a day", true)]
    [InlineData("-3", true)]
    public async Task AWindowGivenAsDigitsIsReadAndABadOneIsRefused(string window, bool refused)
    {
        var rig = new Rig();

        var result = await rig.Execute(windowHours: window);

        if (refused)
            AssertDenied(result, "APPROVAL_WINDOW_INVALID");
        else
            Assert.Equal(EvaluationVerdict.Allow, result.Verdict);
    }

    [Theory]
    [InlineData("")]
    [InlineData("[]")]
    [InlineData("{ not json")]
    [InlineData("{\"artifactId\":\"not-a-guid\",\"artifactDigest\":\"x\"}")]
    public async Task EvidenceWhoseRecordedContentCannotBeReadDoesNotBindTheArtifact(string raw)
    {
        var rig = new Rig();
        var unreadable = rig.Add(ApprovalType, EvidenceRecordState.Approved, rawContent: raw);

        AssertDenied(await rig.Execute(approval: unreadable), "ARTIFACT_BINDING_MISMATCH");
    }

    [Theory]
    [InlineData("not-a-guid", "11111111-1111-1111-1111-111111111111")]
    [InlineData("11111111-1111-1111-1111-111111111111", "not-a-guid")]
    public async Task ARequestWhoseTenantOrContractIsNotAGuidFindsNoEvidence(
        string tenant,
        string contract
    )
    {
        var rig = new Rig();
        var result = await rig.Evaluator()
            .EvaluateAsync(
                new EvaluationContext(
                    contract,
                    ArtifactBindingEvaluator.ExecuteStep,
                    JsonSerializer.Serialize(
                        new
                        {
                            artifactId = rig.Artifact,
                            artifactDigest = Digest,
                            artifactStatus = "LOCKED",
                            approvalEvidenceId = rig.ApprovalId,
                            scopeEvidenceId = rig.ScopeId,
                            approvalWindowHours = 24,
                        }
                    ),
                    1,
                    tenant
                )
            );

        AssertDenied(result, "EVIDENCE_NOT_FOUND");
    }
}
