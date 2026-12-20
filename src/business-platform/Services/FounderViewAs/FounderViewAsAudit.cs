// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.FounderViewAs;

/// <summary>
/// One audit record of "View as customer". It names who acted and which customer was viewed, the method and the path (never the query or a
/// body), and the outcome. It never holds a name, a contact detail, a token, a ticket or any content of the customer.
/// </summary>
/// <param name="Event">started, ended, request or refused.</param>
/// <param name="ActorId">The Founder's subject; for a refusal, the subject of whoever asked.</param>
/// <param name="RegistrationId">The viewed customer registration, when it is known.</param>
/// <param name="AccountId">The viewed customer account, once it is resolved.</param>
/// <param name="Method">The HTTP method of the request (POST for a start, DELETE for an end).</param>
/// <param name="Route">The request path, at most 200 characters.</param>
/// <param name="Outcome">allowed, or the refusal code.</param>
public sealed record ViewAsAuditRecord(
    string Event,
    string? ActorId,
    Guid? RegistrationId,
    Guid? AccountId,
    string Method,
    string? Route,
    string Outcome,
    DateTimeOffset At
)
{
    public const string Started = "started";
    public const string Ended = "ended";
    public const string Request = "request";
    public const string Refused = "refused";
    public const string Allowed = "allowed";
    public const int MaximumRouteLength = 200;

    public static string? RouteOf(PathString path) =>
        path.HasValue ? path.Value![..Math.Min(path.Value.Length, MaximumRouteLength)] : null;
}

public interface IViewAsAudit
{
    void Record(ViewAsAuditRecord record);
}

/// <summary>
/// The audit goes to the structured log under one event id, as the other Founder reads do, so it reaches the platform log store with the
/// request's trace. A write that fails never changes the answer of the view: the view is refused when it cannot be audited.
/// </summary>
public sealed class LoggingViewAsAudit(ILogger<LoggingViewAsAudit> logger) : IViewAsAudit
{
    private static readonly EventId AuditEvent = new(2220, "FounderViewAsAudit");

    public void Record(ViewAsAuditRecord record) =>
        logger.LogInformation(
            AuditEvent,
            "Founder view as customer: {Event} actor={ActorId} registration={RegistrationId} account={AccountId} "
                + "method={Method} route={Route} outcome={Outcome} at={At}",
            record.Event,
            record.ActorId,
            record.RegistrationId,
            record.AccountId,
            record.Method,
            record.Route,
            record.Outcome,
            record.At
        );
}
