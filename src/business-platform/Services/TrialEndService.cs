// Implements: work-contracts/WC-176-customer-journeys-registration-trial-hire-and-pages.md WC176-R011
// Constitutional basis: C-005, C-023, C-026, C-049, C-059, C-063

using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.TrialEndHire;

namespace Waooaw.BusinessPlatform.Services;

public sealed class TrialEndOptions
{
    public const string SectionName = "TrialEnd";

    public bool Enabled { get; set; } = true;

    /// <summary>How often the platform looks for trials that have ended.</summary>
    public int PollSeconds { get; set; } = 300;

    /// <summary>
    /// How long the customer is told their work and data are kept after a trial ends without a Hire. The Founder has not
    /// decided this period (WC-176 D6), so the value is conservative and changeable without a release. Nothing is deleted
    /// by the trial ending.
    /// </summary>
    public int RetentionDays { get; set; } = 90;
}

/// <summary>
/// Ends trials that have run out. The billing owner's status decides: only a trial it reports as EXPIRED ends here, so a
/// trial that was hired in the meantime, or whose status cannot be read, is left alone and looked at again next time.
/// Ending a trial raises one alert for the customer (once, whatever number of retries) and moves the relationship out of
/// the trial state, so the agent takes no new work; the customer's next step is to Hire. Nothing is deleted.
/// </summary>
public sealed class TrialEndService(
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory,
    IRelationshipTrialOwnerGateway owners,
    EmploymentRelationshipService relationships,
    AlertPolicyService alerts,
    IOptions<TrialEndOptions> options,
    TimeProvider clock,
    ILogger<TrialEndService> logger,
    IConfiguration? configuration = null,
    TrialRetentionService? retention = null,
    ITrialHireLinkStore? links = null
)
{
    public const string AlertCategory = "TRIAL";
    private const int BatchSize = 25;

    public static string AlertMeaning(int retentionDays) =>
        $"Your free trial has ended, so your agent has stopped taking new work. Hire your agent to keep it working. "
        + $"Your work and data are kept for {retentionDays} days.";

    /// <summary>
    /// The end of a trial in plain words in the shared-team voice (WC220-R031, R035): new work has stopped, what is kept and until when, and
    /// that hiring later is open. No countdown, no urgency, nothing hidden.
    /// </summary>
    public static string EndAlertMeaning(int retentionDays, DateTimeOffset retainUntil) =>
        "Our free trial has ended, so I have stopped taking new work. "
        + $"We keep what we learned and prepared for {retentionDays} days, until {retainUntil:yyyy-MM-dd}, "
        + "and you can hire me any time before then and I will carry on from where we are.";

    public async Task<int> EndDueTrialsAsync(CancellationToken ct)
    {
        var now = clock.GetUtcNow();
        // A hired trial leaves the trial state before its expiry, so it cannot crowd out an expired one below.
        var ended = await CloseLinkedConversionsAsync(ct);
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var due = await (
            from binding in db.RelationshipTrialBindings.AsNoTracking()
            join relationship in db.EmploymentRelationships.AsNoTracking()
                on new { binding.TenantId, binding.RelationshipId } equals new
                {
                    relationship.TenantId,
                    relationship.RelationshipId,
                }
            where
                binding.Status == "ACTIVE"
                && binding.TrialId != null
                && binding.ExpiresAt != null
                && binding.ExpiresAt <= now
                && relationship.State == EmploymentRelationshipState.TrialActive
            orderby binding.ExpiresAt
            select new
            {
                binding.TenantId,
                binding.RelationshipId,
                binding.CustomerId,
                TrialId = binding.TrialId!.Value,
                EndsAt = binding.ExpiresAt!.Value,
                relationship.InitiatingParticipantId,
            }
        )
            .Take(BatchSize)
            .ToListAsync(ct);

        var endHire = TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.EndHireKey);
        foreach (var item in due)
        {
            try
            {
                var status = await owners.GetWbeTrialStatusAsync(item.TenantId, item.TrialId, ct);
                // WC236-R005: a trial the customer hired is closed (no end-of-trial alert, no "ended without a hire"); it is never left asking Billing forever.
                if (status?.Status == "CONVERTED")
                {
                    if (
                        await CloseConvertedTrialAsync(
                            item.TenantId,
                            item.RelationshipId,
                            item.TrialId,
                            ct
                        )
                    )
                        ended++;
                    continue;
                }
                if (status?.Status != "EXPIRED")
                    continue;
                // Alert first: it is deduplicated, so a retry after a failed transition never repeats it.
                await alerts.RaiseAsync(
                    new AlertEvent(
                        AlertSources.BillingThreshold,
                        item.TenantId,
                        item.RelationshipId,
                        "TRIAL_ENDED",
                        "HIGH",
                        $"trial-{item.TrialId:N}",
                        endHire
                            ? EndAlertMeaning(
                                options.Value.RetentionDays,
                                item.EndsAt.AddDays(options.Value.RetentionDays)
                            )
                            : AlertMeaning(options.Value.RetentionDays),
                        AlertCategory,
                        "RELATIONSHIP"
                    ),
                    whatsAppConsent: false,
                    stopReceived: false,
                    ct
                );
                if (endHire && retention is not null)
                    await MarkRetentionAsync(
                        item.TenantId,
                        item.RelationshipId,
                        item.TrialId,
                        item.EndsAt,
                        ct
                    );
                var participant = await db
                    .RelationshipParticipants.AsNoTracking()
                    .Where(value =>
                        value.TenantId == item.TenantId
                        && value.RelationshipId == item.RelationshipId
                        && value.ParticipantId == item.InitiatingParticipantId
                        && value.Status == "ACTIVE"
                    )
                    .FirstOrDefaultAsync(ct);
                if (participant is null)
                {
                    logger.LogWarning(
                        "Trial {TrialId} ended but the relationship has no active customer participant to record the change.",
                        item.TrialId
                    );
                    continue;
                }
                await relationships.TransitionAsync(
                    item.TenantId,
                    item.RelationshipId,
                    participant.ParticipantId,
                    participant.Role,
                    EmploymentRelationshipState.Configuring,
                    Guid.NewGuid(),
                    explicitEmergencyRelease: false,
                    ct
                );
                ended++;
            }
            catch (Exception exception)
                when (exception
                        is IllegalRelationshipTransitionException
                            or ConstitutionalActionDeniedException
                            or DbUpdateException
                            or HttpRequestException
                )
            {
                logger.LogWarning(
                    exception,
                    "Trial {TrialId} could not be ended yet; it is retried.",
                    item.TrialId
                );
            }
        }
        return ended;
    }

    /// <summary>
    /// Closes the trial of a customer who hired (Billing reports CONVERTED): the trial relationship leaves the trial state, so it no longer holds
    /// advisory authority next to the hire, and its retention mark is written so the retention job decides what happens to its record. Safe to repeat.
    /// False when it could not be closed yet.
    /// </summary>
    public async Task<bool> CloseConvertedTrialAsync(
        Guid tenantId,
        Guid trialRelationshipId,
        Guid trialId,
        CancellationToken ct
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var relationship = await db
            .EmploymentRelationships.AsNoTracking()
            .SingleOrDefaultAsync(
                value => value.TenantId == tenantId && value.RelationshipId == trialRelationshipId,
                ct
            );
        if (relationship is null)
            return false;
        if (relationship.State == EmploymentRelationshipState.TrialActive)
        {
            var participant = await db
                .RelationshipParticipants.AsNoTracking()
                .Where(value =>
                    value.TenantId == tenantId
                    && value.RelationshipId == trialRelationshipId
                    && value.ParticipantId == relationship.InitiatingParticipantId
                    && value.Status == "ACTIVE"
                )
                .FirstOrDefaultAsync(ct);
            if (participant is null)
            {
                logger.LogWarning(
                    "Trial {TrialId} was hired but its relationship has no active customer participant to record the closing.",
                    trialId
                );
                return false;
            }
            await relationships.TransitionAsync(
                tenantId,
                trialRelationshipId,
                participant.ParticipantId,
                participant.Role,
                EmploymentRelationshipState.Configuring,
                Guid.NewGuid(),
                explicitEmergencyRelease: false,
                ct
            );
        }
        if (
            retention is not null
            && TrialEndHireSwitches.On(configuration, TrialEndHireSwitches.EndHireKey)
        )
            try
            {
                await retention.MarkConvertedAsync(
                    tenantId,
                    trialRelationshipId,
                    trialId,
                    clock.GetUtcNow(),
                    ct
                );
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger.LogWarning(
                    exception,
                    "Hired trial {TrialId} could not be marked for retention yet.",
                    trialId
                );
                return false;
            }
        return true;
    }

    // Trials linked to a hire that Billing has converted are closed at the next look, so a closing that failed at payment is retried.
    private async Task<int> CloseLinkedConversionsAsync(CancellationToken ct)
    {
        if (links is null)
            return 0;
        var now = clock.GetUtcNow();
        var recent = (await links.ListAsync(now.AddDays(-30), now.AddMinutes(1), ct))
            .Where(link => link.LinkKind == TrialHireLinkKinds.Conversion)
            .OrderByDescending(link => link.LinkedAt)
            .Take(100)
            .ToList();
        if (recent.Count == 0)
            return 0;
        await using var db = await dbFactory.CreateDbContextAsync(ct);
        var relationshipIds = recent.Select(link => link.TrialRelationshipId).ToArray();
        var open = (
            await db
                .EmploymentRelationships.AsNoTracking()
                .Where(value =>
                    relationshipIds.Contains(value.RelationshipId)
                    && value.State == EmploymentRelationshipState.TrialActive
                )
                .Select(value => new { value.TenantId, value.RelationshipId })
                .ToListAsync(ct)
        ).ToHashSet();
        var closed = 0;
        foreach (
            var link in recent
                .Where(candidate =>
                    open.Contains(
                        new { candidate.TenantId, RelationshipId = candidate.TrialRelationshipId }
                    )
                )
                .Take(BatchSize)
        )
        {
            try
            {
                var status = await owners.GetWbeTrialStatusAsync(link.TenantId, link.TrialId, ct);
                if (
                    status?.Status == "CONVERTED"
                    && await CloseConvertedTrialAsync(
                        link.TenantId,
                        link.TrialRelationshipId,
                        link.TrialId,
                        ct
                    )
                )
                    closed++;
            }
            catch (Exception exception)
                when (exception
                        is IllegalRelationshipTransitionException
                            or ConstitutionalActionDeniedException
                            or DbUpdateException
                            or HttpRequestException
                )
            {
                logger.LogWarning(
                    exception,
                    "Hired trial {TrialId} could not be closed yet; it is retried.",
                    link.TrialId
                );
            }
        }
        return closed;
    }

    // The mark is a record for the retention job; losing it must never stop the end of a trial, and it is written again at the next look.
    private async Task MarkRetentionAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid trialId,
        DateTimeOffset endsAt,
        CancellationToken ct
    )
    {
        try
        {
            await retention!.MarkEndedAsync(tenantId, relationshipId, trialId, endsAt, ct);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger.LogWarning(
                exception,
                "Trial {TrialId} could not be marked for retention yet.",
                trialId
            );
        }
    }
}

public sealed class TrialEndHostedService(
    IServiceScopeFactory scopes,
    IOptions<TrialEndOptions> options,
    ILogger<TrialEndHostedService> logger
) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        if (!options.Value.Enabled)
            return;
        using var timer = new PeriodicTimer(
            TimeSpan.FromSeconds(Math.Max(30, options.Value.PollSeconds))
        );
        do
        {
            try
            {
                await using var scope = scopes.CreateAsyncScope();
                await scope
                    .ServiceProvider.GetRequiredService<TrialEndService>()
                    .EndDueTrialsAsync(stoppingToken);
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                logger.LogError(exception, "Looking for ended trials failed; it is retried.");
            }
        } while (await timer.WaitForNextTickAsync(stoppingToken));
    }
}
