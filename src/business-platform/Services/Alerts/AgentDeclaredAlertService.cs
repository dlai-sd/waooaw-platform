// Implements: architecture/reference/components/dma-group-n-owner-notifications-build-pack.md §5 N1, §6, §10 (WC213-R049, WC213-R057, WC213-R059)
// Constitutional basis: C-001, C-023, C-049, C-059, C-063

using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.Alerts;

/// <summary>The switch for declared alerts. Off by default; read from <c>SkillEngine:AgentDeclaredAlertsEnabled</c>.</summary>
public sealed class AgentDeclaredAlertOptions
{
    public bool Enabled { get; init; }
}

public sealed class AlertDeclarationException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

public sealed record DeclareAlertContext(
    int WaitingCount = 0,
    int EstimatedMinutes = 0,
    string? Title = null,
    Ledger.CorrectionDisclosure? Correction = null
);

public sealed record DeclareAlertRequest(
    Guid TenantId,
    Guid RelationshipId,
    string Signal,
    string Severity,
    string Period,
    string Category,
    string DestinationSurface,
    string? DestinationSubjectId,
    DeclareAlertContext Context
);

/// <summary>The policy's answer. <c>Channels</c> are the channels the alert actually travels on now; the producer chose none.</summary>
public sealed record DeclareAlertResult(
    Guid? AlertId,
    string Class,
    IReadOnlyList<string> Channels,
    string WhatsAppDecision,
    bool Deduplicated
);

/// <summary>
/// Reads a declaration from the wire. A request that names a class, a channel or any delivery decision is refused outright
/// (<c>ALERT_CLASS_NOT_ALLOWED</c>); an unknown source or signal is refused (<c>ALERT_SOURCE_UNKNOWN</c>) and never guessed.
/// </summary>
public static partial class AlertDeclarationParser
{
    public const string ClassNotAllowed = "ALERT_CLASS_NOT_ALLOWED";
    public const string SourceUnknown = "ALERT_SOURCE_UNKNOWN";
    public const string RequestInvalid = "ALERT_REQUEST_INVALID";

    private static readonly IReadOnlySet<string> Forbidden = new HashSet<string>(
        [
            "class",
            "alertclass",
            "alert_class",
            "channel",
            "channels",
            "whatsappdecision",
            "whatsapp_decision",
            "delivery",
            "quiethours",
            "mute",
        ],
        StringComparer.OrdinalIgnoreCase
    );

    private static readonly IReadOnlySet<string> Allowed = new HashSet<string>(
        [
            "schemaVersion",
            "tenantId",
            "relationshipId",
            "source",
            "signal",
            "severity",
            "period",
            "category",
            "destinationSurface",
            "destinationSubjectId",
            "context",
        ],
        StringComparer.Ordinal
    );

    private static readonly IReadOnlySet<string> Severities = new HashSet<string>(
        ["INFO", "LOW", "WARNING", "MEDIUM", "HIGH", "CRITICAL"],
        StringComparer.Ordinal
    );

    [GeneratedRegex("^[A-Za-z0-9._:-]{1,64}$")]
    private static partial Regex PeriodPattern();

    [GeneratedRegex("^[A-Z][A-Z_]{2,31}$")]
    private static partial Regex SurfacePattern();

    public static DeclareAlertRequest Parse(JsonElement body)
    {
        if (body.ValueKind != JsonValueKind.Object)
            throw new AlertDeclarationException(RequestInvalid);
        RequireNoDeliveryChoice(body);
        foreach (var property in body.EnumerateObject())
            if (!Allowed.Contains(property.Name))
                throw new AlertDeclarationException(RequestInvalid);
        if (Text(body, "schemaVersion") != "1.0")
            throw new AlertDeclarationException(RequestInvalid);
        if (
            !Guid.TryParse(Text(body, "tenantId"), out var tenantId)
            || !Guid.TryParse(Text(body, "relationshipId"), out var relationshipId)
            || tenantId == Guid.Empty
            || relationshipId == Guid.Empty
        )
            throw new AlertDeclarationException(RequestInvalid);
        var source = Text(body, "source") ?? "";
        var signal = Text(body, "signal") ?? "";
        if (!AlertPolicy.IsKnownDeclaredSignal(source, signal))
            throw new AlertDeclarationException(SourceUnknown);
        var rule = AlertPolicy.DeclaredSignals[signal];
        var severity = Text(body, "severity") ?? "";
        var period = Text(body, "period") ?? "";
        var category = Text(body, "category");
        var surface = Text(body, "destinationSurface") ?? "ALERTS";
        var subject = Text(body, "destinationSubjectId");
        if (
            !Severities.Contains(severity)
            || !PeriodPattern().IsMatch(period)
            || (category is not null && category != rule.Category)
            || !SurfacePattern().IsMatch(surface)
            || (subject is not null && (subject.Length is 0 or > 120))
        )
            throw new AlertDeclarationException(RequestInvalid);
        return new DeclareAlertRequest(
            tenantId,
            relationshipId,
            signal,
            severity,
            period,
            rule.Category,
            surface,
            subject,
            ParseContext(body)
        );
    }

    private static void RequireNoDeliveryChoice(JsonElement element)
    {
        foreach (var property in element.EnumerateObject())
        {
            if (Forbidden.Contains(property.Name))
                throw new AlertDeclarationException(ClassNotAllowed);
            if (property.Value.ValueKind == JsonValueKind.Object)
                RequireNoDeliveryChoice(property.Value);
        }
    }

    private static DeclareAlertContext ParseContext(JsonElement body)
    {
        if (
            !body.TryGetProperty("context", out var context)
            || context.ValueKind == JsonValueKind.Null
        )
            return new DeclareAlertContext();
        if (context.ValueKind != JsonValueKind.Object)
            throw new AlertDeclarationException(RequestInvalid);
        var waiting = 0;
        var minutes = 0;
        string? title = null;
        foreach (var property in context.EnumerateObject())
        {
            switch (property.Name)
            {
                case "waitingCount"
                    when property.Value.TryGetInt32(out waiting) && waiting is >= 0 and <= 1000:
                    break;
                case "estimatedMinutes"
                    when property.Value.TryGetInt32(out minutes) && minutes is >= 0 and <= 600:
                    break;
                case "title"
                    when property.Value.ValueKind == JsonValueKind.String
                        && property.Value.GetString() is { Length: > 0 and <= 60 } value:
                    title = value;
                    break;
                default:
                    throw new AlertDeclarationException(RequestInvalid);
            }
        }
        return new DeclareAlertContext(waiting, minutes, title);
    }

    private static string? Text(JsonElement body, string name) =>
        body.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;
}

/// <summary>The delivery events of the alert's life as the timeline names them (N5). A failed WhatsApp send leaves the portal delivery in place.</summary>
public static class AlertDeliveryEvents
{
    public const string Delivered = "alert.delivered";
    public const string Read = "alert.read";
    public const string Failed = "alert.failed";

    public static string NameOf(AlertDelivery delivery) =>
        delivery.Outcome switch
        {
            "FAILED" => Failed,
            "ACKNOWLEDGED" => Read,
            _ => Delivered,
        };
}

/// <summary>
/// The one entry for an agent-declared alert. It checks the declaration against the policy table, composes the body in the
/// owner's language, and raises the alert through <see cref="AlertPolicyService"/>. Class, channels and the WhatsApp decision
/// are the policy's. A repeated declaration for the same dedup key returns the same alert; a changed approval digest updates
/// that alert's text instead of raising a second message.
/// </summary>
public sealed class AgentDeclaredAlertService(
    AlertPolicyService policy,
    ApprovalDigestBuilder digests,
    IOwnerLanguageSource languages,
    IDbContextFactory<EmploymentRelationshipDbContext> dbFactory,
    IOptions<AgentDeclaredAlertOptions> options,
    TimeProvider clock,
    IConfiguration? configuration = null,
    Context.ContextFactWriter? facts = null
)
{
    private static readonly TimeSpan ServiceWindow = TimeSpan.FromHours(24);

    /// <summary>
    /// A goal-engagement message: an in-app alert the runtime asks to raise when it decides to start a conversation about a goal. Idempotent on the engagement key;
    /// it never travels by WhatsApp or any other channel, a muted NUDGE category suppresses it, and the cancel-nudges barrier closes it. Raising it grants no
    /// authority to execute work, commit the customer or spend. The structured detail is kept as the platform's own observed fact under the same key.
    /// </summary>
    public async Task<DeclareAlertResult> DeclareGoalEngagementAsync(
        GoalEngagementDeclaration declaration,
        CancellationToken cancellationToken
    )
    {
        if (configuration is null || !EngagementSwitches.On(configuration))
            throw new AlertDeclarationException("not_enabled");
        var outcome = await policy.RaiseAsync(
            new AlertEvent(
                AlertSources.GoalEngagement,
                declaration.TenantId,
                declaration.RelationshipId,
                AlertSignals.Nudge,
                declaration.Severity,
                declaration.Key,
                declaration.Body,
                "NUDGE",
                declaration.DestinationSurface,
                declaration.GoalRef
            ),
            false,
            false,
            cancellationToken
        );
        if (outcome.AlertId is not null && facts is not null)
            await facts.RecordAsync(
                Context.ContextWriter.Platform,
                new Context.ContextScope(declaration.TenantId, declaration.RelationshipId),
                EngagementRecord.FactKey(declaration.Key),
                Context.ContextProvenance.Observed,
                JsonSerializer.SerializeToElement(
                    new
                    {
                        goalId = declaration.GoalRef,
                        key = declaration.Key,
                        state = declaration.State,
                        nextKind = declaration.NextKind,
                        nextSkill = declaration.NextSkill,
                        evidenceValue = declaration.EvidenceValue,
                    }
                ),
                "alert:" + declaration.Key,
                retentionDays: EngagementRecord.RetentionDays,
                ct: cancellationToken
            );
        return new DeclareAlertResult(
            outcome.AlertId,
            outcome.AlertClass,
            outcome.AlertId is null && !outcome.Folded ? [] : ["portal"],
            outcome.WhatsAppDecision,
            outcome.Folded
        );
    }

    public async Task<DeclareAlertResult> DeclareAsync(
        DeclareAlertRequest request,
        CancellationToken cancellationToken
    )
    {
        if (!options.Value.Enabled)
            throw new AlertDeclarationException("ALERT_DECLARATIONS_DISABLED");
        if (!AlertPolicy.IsKnownDeclaredSignal(AlertSources.AgentDeclared, request.Signal))
            throw new AlertDeclarationException(AlertDeclarationParser.SourceUnknown);
        var body = await ComposeAsync(request, cancellationToken);
        var (consent, stopped, outside) = await ContactAsync(request.TenantId, cancellationToken);
        var outcome = await policy.RaiseAsync(
            new AlertEvent(
                AlertSources.AgentDeclared,
                request.TenantId,
                request.RelationshipId,
                request.Signal,
                request.Severity,
                request.Period,
                body,
                request.Category,
                request.DestinationSurface,
                request.DestinationSubjectId,
                outside
            ),
            consent,
            stopped,
            cancellationToken
        );
        if (
            outcome is { Folded: true, AlertId: { } alertId }
            && request.Signal == AlertSignals.ApprovalsWaiting
        )
            await UpdateBodyAsync(request.TenantId, alertId, body, cancellationToken);
        var channels = new List<string> { "portal" };
        if (outcome.WhatsAppDecision is WhatsAppDecisions.Send or WhatsAppDecisions.SendUncounted)
            channels.Add("whatsapp");
        return new DeclareAlertResult(
            outcome.AlertId,
            outcome.AlertClass,
            channels,
            outcome.WhatsAppDecision,
            outcome.Folded
        );
    }

    /// <summary>
    /// WC220-R054: an Emergency Stop, a skill kill switch or the planner switch cancels the chase. Every unread nudge the agent declared for this
    /// relationship is closed so the owner is not chased again; nothing else is touched and no message is sent. It is never gated by the
    /// declaration switch, because stopping must always work. Returns how many were closed.
    /// </summary>
    public async Task<int> CancelNudgesAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        var open = await db
            .CustomerAlerts.Where(alert =>
                alert.TenantId == tenantId
                && alert.RelationshipId == relationshipId
                && alert.Category == "NUDGE"
                && alert.Source == AlertSources.AgentDeclared
                && alert.ReadState == "UNREAD"
            )
            .ToListAsync(cancellationToken);
        foreach (var alert in open)
        {
            alert.ReadState = "ACKNOWLEDGED";
            alert.Version += 1;
        }
        if (open.Count > 0)
            await db.SaveChangesAsync(cancellationToken);
        return open.Count;
    }

    private async Task<string> ComposeAsync(
        DeclareAlertRequest request,
        CancellationToken cancellationToken
    )
    {
        if (request.Signal == AlertSignals.ApprovalsWaiting)
        {
            var digest =
                await digests.BuildAsync(
                    request.TenantId,
                    request.RelationshipId,
                    request.Period,
                    cancellationToken
                ) ?? throw new AlertDeclarationException("ALERT_NOTHING_WAITING");
            return digest.Body.Text;
        }
        var language = await languages.GetAsync(
            request.TenantId,
            request.RelationshipId,
            cancellationToken
        );
        return AlertBodyComposer
            .Compose(
                new AlertBodyInput(
                    request.Signal,
                    language,
                    Items: request.Context.Title is { } title
                        ? new[] { new AlertBodyItem(title) }
                        : null,
                    Correction: request.Context.Correction
                )
            )
            .Text;
    }

    private async Task UpdateBodyAsync(
        Guid tenantId,
        Guid alertId,
        string body,
        CancellationToken cancellationToken
    )
    {
        await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
        var alert = await db.CustomerAlerts.SingleOrDefaultAsync(
            value => value.TenantId == tenantId && value.AlertId == alertId,
            cancellationToken
        );
        var meaning = body.Length > 240 ? body[..240] : body;
        if (alert is null || alert.DueMeaning == meaning)
            return;
        db.Entry(alert).Property(value => value.DueMeaning).CurrentValue = meaning;
        alert.ReadState = "UNREAD";
        alert.Version += 1;
        await db.SaveChangesAsync(cancellationToken);
    }

    // The same WhatsApp consent, STOP and 24-hour window reading as the operation alerts (WC196-R005).
    private async Task<(bool Consent, bool Stopped, bool OutsideWindow)> ContactAsync(
        Guid tenantId,
        CancellationToken cancellationToken
    )
    {
        try
        {
            await using var db = await dbFactory.CreateDbContextAsync(cancellationToken);
            var contacts = await db
                .WhatsAppJourneyContacts.AsNoTracking()
                .Where(contact => contact.TenantId == tenantId)
                .ToListAsync(cancellationToken);
            var active = contacts
                .Where(contact => contact.OptedOutAt is null)
                .OrderByDescending(contact => contact.LastInboundAt)
                .FirstOrDefault();
            if (active is null)
                return (false, contacts.Count > 0, false);
            return (true, false, clock.GetUtcNow() - active.LastInboundAt > ServiceWindow);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return (false, false, false);
        }
    }
}
