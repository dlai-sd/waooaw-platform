// Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R002, WC236-R003
// Constitutional basis: C-001, C-023, C-059, C-063, C-101

using System.Text.Json.Nodes;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.PromptLayers;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>A hire's advice-only profiling pass: minted under its own kind against the hire advisory mandate and a setup-grant reservation; the trial's stays as it was.</summary>
public sealed class Wc236HirePassTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid Parent = Guid.NewGuid();
    private static readonly Guid Reservation = Guid.NewGuid();
    private static readonly string ParentDigest = "sha256:" + new string('a', 64);

    private sealed class Clock : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => new(2027, 1, 1, 9, 0, 0, TimeSpan.Zero);
    }

    private sealed class Parents(JsonObject mandate) : ITrialPassParents
    {
        public Task<TrialPassParent?> FindAsync(Guid t, Guid r, Guid m, CancellationToken ct) =>
            Task.FromResult<TrialPassParent?>(new TrialPassParent(mandate, false));
    }

    private sealed class Layers : ITrialPassLayers
    {
        public Task<PromptLayer?> FindAsync(string name, int version, CancellationToken ct) =>
            Task.FromResult<PromptLayer?>(
                new PromptLayer(
                    Guid.NewGuid(),
                    "L4",
                    name,
                    version,
                    "text",
                    "sha256:" + new string('b', 64),
                    "PUBLISHED",
                    "founder"
                )
            );
    }

    private sealed class TrialProof(long? held) : ITrialReservationProof
    {
        public Task<long?> HeldPaiseAsync(Guid t, Guid r, Guid id, CancellationToken ct) =>
            Task.FromResult(held);
    }

    private sealed class GrantProof(long? held) : IHireReservationProof
    {
        public Task<long?> HeldPaiseAsync(Guid t, Guid r, Guid id, CancellationToken ct) =>
            Task.FromResult(held);
    }

    private static JsonObject Mandate(bool hire, string lifecycle, string mode) =>
        new()
        {
            ["schemaVersion"] = "1.0",
            ["mandateId"] = Parent.ToString("D"),
            ["mandateDigest"] = ParentDigest,
            ["tenantId"] = Tenant.ToString("D"),
            ["relationshipId"] = Relationship.ToString("D"),
            ["relationshipLifecycle"] = lifecycle,
            ["engagementMode"] = mode,
            ["skillId"] = "CUSTOMER_PROFILING",
            ["skillVersion"] = "1.0.0",
            ["inputSchemaDigest"] = "sha256:" + new string('c', 64),
            ["outputSchemaDigest"] = "sha256:" + new string('d', 64),
            ["stopped"] = false,
            ["budgetAllowanceRef"] = hire
                ? $"{OperationalMandateResolver.HireAdvisoryBudgetPrefix}{Relationship:D}:setup-grant"
                : $"profile:TRIAL_ADVISORY:{Relationship:D}:no-spend",
            ["permittedActions"] = new JsonArray("PRESENT_PROFILE_PROPOSAL"),
            ["exclusions"] = new JsonArray(),
            ["deadline"] = "2027-01-01T10:00:00Z",
        };

    private static TrialModelPassService Service(
        JsonObject parent,
        long? trialHeld = 540,
        long? grantHeld = 540
    ) =>
        new(
            () => new TrialModelPassOptions(true, true, 1000, TimeSpan.FromSeconds(120)),
            new Parents(parent),
            new Layers(),
            new TrialProof(trialHeld),
            new InMemoryTrialModelPassStore(),
            new Clock(),
            hireReservations: new GrantProof(grantHeld)
        );

    private static TrialModelPassRequest Request(string kind, long paise = 540) =>
        new(
            Tenant,
            Relationship,
            Parent,
            ParentDigest,
            "model:r1:0:0",
            Guid.NewGuid(),
            1,
            "tr_planner0",
            Reservation,
            paise,
            "skill_trial_planner@1",
            kind
        );

    [Fact]
    public async Task AHireAdvisoryMandateMintsAHireProfilingPassBoundToTheSetupGrantReservation()
    {
        var service = Service(Mandate(true, "ACTIVE", "LIVE"));

        var issued = await service.MintAsync(
            Request(TrialModelPassService.HireProfilingKind),
            default
        );

        Assert.Equal(540, issued.CeilingPaise);
        var terms = issued.Mandate["trialPass"]!.AsObject();
        Assert.Equal(
            TrialModelPassService.HireProfilingKind,
            terms["engagementKind"]!.GetValue<string>()
        );
        Assert.Equal(
            TrialModelPassService.HirePurpose,
            issued.Mandate["operationalPurpose"]!.GetValue<string>()
        );
        Assert.Equal("ACTIVE", issued.Mandate["relationshipLifecycle"]!.GetValue<string>());
    }

    [Fact]
    public async Task AHireSpendAboveWhatTheSetupGrantHoldsOrWithNoHoldIsRefused()
    {
        var above = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            Service(Mandate(true, "ACTIVE", "LIVE"), grantHeld: 100)
                .MintAsync(Request(TrialModelPassService.HireProfilingKind), default)
        );
        Assert.Equal(TrialModelPassCodes.CeilingAboveReservation, above.Code);
        var none = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            Service(Mandate(true, "ACTIVE", "LIVE"), grantHeld: null)
                .MintAsync(Request(TrialModelPassService.HireProfilingKind), default)
        );
        Assert.Equal(TrialModelPassCodes.ReservationUnproven, none.Code);
    }

    [Fact]
    public async Task ATrialReservationNeverBacksAHirePass()
    {
        // The trial proof holds 540 but the hire kind asks the setup-grant proof only.
        var refused = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            Service(Mandate(true, "ACTIVE", "LIVE"), trialHeld: 540, grantHeld: null)
                .MintAsync(Request(TrialModelPassService.HireProfilingKind), default)
        );
        Assert.Equal(TrialModelPassCodes.ReservationUnproven, refused.Code);
    }

    [Theory]
    [InlineData(TrialModelPassService.TrialKind)]
    [InlineData(TrialModelPassService.EmployedKind)]
    public async Task ATrialOrEmployedPassIsNeverMintedAgainstTheHireAdvisoryMandate(string kind)
    {
        var refused = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            Service(Mandate(true, "ACTIVE", "LIVE")).MintAsync(Request(kind), default)
        );
        Assert.Contains(
            refused.Code,
            new[]
            {
                TrialModelPassCodes.NotTrial,
                TrialModelPassCodes.NotEmployed,
                TrialModelPassCodes.LayerUnknown,
            }
        );
    }

    [Fact]
    public async Task AHirePassIsNeverMintedAgainstATrialMandateOrAGovernedHireMandate()
    {
        var trial = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            Service(Mandate(false, "TRIAL_ACTIVE", "TRIAL"))
                .MintAsync(Request(TrialModelPassService.HireProfilingKind), default)
        );
        Assert.Equal(TrialModelPassCodes.NotHireProfiling, trial.Code);
        var governed = await Assert.ThrowsAsync<TrialModelPassException>(() =>
            Service(Mandate(false, "ACTIVE", "LIVE"))
                .MintAsync(Request(TrialModelPassService.HireProfilingKind), default)
        );
        Assert.Equal(TrialModelPassCodes.NotHireProfiling, governed.Code);
    }

    [Fact]
    public async Task TheTrialPassPathIsUnchanged()
    {
        var issued = await Service(Mandate(false, "TRIAL_ACTIVE", "TRIAL"))
            .MintAsync(Request(TrialModelPassService.TrialKind), default);

        Assert.Equal("TRIAL_ACTIVE", issued.Mandate["relationshipLifecycle"]!.GetValue<string>());
        Assert.Equal(
            TrialModelPassService.Purpose,
            issued.Mandate["operationalPurpose"]!.GetValue<string>()
        );
        Assert.False(issued.Mandate["trialPass"]!.AsObject().ContainsKey("engagementKind"));
    }
}
