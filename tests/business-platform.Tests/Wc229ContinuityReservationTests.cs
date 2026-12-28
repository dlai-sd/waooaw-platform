// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.9 (WC229-R051; CT-K02, partial), ADR-074 Amendment 1 decision 1
// Constitutional basis: C-049, C-059, C-088
// Synthetic data only: billing is a test double that exhausts the conversation component.

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.PlatformNotices;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Waooaw.BusinessPlatform.Tests.Wc225F;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229ContinuityReservationTests
{
    private const string Continuity = "continuity_reserve";
    private static readonly JsonSerializerOptions Wire = new(JsonSerializerDefaults.Web);

    /// <summary>Billing where chosen components are spent: a reserve against one is refused, the rest are held per component and execution.</summary>
    private sealed class ComponentBilling(params string[] spent)
        : IAuthenticatedOfferingUsageGateway
    {
        /// <summary>When true a refusal is an outage with no denial word, not a spent allowance.</summary>
        public bool Outage { get; init; }

        public Dictionary<(Guid Work, string Component), string> State { get; } = [];
        public List<string> ReserveAttempts { get; } = [];

        private static OfferingUsageReceipt Receipt(string state) =>
            new(Guid.NewGuid(), state, 1, 360, 360, "thread", Guid.NewGuid(), "1", false);

        private readonly Dictionary<(Guid, string), Guid> ids = [];

        private OfferingUsageReceipt For(OfferingUsageIdentity identity, string state)
        {
            var key = (identity.WorkItemId, identity.ComponentId);
            if (!ids.TryGetValue(key, out var id))
                ids[key] = id = Guid.NewGuid();
            return Receipt(state) with { ReservationId = id };
        }

        public Task<OfferingUsageReceipt> ReserveAsync(
            OfferingUsageIdentity identity,
            long maximumUnits,
            CancellationToken ct
        )
        {
            ReserveAttempts.Add(identity.ComponentId);
            if (spent.Contains(identity.ComponentId))
                throw new OfferingUsageOwnerUnavailableException("denied")
                {
                    DenialCode = Outage ? null : "ALLOWANCE_EXHAUSTED",
                };
            State[(identity.WorkItemId, identity.ComponentId)] = OfferingUsageStates.Reserved;
            return Task.FromResult(For(identity, OfferingUsageStates.Reserved));
        }

        public Task<OfferingUsageReceipt> SettleAsync(
            OfferingUsageIdentity identity,
            Guid reservationId,
            long actualUnits,
            Guid evidenceId,
            CancellationToken ct
        )
        {
            State[(identity.WorkItemId, identity.ComponentId)] = OfferingUsageStates.Settled;
            return Task.FromResult(For(identity, OfferingUsageStates.Settled));
        }

        public Task<OfferingUsageReceipt> ReleaseAsync(
            OfferingUsageIdentity identity,
            Guid reservationId,
            Guid nonDispatchEvidenceId,
            CancellationToken ct
        )
        {
            State[(identity.WorkItemId, identity.ComponentId)] = OfferingUsageStates.Released;
            return Task.FromResult(For(identity, OfferingUsageStates.Released));
        }

        public Task<OfferingUsageReceipt?> ReconcileAsync(
            OfferingUsageIdentity identity,
            Guid? reservationId,
            CancellationToken ct
        ) =>
            Task.FromResult<OfferingUsageReceipt?>(
                State.TryGetValue((identity.WorkItemId, identity.ComponentId), out var state)
                    ? For(identity, state)
                    : null
            );
    }

    private static IConfiguration Config(bool continuityNamed)
    {
        var values = new Dictionary<string, string?>
        {
            [ProfessionalLoopSwitches.KeyFor(Wc225Kit.TypeA)] = "true",
            ["SkillEngine:ContextReadEnabled"] = "true",
        };
        if (continuityNamed)
            values[ReasoningAllowanceIdentity.ContinuityComponentKey] = Continuity;
        return new ConfigurationBuilder().AddInMemoryCollection(values).Build();
    }

    private sealed class RecordingNotices : IPlatformNotices
    {
        public List<(string Kind, string OnceKey)> Posted { get; } = [];

        public Task<bool> PostOnceAsync(
            Guid tenantId,
            Guid relationshipId,
            string kind,
            string onceKey,
            CancellationToken ct
        )
        {
            Posted.Add((kind, onceKey));
            return Task.FromResult(true);
        }
    }

    private static (BillingReasoningReservations Reservations, Wc225Mandates Mandates) Build(
        ComponentBilling billing,
        bool continuityNamed,
        IPlatformNotices? notices = null
    )
    {
        var mandates = new Wc225Mandates();
        return (
            new BillingReasoningReservations(
                billing,
                new InMemoryReasoningReservationLedger(new Wc225Clock(Wc225Kit.Now)),
                Config(continuityNamed),
                new Wc225Clock(Wc225Kit.Now),
                mandates: mandates,
                notices: notices
            ),
            mandates
        );
    }

    [Fact]
    public async Task AnOrdinaryReservationStaysOrdinaryAndTheEnvelopeIsUnchanged()
    {
        var billing = new ComponentBilling();
        var (reservations, _) = Build(billing, continuityNamed: true);
        var held = await reservations.ReserveAsync(
            Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1),
            Guid.NewGuid(),
            default
        );

        Assert.NotNull(held);
        Assert.Null(held.Mode);
        Assert.DoesNotContain("mode", JsonSerializer.Serialize(held, Wire));
        Assert.Equal([ProfessionalLoopSwitches.DefaultComponent], billing.ReserveAttempts);
    }

    [Fact]
    public async Task WhenTheConversationAllowanceIsSpentTheContinuityReserveIsUsedAndSaysSoInTheEnvelope()
    {
        var billing = new ComponentBilling(ProfessionalLoopSwitches.DefaultComponent);
        var (reservations, mandates) = Build(billing, continuityNamed: true);
        var mandate = Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1);
        mandates.ByIdempotency[mandate.IdempotencyIdentity] = Wc225Kit.MandateJson(mandate);
        var execution = Guid.NewGuid();

        var held = await reservations.ReserveAsync(mandate, execution, default);

        Assert.NotNull(held);
        Assert.Equal(ReasoningModes.ContinuityBounded, held.Mode);
        Assert.Contains("\"mode\":\"CONTINUITY_BOUNDED\"", JsonSerializer.Serialize(held, Wire));
        Assert.Equal(
            [ProfessionalLoopSwitches.DefaultComponent, Continuity],
            billing.ReserveAttempts
        );

        // The turn's end finds the reservation in the component it sits in and settles it there.
        await ((IProfessionalReasoningReservations)reservations).CloseAsync(
            Wc225Kit.TenantA,
            Wc225Kit.Rel1,
            mandate.IdempotencyIdentity,
            execution,
            new ReasoningSpend(1, 360, 1, "turn_a"),
            default
        );
        Assert.Equal(OfferingUsageStates.Settled, billing.State[(execution, Continuity)]);
        Assert.False(
            billing.State.ContainsKey((execution, ProfessionalLoopSwitches.DefaultComponent))
        );
    }

    [Fact]
    public async Task WithTheContinuityComponentNotNamedOrAlsoSpentThereIsNoReservationAndNothingIsHeld()
    {
        var notNamed = new ComponentBilling(ProfessionalLoopSwitches.DefaultComponent);
        var (first, _) = Build(notNamed, continuityNamed: false);
        Assert.Null(
            await first.ReserveAsync(
                Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1),
                Guid.NewGuid(),
                default
            )
        );
        Assert.Equal([ProfessionalLoopSwitches.DefaultComponent], notNamed.ReserveAttempts);

        var bothSpent = new ComponentBilling(ProfessionalLoopSwitches.DefaultComponent, Continuity);
        var (second, _) = Build(bothSpent, continuityNamed: true);
        Assert.Null(
            await second.ReserveAsync(
                Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1),
                Guid.NewGuid(),
                default
            )
        );
        Assert.Empty(bothSpent.State);
    }

    [Fact]
    public async Task WhenEveryComponentIsSpentTheOwnerIsToldOnceADayAndNothingIsReserved()
    {
        var billing = new ComponentBilling(ProfessionalLoopSwitches.DefaultComponent, Continuity);
        var notices = new RecordingNotices();
        var (reservations, _) = Build(billing, continuityNamed: true, notices);
        var mandate = Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1);

        Assert.Null(await reservations.ReserveAsync(mandate, Guid.NewGuid(), default));
        Assert.Null(await reservations.ReserveAsync(mandate, Guid.NewGuid(), default));

        Assert.Equal(
            ["ALLOWANCE_EXHAUSTED", "ALLOWANCE_EXHAUSTED"],
            notices.Posted.Select(item => item.Kind)
        );
        Assert.Single(notices.Posted.Select(item => item.OnceKey).Distinct());
        Assert.Empty(billing.State);
    }

    [Fact]
    public async Task AnOutageOrAnUnreadableRefusalIsNeverToldToTheOwnerAsASpentAllowance()
    {
        var billing = new ComponentBilling(ProfessionalLoopSwitches.DefaultComponent)
        {
            Outage = true,
        };
        var notices = new RecordingNotices();
        var (reservations, _) = Build(billing, continuityNamed: false, notices);

        Assert.Null(
            await reservations.ReserveAsync(
                Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1),
                Guid.NewGuid(),
                default
            )
        );
        Assert.Empty(notices.Posted);
    }

    [Fact]
    public async Task ServingFromTheContinuityReserveIsDisclosedAndAnOrdinaryTurnSaysNothing()
    {
        var spent = new ComponentBilling(ProfessionalLoopSwitches.DefaultComponent);
        var spentNotices = new RecordingNotices();
        var (inContinuity, _) = Build(spent, continuityNamed: true, spentNotices);
        var ordinary = new ComponentBilling();
        var ordinaryNotices = new RecordingNotices();
        var (normal, _) = Build(ordinary, continuityNamed: true, ordinaryNotices);
        var mandate = Wc225Kit.Mandate(Wc225Kit.TenantA, Wc225Kit.Rel1);

        Assert.NotNull(await inContinuity.ReserveAsync(mandate, Guid.NewGuid(), default));
        Assert.NotNull(await normal.ReserveAsync(mandate, Guid.NewGuid(), default));

        Assert.Equal("CONTINUITY_ACTIVE", Assert.Single(spentNotices.Posted).Kind);
        Assert.Empty(ordinaryNotices.Posted);
    }
}
