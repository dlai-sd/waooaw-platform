// Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §5.4 and §6 (WC225-R032)
// Implements: architecture/reference/components/professional-intelligence-implementation-handover.md §3 V3
// Constitutional basis: C-001, C-023, C-059, C-063, C-101

using System.Collections.Concurrent;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.PromptLayers;

namespace Waooaw.BusinessPlatform.Services.TrialPass;

/// <summary>
/// The one turn reasoning allowance the dispatch carries to the Professional Runtime. It is optional in the envelope: absent, the loop is off for the turn.
/// <paramref name="ExecutionRef"/> is the runtime execution id the allowance was reserved for; the mint repeats it so the reservation can be proved from billing.
/// </summary>
public sealed record ReasoningReservation(
    Guid Id,
    long Paise,
    DateTimeOffset ExpiresAt,
    Guid ExecutionRef,
    [property: System.Text.Json.Serialization.JsonIgnore(
        Condition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull
    )]
        string? Mode = null
);

/// <summary>
/// ADR-074 Amendment 1: the mode a reservation runs in. Null on the record means the ordinary bounded mode and leaves the envelope exactly as it was; only a
/// reservation taken from the continuity component says so.
/// </summary>
public static class ReasoningModes
{
    public const string ActiveBounded = "ACTIVE_BOUNDED";
    public const string ContinuityBounded = "CONTINUITY_BOUNDED";
}

/// <summary>
/// What the Professional Runtime reports at the end of a turn (<c>reasoningSpend</c> of the terminal runtime event): units and estimated paise it used, the
/// model calls it made and the turn it belongs to. Counts and a reference only; never text.
/// </summary>
public sealed record ReasoningSpend(long Units, long EstimatedPaise, int ModelCalls, string TurnRef)
{
    public const string Field = "reasoningSpend";

    /// <summary>Absent is <c>Absent</c> (today's behaviour); a present value that is not a well-formed spend is <c>Malformed</c> and is counted, never ignored silently.</summary>
    public static (ReasoningSpend? Spend, bool Malformed) Read(System.Text.Json.JsonElement data)
    {
        if (
            data.ValueKind != System.Text.Json.JsonValueKind.Object
            || !data.TryGetProperty(Field, out var node)
            || node.ValueKind == System.Text.Json.JsonValueKind.Null
        )
            return (null, false);
        if (
            node.ValueKind != System.Text.Json.JsonValueKind.Object
            || !Number(node, "units", out var units)
            || !Number(node, "estimatedPaise", out var paise)
            || !Number(node, "modelCalls", out var calls)
            || calls > int.MaxValue
            || !node.TryGetProperty("turnRef", out var turn)
            || turn.ValueKind != System.Text.Json.JsonValueKind.String
            || turn.GetString() is not { Length: > 0 and <= 128 } turnRef
        )
            return (null, true);
        return (new ReasoningSpend(units, paise, (int)calls, turnRef), false);
    }

    private static bool Number(System.Text.Json.JsonElement node, string name, out long value)
    {
        value = 0;
        return node.TryGetProperty(name, out var raw)
            && raw.ValueKind == System.Text.Json.JsonValueKind.Number
            && raw.TryGetInt64(out value)
            && value >= 0;
    }
}

/// <summary>The metering anomalies of reasoning settlement: a spend above the hold, or a spend that could not be read. Counted and logged without any customer data.</summary>
public static class ReasoningMeteringAnomalies
{
    public const string AboveHold = "SPEND_ABOVE_HOLD";
    public const string Malformed = "SPEND_MALFORMED";

    private static readonly System.Diagnostics.Metrics.Meter Meter = new(
        "Waooaw.BusinessPlatform.ReasoningMetering"
    );
    private static readonly System.Diagnostics.Metrics.Counter<long> Counter =
        Meter.CreateCounter<long>("reasoning_metering_anomalies");
    private static long total;

    public static long Total => Interlocked.Read(ref total);

    public static void Record(string code)
    {
        Interlocked.Increment(ref total);
        Counter.Add(1, new KeyValuePair<string, object?>("code", code));
    }
}

/// <summary>The states of an offering-usage reservation as billing reports them.</summary>
public static class OfferingUsageStates
{
    public const string Reserved = "RESERVED";
    public const string Settled = "SETTLED";
    public const string Released = "RELEASED";
}

/// <summary>
/// The Founder switch of an employed professional's reasoning loop, one per professional type. Off unless the settings value or a Founder runtime value
/// says exactly true; with no value anywhere the dispatch is the delivered dispatch.
/// </summary>
public static class ProfessionalLoopSwitches
{
    public const string ComponentKey = "ProfessionalLoop:ReasoningComponentId";
    public const string DefaultComponent = "professional_reasoning_turn";

    public static string KeyFor(string professionalType) =>
        $"ProfessionalLoop:{professionalType}:Enabled";

    public static bool On(IConfiguration? configuration, string professionalType) =>
        !string.IsNullOrWhiteSpace(professionalType)
        && string.Equals(
            configuration?[KeyFor(professionalType)],
            "true",
            StringComparison.OrdinalIgnoreCase
        );
}

/// <summary>What identifies the relationship's skill and professional in an allowance. It comes from the mandate of the turn, never from a caller's word.</summary>
public sealed record ReasoningAllowanceParts(
    Guid TenantId,
    Guid RelationshipId,
    Guid ActorId,
    Guid AgentInstanceId,
    string ProfessionalType,
    string ProfessionalVersion,
    string SkillId,
    string SkillVersion,
    string? Purpose = null
);

/// <summary>The one builder of the allowance identity, so that reserve, proof, settle and release can never drift apart.</summary>
public static class ReasoningAllowanceIdentity
{
    public static ReasoningAllowanceParts From(OperationalMandateV1 mandate) =>
        new(
            mandate.TenantId,
            mandate.RelationshipId,
            mandate.ActorId,
            mandate.AgentInstanceId,
            mandate.ProfessionalType,
            mandate.ProfessionalVersion,
            mandate.SkillId,
            mandate.SkillVersion,
            StandingPurpose(mandate.OperationalPurpose)
        );

    public static ReasoningAllowanceParts? From(JsonObject mandate) =>
        Id(mandate, "tenantId") is { } tenant
        && Id(mandate, "relationshipId") is { } relationship
        && Id(mandate, "actorId") is { } actor
        && Id(mandate, "agentInstanceId") is { } instance
        && Text(mandate, "professionalType") is { } type
        && Text(mandate, "professionalVersion") is { } version
        && Text(mandate, "skillId") is { } skill
        && Text(mandate, "skillVersion") is { } skillVersion
            ? new ReasoningAllowanceParts(
                tenant,
                relationship,
                actor,
                instance,
                type,
                version,
                skill,
                skillVersion,
                StandingPurpose(Text(mandate, "operationalPurpose"))
            )
            : null;

    private static string? StandingPurpose(string? purpose) =>
        purpose == OperationalMandateResolver.StandingEventPurpose ? purpose : null;

    /// <summary>ADR-066 Addendum 2: an autonomous turn is funded by the standing-duty envelope, never by the conversation allowance.</summary>
    public const string StandingComponentKey = "ProfessionalLoop:StandingDutyComponentId";
    public const string DefaultStandingComponent = "standing_duty_envelope";

    /// <summary>
    /// ADR-074 Amendment 1: the continuity component. Off (null) unless named; when it is, it is tried only after the conversation component could not be
    /// reserved, so a relationship whose conversation allowance is spent can still be answered inside a smaller, bounded reserve.
    /// </summary>
    public const string ContinuityComponentKey = "ProfessionalLoop:ContinuityComponentId";

    public static string? ContinuityComponent(IConfiguration? configuration) =>
        configuration?[ContinuityComponentKey] is { Length: > 0 } configured ? configured : null;

    /// <summary>The components a turn's reservation may sit in, in the order they are tried: the ordinary one, then the continuity one when it is named.</summary>
    public static IReadOnlyList<(string Component, string? Mode)> Candidates(
        IConfiguration? configuration,
        ReasoningAllowanceParts parts
    ) =>
        parts.Purpose is null && ContinuityComponent(configuration) is { } continuity
            ?
            [
                (Component(configuration, parts), null),
                (continuity, ReasoningModes.ContinuityBounded),
            ]
            : [(Component(configuration, parts), null)];

    public static string Component(IConfiguration? configuration, ReasoningAllowanceParts parts) =>
        parts.Purpose is null ? Component(configuration)
        : configuration?[StandingComponentKey] is { Length: > 0 } configured ? configured
        : DefaultStandingComponent;

    public static string Component(IConfiguration? configuration) =>
        configuration?[ProfessionalLoopSwitches.ComponentKey] is { Length: > 0 } configured
            ? configured
            : ProfessionalLoopSwitches.DefaultComponent;

    public static OfferingUsageIdentity Build(
        ReasoningAllowanceParts parts,
        Guid executionId,
        string component
    ) =>
        new(
            parts.TenantId,
            parts.RelationshipId,
            parts.ActorId,
            parts.AgentInstanceId,
            parts.ProfessionalType,
            parts.ProfessionalVersion,
            parts.SkillId,
            parts.SkillVersion,
            executionId,
            executionId,
            component,
            InferenceKindAdmission.NameBased($"waooaw:reasoning-allowance:{executionId:D}"),
            "sha256:"
                + Convert.ToHexStringLower(
                    SHA256.HashData(Encoding.UTF8.GetBytes($"reasoning-allowance:{executionId:D}"))
                ),
            InferenceKindAdmission.NameBased($"waooaw:reasoning-evidence:{executionId:D}")
        );

    public static Guid OutcomeEvidence(Guid executionId, bool settled) =>
        InferenceKindAdmission.NameBased(
            $"waooaw:reasoning-{(settled ? "settled" : "released")}:{executionId:D}"
        );

    private static string? Text(JsonObject node, string name) =>
        node[name] is JsonValue value && value.TryGetValue<string>(out var text) ? text : null;

    /// <summary>
    /// Only an employed, live relationship holds a reasoning allowance. A trial or advice-only hire never reserves one, so closing its turn must not ask
    /// billing for one: billing answers 422 and the customer would see an unknown outcome for an already settled turn.
    /// </summary>
    // WC236-R003: the advice-only profiling envelope runs under the per-hire setup grant, never the employed allowance.
    public static bool HoldsEmployedAllowance(OperationalMandateV1 mandate) =>
        mandate.RelationshipLifecycle == "ACTIVE"
        && mandate.EngagementMode == "LIVE"
        && !mandate.BudgetAllowanceRef.StartsWith(
            OperationalMandateResolver.HireAdvisoryBudgetPrefix,
            StringComparison.Ordinal
        );

    public static bool HoldsEmployedAllowance(JsonObject mandate) =>
        Text(mandate, "relationshipLifecycle") == "ACTIVE"
        && Text(mandate, "engagementMode") == "LIVE"
        && Text(mandate, "budgetAllowanceRef") is { } budget
        && !budget.StartsWith(
            OperationalMandateResolver.HireAdvisoryBudgetPrefix,
            StringComparison.Ordinal
        );

    private static Guid? Id(JsonObject node, string name) =>
        Guid.TryParse(Text(node, name), out var id) && id != Guid.Empty ? id : null;
}

/// <summary>A same-instance memory of the reservations this instance created. It only adds the expiry; billing's state is always the proof.</summary>
public interface IReasoningReservationLedger
{
    void Record(Guid tenantId, Guid relationshipId, ReasoningReservation reservation);

    /// <summary>The remembered reservation whatever its age; the caller decides what an expired one means. Null when this instance does not know it.</summary>
    ReasoningReservation? Find(Guid tenantId, Guid relationshipId, Guid reservationId);
}

public sealed class InMemoryReasoningReservationLedger(TimeProvider clock)
    : IReasoningReservationLedger
{
    public const int Capacity = 512;

    private readonly ConcurrentDictionary<
        (Guid Tenant, Guid Relationship, Guid Reservation),
        ReasoningReservation
    > held = new();

    public void Record(Guid tenantId, Guid relationshipId, ReasoningReservation reservation)
    {
        var now = clock.GetUtcNow();
        foreach (
            var expired in held.Where(item => item.Value.ExpiresAt <= now).Select(item => item.Key)
        )
            held.TryRemove(expired, out _);
        while (held.Count >= Capacity)
        {
            var oldest = held.OrderBy(item => item.Value.ExpiresAt)
                .Select(item => item.Key)
                .First();
            held.TryRemove(oldest, out _);
        }
        held[(tenantId, relationshipId, reservation.Id)] = reservation;
    }

    public ReasoningReservation? Find(Guid tenantId, Guid relationshipId, Guid reservationId) =>
        held.TryGetValue((tenantId, relationshipId, reservationId), out var found) ? found : null;
}

/// <summary>Proves an employed reservation to the mint (V3): billing holds it, Business Platform asks billing through its existing offering-usage call.</summary>
public interface IEmployedReservationProof
{
    Task<long?> HeldPaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        JsonObject parentMandate,
        Guid executionRef,
        CancellationToken ct
    );
}

/// <summary>
/// Rebuilds the allowance identity from the turn's own mandate and the dispatch execution and asks billing to reconcile it. Only a reservation that billing
/// reports as still RESERVED, for exactly this id and with a positive hold, is proof; anything else (unknown, settled, released, expired, an error) is none.
/// A reservation this instance remembers as past its expiry is refused whatever billing says.
/// </summary>
public sealed class EmployedReasoningReservationProof(
    IAuthenticatedOfferingUsageGateway billing,
    IReasoningReservationLedger ledger,
    IConfiguration configuration,
    TimeProvider clock
) : IEmployedReservationProof
{
    public async Task<long?> HeldPaiseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        JsonObject parentMandate,
        Guid executionRef,
        CancellationToken ct
    )
    {
        if (
            executionRef == Guid.Empty
            || ReasoningAllowanceIdentity.From(parentMandate) is not { } parts
            || parts.TenantId != tenantId
            || parts.RelationshipId != relationshipId
            || (
                ledger.Find(tenantId, relationshipId, reservationId) is { } known
                && known.ExpiresAt <= clock.GetUtcNow()
            )
        )
            return null;
        try
        {
            foreach (
                var (component, _) in ReasoningAllowanceIdentity.Candidates(configuration, parts)
            )
            {
                var receipt = await billing.ReconcileAsync(
                    ReasoningAllowanceIdentity.Build(parts, executionRef, component),
                    reservationId,
                    ct
                );
                if (
                    receipt is { State: OfferingUsageStates.Reserved, ReservedMarkedUpPaise: > 0 }
                    && receipt.ReservationId == reservationId
                )
                    return receipt.ReservedMarkedUpPaise;
            }
            return null;
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            return null;
        }
    }
}

/// <summary>Finds the mandate of a dispatch from its idempotency identity (the mandate snapshot Business Platform stored), so the end of a turn can rebuild the allowance identity.</summary>
public interface IReasoningMandates
{
    Task<JsonObject?> FindByIdempotencyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        CancellationToken ct
    );
}

/// <summary>Whether a pass for this reservation was used by a model call, which is what makes the allowance spent rather than returned.</summary>
public interface IReasoningPassUsage
{
    Task<bool> UsedAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid reservationId,
        CancellationToken ct
    );
}

/// <summary>Reserves, returns and settles one turn's reasoning allowance. Every failure is no allowance and never an exception into the dispatch.</summary>
public interface IProfessionalReasoningReservations
{
    Task<ReasoningReservation?> ReserveAsync(
        OperationalMandateV1 mandate,
        Guid executionId,
        CancellationToken ct
    );

    /// <summary>The dispatch failed or was refused after the allowance was reserved: give it back.</summary>
    Task ReleaseAsync(OperationalMandateV1 mandate, Guid executionId, CancellationToken ct);

    /// <summary>The turn ended: settle the allowance when a model call used it, release it otherwise. Idempotent.</summary>
    Task CloseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        Guid executionId,
        CancellationToken ct
    );

    /// <summary>The turn ended and reported its spend: settle min(units, held) and release the remainder. Without a reported spend this is <see cref="CloseAsync"/>.</summary>
    Task CloseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        Guid executionId,
        ReasoningSpend? spend,
        CancellationToken ct
    ) => CloseAsync(tenantId, relationshipId, idempotencyIdentity, executionId, ct);

    /// <summary>
    /// As <see cref="CloseAsync(Guid, Guid, Guid, Guid, ReasoningSpend?, CancellationToken)"/>, but a failure to return or settle the hold is thrown as
    /// <see cref="ReasoningCloseIncompleteException"/> so the caller can retry from the original reservation; the close is idempotent by reservation identity.
    /// </summary>
    Task CloseRetryableAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        Guid executionId,
        ReasoningSpend? spend,
        CancellationToken ct
    ) => CloseAsync(tenantId, relationshipId, idempotencyIdentity, executionId, spend, ct);
}

/// <summary>The hold of a finished turn could not be settled or returned; the reservation still stands and the close can be repeated.</summary>
public sealed class ReasoningCloseIncompleteException(Exception inner)
    : Exception("The reasoning allowance of a finished turn is not yet closed.", inner);

public sealed class NoReasoningReservations : IProfessionalReasoningReservations
{
    public Task<ReasoningReservation?> ReserveAsync(
        OperationalMandateV1 mandate,
        Guid executionId,
        CancellationToken ct
    ) => Task.FromResult<ReasoningReservation?>(null);

    public Task ReleaseAsync(
        OperationalMandateV1 mandate,
        Guid executionId,
        CancellationToken ct
    ) => Task.CompletedTask;

    public Task CloseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        Guid executionId,
        CancellationToken ct
    ) => Task.CompletedTask;
}

/// <summary>
/// Reserves the allowance from the relationship's account through Business Platform's existing billing offering-usage call, only while the Founder switch
/// of the professional's type is on, only for a live employment, and only when both prompt layers of the loop are published (otherwise the loop could not
/// run and nothing is held). Settlement and release use the same gateway: billing, not the Professional Runtime, closes an offering-usage reservation.
/// </summary>
public sealed class BillingReasoningReservations(
    IAuthenticatedOfferingUsageGateway billing,
    IReasoningReservationLedger ledger,
    IConfiguration configuration,
    TimeProvider clock,
    ITrialPassLayers? layers = null,
    IReasoningMandates? mandates = null,
    IReasoningPassUsage? usage = null,
    ILogger<BillingReasoningReservations>? logger = null,
    PlatformNotices.IPlatformNotices? notices = null
) : IProfessionalReasoningReservations
{
    public static readonly TimeSpan Lifetime = TimeSpan.FromMinutes(5);

    private static readonly ConcurrentDictionary<string, bool> Warned = new();

    public async Task<ReasoningReservation?> ReserveAsync(
        OperationalMandateV1 mandate,
        Guid executionId,
        CancellationToken ct
    )
    {
        if (
            !ReasoningAllowanceIdentity.HoldsEmployedAllowance(mandate)
            || !ProfessionalLoopSwitches.On(configuration, mandate.ProfessionalType)
            || !await LayersPublishedAsync(mandate.ProfessionalType, ct)
        )
            return null;
        var parts = ReasoningAllowanceIdentity.From(mandate);
        var attempts = 0;
        var exhausted = 0;
        foreach (
            var (component, mode) in ReasoningAllowanceIdentity.Candidates(configuration, parts)
        )
        {
            attempts++;
            try
            {
                var receipt = await billing.ReserveAsync(
                    ReasoningAllowanceIdentity.Build(parts, executionId, component),
                    1,
                    ct
                );
                if (
                    receipt.ReservationId == Guid.Empty
                    || receipt.State != OfferingUsageStates.Reserved
                    || receipt.ReservedMarkedUpPaise <= 0
                )
                    continue;
                var reservation = new ReasoningReservation(
                    receipt.ReservationId,
                    receipt.ReservedMarkedUpPaise,
                    clock.GetUtcNow() + Lifetime,
                    executionId,
                    mode
                );
                ledger.Record(mandate.TenantId, mandate.RelationshipId, reservation);
                if (mode is not null && parts.Purpose is null)
                    await NoticeAsync(
                        mandate,
                        PlatformNotices.PlatformNoticeKinds.ContinuityActive,
                        ct
                    );
                return reservation;
            }
            catch (Exception error) when (error is not OperationCanceledException)
            {
                if (
                    error is OfferingUsageOwnerUnavailableException
                    {
                        DenialCode: "ALLOWANCE_EXHAUSTED"
                    }
                )
                    exhausted++;
                WarnOnce(mandate.ProfessionalType, component, error);
            }
        }
        // Only a billing denial that says the allowance is spent, for every component tried, is told to the owner; an outage or any other refusal is not "spent".
        if (attempts > 0 && exhausted == attempts && parts.Purpose is null)
            await NoticeAsync(mandate, PlatformNotices.PlatformNoticeKinds.AllowanceExhausted, ct);
        return null;
    }

    /// <summary>The platform's own notice to the owner, at most once a day per kind; it never blocks or changes the dispatch.</summary>
    private async Task NoticeAsync(OperationalMandateV1 mandate, string kind, CancellationToken ct)
    {
        if (notices is null)
            return;
        try
        {
            await notices.PostOnceAsync(
                mandate.TenantId,
                mandate.RelationshipId,
                kind,
                clock.GetUtcNow().UtcDateTime.ToString("yyyy-MM-dd"),
                ct
            );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning(
                "A platform notice could not be posted: {Type}.",
                error.GetType().Name
            );
        }
    }

    public async Task ReleaseAsync(
        OperationalMandateV1 mandate,
        Guid executionId,
        CancellationToken ct
    ) =>
        await EndAsync(
            ReasoningAllowanceIdentity.From(mandate),
            executionId,
            settleWhenUsed: false,
            ct
        );

    public Task CloseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        Guid executionId,
        CancellationToken ct
    ) => CloseAsync(tenantId, relationshipId, idempotencyIdentity, executionId, null, ct);

    public Task CloseAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        Guid executionId,
        ReasoningSpend? spend,
        CancellationToken ct
    ) =>
        CloseCoreAsync(
            tenantId,
            relationshipId,
            idempotencyIdentity,
            executionId,
            spend,
            false,
            ct
        );

    public Task CloseRetryableAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        Guid executionId,
        ReasoningSpend? spend,
        CancellationToken ct
    ) =>
        CloseCoreAsync(tenantId, relationshipId, idempotencyIdentity, executionId, spend, true, ct);

    private async Task CloseCoreAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid idempotencyIdentity,
        Guid executionId,
        ReasoningSpend? spend,
        bool surfaceFailure,
        CancellationToken ct
    )
    {
        try
        {
            var found = mandates is null
                ? null
                : await mandates.FindByIdempotencyAsync(
                    tenantId,
                    relationshipId,
                    idempotencyIdentity,
                    ct
                );
            if (
                found is null
                || !ReasoningAllowanceIdentity.HoldsEmployedAllowance(found)
                || ReasoningAllowanceIdentity.From(found) is not { } parts
                || !ProfessionalLoopSwitches.On(configuration, parts.ProfessionalType)
            )
                return;
            await EndAsync(parts, executionId, settleWhenUsed: true, ct, spend, surfaceFailure);
        }
        catch (ReasoningCloseIncompleteException)
        {
            throw;
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning(
                "The reasoning allowance of a finished turn could not be closed: {Type}.",
                error.GetType().Name
            );
            if (surfaceFailure)
                throw new ReasoningCloseIncompleteException(error);
        }
    }

    private async Task EndAsync(
        ReasoningAllowanceParts parts,
        Guid executionId,
        bool settleWhenUsed,
        CancellationToken ct,
        ReasoningSpend? spend = null,
        bool surfaceFailure = false
    )
    {
        try
        {
            OfferingUsageIdentity? identity = null;
            OfferingUsageReceipt? held = null;
            foreach (
                var (component, _) in ReasoningAllowanceIdentity.Candidates(configuration, parts)
            )
            {
                var candidate = ReasoningAllowanceIdentity.Build(parts, executionId, component);
                var found = await billing.ReconcileAsync(candidate, null, ct);
                if (found is { State: OfferingUsageStates.Reserved })
                {
                    identity = candidate;
                    held = found;
                    break;
                }
            }
            if (identity is null || held is null)
                return;
            // A reported spend decides the units; billing closes the reservation once, so the remainder of the hold is released with the settlement.
            var actualUnits = 1L;
            var used = false;
            if (spend is not null && settleWhenUsed)
            {
                var heldUnits = Math.Max(1, held.MaximumUnits);
                actualUnits = Math.Min(spend.Units, heldUnits);
                if (spend.Units > heldUnits)
                {
                    ReasoningMeteringAnomalies.Record(ReasoningMeteringAnomalies.AboveHold);
                    logger?.LogWarning(
                        "Reasoning spend above the hold was clamped. Code={Code} ReportedUnits={Reported} HeldUnits={Held} ModelCalls={Calls}",
                        ReasoningMeteringAnomalies.AboveHold,
                        spend.Units,
                        heldUnits,
                        spend.ModelCalls
                    );
                }
                used = actualUnits > 0;
            }
            else
                used =
                    settleWhenUsed
                    && usage is not null
                    && await usage.UsedAsync(
                        parts.TenantId,
                        parts.RelationshipId,
                        held.ReservationId,
                        ct
                    );
            if (used)
                await billing.SettleAsync(
                    identity,
                    held.ReservationId,
                    actualUnits,
                    ReasoningAllowanceIdentity.OutcomeEvidence(executionId, true),
                    ct
                );
            else
                await billing.ReleaseAsync(
                    identity,
                    held.ReservationId,
                    ReasoningAllowanceIdentity.OutcomeEvidence(executionId, false),
                    ct
                );
        }
        catch (Exception error) when (error is not OperationCanceledException)
        {
            logger?.LogWarning(
                "The reasoning allowance could not be returned or settled: {Type}.",
                error.GetType().Name
            );
            if (surfaceFailure)
                throw new ReasoningCloseIncompleteException(error);
        }
    }

    private async Task<bool> LayersPublishedAsync(string professionalType, CancellationToken ct)
    {
        if (layers is null)
            return true;
        foreach (
            var (name, version) in new[] { ("professional_reasoner", 1), ("professional_guard", 1) }
        )
        {
            if (await layers.FindAsync(name, version, ct) is { Status: "PUBLISHED" })
                continue;
            WarnOnce(
                professionalType,
                $"{name}@{version}",
                new InvalidOperationException("LAYER_NOT_PUBLISHED")
            );
            return false;
        }
        return true;
    }

    private void WarnOnce(string professionalType, string subject, Exception error)
    {
        if (Warned.TryAdd($"{professionalType}:{subject}", true))
            logger?.LogWarning(
                "No reasoning allowance for {ProfessionalType}: {Subject} is not ready ({Type}).",
                professionalType,
                subject,
                error.GetType().Name
            );
    }
}
