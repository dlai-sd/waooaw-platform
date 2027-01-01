// Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.4, §6.7, §6.8 (WC220-R033, WC220-R034, WC220-R035, WC220-R051)
// Constitutional basis: C-001, C-059, C-101

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Services.TrialEndHire;

public static class FromTrialCodes
{
    public const string NotFound = "FROM_TRIAL_NOT_FOUND";
    public const string OtherProfessional = "FROM_TRIAL_OTHER_PROFESSIONAL";
    public const string AlreadyConverted = "FROM_TRIAL_ALREADY_CONVERTED";
    public const string RetentionEnded = "FROM_TRIAL_RETENTION_ENDED";
    public const string Unreadable = "FROM_TRIAL_UNREADABLE";
    public const string HiringNotOpen = "HIRING_NOT_OPEN";
}

/// <summary>The outcome of checking a hire's <c>fromTrialId</c>. Any refusal is the existing 409 family with a stable code.</summary>
public sealed record FromTrialCheck(
    bool Ok,
    string? Code,
    TrialBinding? Binding,
    string? TrialStatus
);

/// <summary>Another hire already holds this trial: a trial converts into one hire only.</summary>
public sealed class TrialAlreadyClaimedException(Guid trialId)
    : Exception("The trial is already linked to another hire.")
{
    public Guid TrialId { get; } = trialId;
}

public sealed record CarryOverReport(
    int Facts,
    int Previews,
    int Lessons,
    int StaleObservedLeftOut
);

/// <summary>The previews (and plans) the trial relationship prepared, as references the hire relationship can read.</summary>
public interface ITrialPreviewSource
{
    Task<IReadOnlyList<string>> RefsAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        CancellationToken cancellationToken
    );
}

public sealed class StorePreviewSource(IDbContextFactory<ConversationStoreDbContext> conversations)
    : ITrialPreviewSource
{
    public async Task<IReadOnlyList<string>> RefsAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await conversations.CreateDbContextAsync(cancellationToken);
        var rows = await db
            .OutputDeclarations.AsNoTracking()
            .Where(row =>
                row.TenantId == tenantId
                && row.RelationshipId == trialRelationshipId
                && (row.ComponentKind.Contains("PREVIEW") || row.ComponentKind.Contains("PLAN"))
            )
            .OrderByDescending(row => row.DeclaredAt)
            .Take(200)
            .ToListAsync(cancellationToken);
        return rows.Select(row => row.OutputId).Distinct(StringComparer.Ordinal).ToArray();
    }
}

/// <summary>
/// The hire that comes from a trial (WC220-R033, R034, R035, R051). It reuses the delivered hire acquisition (a new relationship), checks the
/// <c>fromTrialId</c> of the intent, links the hire relationship to the trial, and carries the trial picture over by reference with its
/// provenance and date: the owner's own facts and the observed facts that are still fresh are copied once into the hire relationship's scope
/// (never raw page text, never a Google-derived fact, which keeps its own 30-day rule); previews and lessons are linked, not copied. Every
/// item is carried once, so a retry copies nothing twice and the agent does not ask again what it was told.
/// </summary>
public sealed class TrialHireLinkService(
    ITrialBindingLookup bindings,
    ITrialBillingReader billing,
    ITrialRetentionStore retention,
    ITrialHireLinkStore links,
    ICarryOverStore carry,
    IContextFactStore facts,
    ILedgerStore ledger,
    ITrialPreviewSource previews,
    TrialFunnelService funnel,
    IOptions<TrialEndOptions> options,
    IConfiguration configuration,
    TimeProvider clock
)
{
    public const string FreshObservedDaysKey = "TrialEndHire:FreshObservedDays";
    public const int DefaultFreshObservedDays = 30;
    private const string CarryWriter = "PLATFORM";

    /// <summary>Whether this hire relationship came from a trial.</summary>
    public async Task<bool> IsTrialHireAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    ) => await links.ByHireAsync(tenantId, hireRelationshipId, cancellationToken) is not null;

    public async Task<FromTrialCheck> ValidateAsync(
        Guid tenantId,
        Guid fromTrialId,
        string professionalType,
        string professionalVersion,
        CancellationToken cancellationToken,
        Guid? acquisitionIntentId = null
    )
    {
        // A trial of another customer is simply not found for this tenant, so nothing about it is disclosed.
        var binding = await bindings.ByTrialAsync(tenantId, fromTrialId, cancellationToken);
        if (binding is null)
            return Refused(FromTrialCodes.NotFound);
        if (
            !string.Equals(binding.ProfessionalType, professionalType, StringComparison.Ordinal)
            || (
                binding.ProfessionalVersion is not null
                && !string.Equals(
                    binding.ProfessionalVersion,
                    professionalVersion,
                    StringComparison.Ordinal
                )
            )
        )
            return Refused(FromTrialCodes.OtherProfessional);
        // A trial is claimed once. The claim of the same acquisition intent is its own earlier attempt (a replay), which goes on to heal its carry-over.
        var claim = await links.ByTrialAsync(tenantId, fromTrialId, cancellationToken);
        var replay =
            claim is not null
            && acquisitionIntentId is { } intent
            && claim.AcquisitionIntentId == intent;
        if (claim is not null && !replay)
            return Refused(FromTrialCodes.AlreadyConverted);
        var status = await billing.GetStatusAsync(tenantId, fromTrialId, cancellationToken);
        if (status is null)
            return Refused(FromTrialCodes.Unreadable);
        if (status.Status == "CONVERTED" && !replay)
            return Refused(FromTrialCodes.AlreadyConverted);
        if (status.Status == "EXPIRED")
        {
            var mark = await retention.GetAsync(
                tenantId,
                binding.RelationshipId,
                cancellationToken
            );
            var retainUntil =
                mark?.RetainUntil
                ?? status.EndsAt.AddDays(Math.Max(1, options.Value.RetentionDays));
            if (mark?.State == TrialRetentionStates.Purged || clock.GetUtcNow() > retainUntil)
                return Refused(FromTrialCodes.RetentionEnded);
        }
        var readiness = await billing.GetHireReadinessAsync(
            binding.ProfessionalType,
            cancellationToken
        );
        if (readiness is null)
            return Refused(FromTrialCodes.Unreadable);
        if (!readiness.Open)
            return Refused(FromTrialCodes.HiringNotOpen);
        return new FromTrialCheck(true, null, binding, status.Status);
    }

    /// <summary>
    /// Links the hire relationship to the trial and carries the picture over. Safe to repeat and safe to run twice at once: the link is the claim of the
    /// trial (one hire per trial, enforced by the store), and the carry-over is finished only when every item is in, so a partial carry is done again by
    /// the next run. A trial already held by another hire is refused with <see cref="TrialAlreadyClaimedException"/>.
    /// </summary>
    public async Task<CarryOverReport> LinkAndCarryOverAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        FromTrialCheck check,
        CancellationToken cancellationToken,
        Guid? acquisitionIntentId = null
    )
    {
        if (!check.Ok || check.Binding is null)
            throw new ArgumentException("The trial check was refused.", nameof(check));
        var now = clock.GetUtcNow();
        var kind =
            check.TrialStatus == "ACTIVE"
                ? TrialHireLinkKinds.Conversion
                : TrialHireLinkKinds.Return;
        var added = await links.AddAsync(
            new TrialHireLink(
                tenantId,
                hireRelationshipId,
                check.Binding.TrialId,
                check.Binding.RelationshipId,
                kind,
                now,
                null,
                acquisitionIntentId
            ),
            cancellationToken
        );
        var own = await links.ByHireAsync(tenantId, hireRelationshipId, cancellationToken);
        if (own is null || own.TrialId != check.Binding.TrialId)
            throw new TrialAlreadyClaimedException(check.Binding.TrialId);
        if (added)
        {
            await funnel.TryRecordAsync(
                "hire_intent_created",
                null,
                "TRIAL_ENDING",
                cancellationToken
            );
            if (kind == TrialHireLinkKinds.Return)
                await funnel.TryRecordAsync(
                    "trial_returned",
                    null,
                    "TRIAL_ENDING",
                    cancellationToken
                );
        }
        var report = await CarryOverAsync(
            tenantId,
            check.Binding.RelationshipId,
            hireRelationshipId,
            cancellationToken
        );
        await CompleteCarryAsync(tenantId, hireRelationshipId, cancellationToken);
        return report;
    }

    private async Task CompleteCarryAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    )
    {
        if (
            await links.MarkCarryCompletedAsync(
                tenantId,
                hireRelationshipId,
                clock.GetUtcNow(),
                cancellationToken
            )
        )
            await funnel.TryRecordAsync("carry_over_done", null, null, cancellationToken);
    }

    /// <summary>Whether this hire's carry-over still has to finish (a link with no finished carry-over).</summary>
    public async Task<bool> CarryPendingAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    ) =>
        await links.ByHireAsync(tenantId, hireRelationshipId, cancellationToken)
            is { CarryCompletedAt: null };

    /// <summary>
    /// Finishes the carry-over of a hire whose earlier run stopped halfway. Keyed by the hire relationship; every item is carried once, so what was
    /// already in is left and only what is missing is added. Null when the hire has no link or its carry-over already finished.
    /// </summary>
    public async Task<CarryOverReport?> ResumeCarryOverAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    )
    {
        var link = await links.ByHireAsync(tenantId, hireRelationshipId, cancellationToken);
        if (link is null || link.CarryCompletedAt is not null)
            return null;
        var report = await CarryOverAsync(
            tenantId,
            link.TrialRelationshipId,
            hireRelationshipId,
            cancellationToken
        );
        await CompleteCarryAsync(tenantId, hireRelationshipId, cancellationToken);
        return report;
    }

    /// <summary>One sweep over the links whose carry-over is unfinished; a link that fails stays pending for the next sweep. Returns how many finished.</summary>
    public async Task<int> HealPendingAsync(int limit, CancellationToken cancellationToken)
    {
        var healed = 0;
        foreach (var link in await links.PendingCarryAsync(limit, cancellationToken))
            try
            {
                if (
                    await ResumeCarryOverAsync(
                        link.TenantId,
                        link.HireRelationshipId,
                        cancellationToken
                    )
                    is not null
                )
                    healed++;
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                Interlocked.Increment(ref healFailures);
            }
        return healed;
    }

    private int healFailures;

    /// <summary>How many carry-overs failed during sweeps since this process started, for the operator to read.</summary>
    public int HealFailures => Volatile.Read(ref healFailures);

    public async Task<CarryOverReport> CarryOverAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    )
    {
        var now = clock.GetUtcNow();
        var freshDays = (int)
            TrialEndHireSwitches.Number(
                configuration,
                FreshObservedDaysKey,
                DefaultFreshObservedDays
            );
        var copied = 0;
        var stale = 0;
        foreach (
            var fact in await facts.ListAsync(tenantId, trialRelationshipId, now, cancellationToken)
        )
        {
            if (fact.GoogleDerived)
                continue;
            if (fact.Provenance == "OBSERVED" && fact.ObservedAt < now.AddDays(-freshDays))
            {
                stale++;
                continue;
            }
            // The copy keeps the original provenance, evidence and date; only its place changes. The append is idempotent.
            await facts.AppendAsync(
                tenantId,
                hireRelationshipId,
                new ContextFact(
                    fact.Key,
                    fact.Provenance,
                    fact.Value,
                    fact.EvidenceRef,
                    fact.ObservedAt,
                    false,
                    fact.RetentionDays,
                    fact.ExpiresAt,
                    fact.SourceRef
                ),
                CarryWriter,
                now,
                cancellationToken
            );
            if (
                await carry.RecordAsync(
                    tenantId,
                    trialRelationshipId,
                    hireRelationshipId,
                    CarryOverKinds.Fact,
                    $"{fact.Key}:{fact.Provenance}:{fact.EvidenceRef}",
                    now,
                    cancellationToken
                )
            )
                copied++;
        }

        var previewCount = 0;
        foreach (
            var reference in await previews.RefsAsync(
                tenantId,
                trialRelationshipId,
                cancellationToken
            )
        )
            if (
                await carry.RecordAsync(
                    tenantId,
                    trialRelationshipId,
                    hireRelationshipId,
                    CarryOverKinds.Preview,
                    reference,
                    now,
                    cancellationToken
                )
            )
                previewCount++;

        var lessonCount = 0;
        foreach (
            var lesson in await ledger.LessonsAsync(
                new LedgerScope(tenantId, trialRelationshipId),
                cancellationToken
            )
        )
            if (
                await carry.RecordAsync(
                    tenantId,
                    trialRelationshipId,
                    hireRelationshipId,
                    CarryOverKinds.Lesson,
                    lesson.LessonId,
                    now,
                    cancellationToken
                )
            )
                lessonCount++;
        return new CarryOverReport(copied, previewCount, lessonCount, stale);
    }

    private static FromTrialCheck Refused(string code) => new(false, code, null, null);
}

/// <summary>Runs the carry-over sweep every five minutes while the Founder switch is on: a hire whose carry-over stopped halfway is finished without anyone asking. A failed run is retried at the next tick.</summary>
public sealed class TrialCarryOverHostedService(
    IServiceScopeFactory scopes,
    IConfiguration configuration,
    ILogger<TrialCarryOverHostedService> logger
) : BackgroundService
{
    private const int BatchSize = 50;

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromMinutes(5));
        do
        {
            if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.EndHireKey))
                continue;
            try
            {
                await using var scope = scopes.CreateAsyncScope();
                var healed = await scope
                    .ServiceProvider.GetRequiredService<TrialHireLinkService>()
                    .HealPendingAsync(BatchSize, stoppingToken);
                if (healed > 0)
                    logger.LogInformation(
                        "The trial carry-over sweep finished {Count} hires.",
                        healed
                    );
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger.LogError(exception, "The trial carry-over sweep failed; it is retried.");
            }
        } while (await timer.WaitForNextTickAsync(stoppingToken));
    }
}

/// <summary>Where the payment reference of a hire relationship's activation is read from.</summary>
public interface IHirePaymentReferenceLookup
{
    Task<string?> ForRelationshipAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    );
}

/// <summary>Reuses the delivered activation intent of the relationship; nothing is written.</summary>
public sealed class EfHirePaymentReferenceLookup(
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory
) : IHirePaymentReferenceLookup
{
    public async Task<string?> ForRelationshipAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        return await db
            .ActivationIntents.AsNoTracking()
            .Where(item => item.TenantId == tenantId && item.RelationshipId == hireRelationshipId)
            .OrderByDescending(item => item.CreatedAt)
            .Select(item => item.PaymentReference)
            .FirstOrDefaultAsync(cancellationToken);
    }
}

public sealed record HireStartView(
    Guid RelationshipId,
    bool Available,
    DateTimeOffset? HireStartedAt,
    string? HireStartedOn,
    string? Source,
    bool? FromTrial,
    JsonElement? OfferDisclosure,
    string? PlainMessage,
    string? ConfirmationMode = null
);

/// <summary>
/// The hire start date as billing recorded it: the payment provider's confirmation time, not the time of any call, with where that time came
/// from. A start that billing could only stamp with its own clock says so (SERVER_FALLBACK) and is never presented as the provider's.
/// </summary>
public sealed class HireStartService(
    IHirePaymentReferenceLookup payments,
    ITrialBillingReader billing
)
{
    public async Task<HireStartView> GetAsync(
        Guid tenantId,
        Guid hireRelationshipId,
        CancellationToken cancellationToken
    )
    {
        var reference = await payments.ForRelationshipAsync(
            tenantId,
            hireRelationshipId,
            cancellationToken
        );
        var start = reference is null
            ? null
            : await billing.GetHireStartAsync(reference, cancellationToken);
        if (start is null)
            return new HireStartView(
                hireRelationshipId,
                false,
                null,
                null,
                null,
                null,
                null,
                "Our start date is not ready yet. It will show here as soon as your payment is confirmed."
            );
        return new HireStartView(
            hireRelationshipId,
            true,
            start.HireStartedAt,
            start.HireStartedOn,
            start.Source,
            start.TrialId is not null,
            start.OfferDisclosure,
            start.Source switch
            {
                "PROVIDER" => null,
                "SIMULATED" =>
                    "This hire was started with a practice payment in a test environment. No money was taken.",
                _ =>
                    "We could not read the exact time your payment was confirmed, so this date is the time we recorded it.",
            },
            start.ConfirmationMode
        );
    }
}

/// <summary>
/// The funnel event <c>hire_paid</c> (WC220-R065), raised once when a hire's activation completes, for either confirmation mode. It is
/// derived from billing's hire-start record, so it is raised only when billing recorded the hire start; it carries no payment reference,
/// person or amount. A server-side event never breaks the activation that raised it.
/// </summary>
public sealed class HirePaidSignal(
    ITrialBillingReader billing,
    TrialFunnelService funnel,
    IConfiguration configuration
)
{
    public async Task<bool> TryEmitAsync(
        string paymentReference,
        CancellationToken cancellationToken
    )
    {
        try
        {
            if (!TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.FunnelKey))
                return false;
            var start = await billing.GetHireStartAsync(paymentReference, cancellationToken);
            if (start is null)
                return false;
            return await funnel.RecordAsync(
                "hire_paid",
                null,
                start.TrialId is null ? null : "TRIAL_ENDING",
                cancellationToken
            );
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return false;
        }
    }
}
