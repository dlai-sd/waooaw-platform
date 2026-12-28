// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §12 GK-R014, GK-R015 (WC216-R046, WC216-R047, WC216-R049)
// Constitutional basis: C-001, C-005, C-023, C-059, C-063, FD-22, FD-23, FD-24

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.AgentOperation;

/// <summary>Configuration key <c>Scheduler:Enabled</c>; absent means off. Off: no slot proposal is written and publish-due answers as if it did not exist.</summary>
public sealed record SchedulerOptions(bool Enabled)
{
    public const string EnabledKey = "Scheduler:Enabled";

    public static SchedulerOptions From(IConfiguration configuration) =>
        new(string.Equals(configuration[EnabledKey], "true", StringComparison.OrdinalIgnoreCase));
}

/// <summary>The only actor name the scheduler's calls carry. It can propose a slot and trigger a publish; it can never approve or confirm.</summary>
public static class SchedulerActor
{
    public const string Name = "SCHEDULER";

    /// <summary>True for a call made as the scheduler: its name and no participant, so no person's authority is borrowed.</summary>
    public static bool Is(OperationCaller caller) =>
        caller.ParticipantId == Guid.Empty
        && string.Equals(caller.Actor, Name, StringComparison.Ordinal);
}

/// <summary>Why the planner placed a slot where it did (pack K section 5.2); data the owner reads, never a number or a window.</summary>
public static class SlotPlannerReasons
{
    public const string None = "NONE";
    public const string QuietWindow = "QUIET_WINDOW";
    public const string CapReached = "CAP_REACHED";
    public const string Conflict = "CONFLICT";

    public static readonly IReadOnlySet<string> All = new HashSet<string>(StringComparer.Ordinal)
    {
        None,
        QuietWindow,
        CapReached,
        Conflict,
    };
}

/// <summary>One slot the planner chose for an approved version. The platform writes it as a proposal the owner must confirm.</summary>
public sealed record SlotProposal(
    Guid ContentId,
    int ContentVersion,
    string PlatformId,
    DateOnly Date,
    string? PlannerReason
);

/// <summary><c>State</c> is <c>PUBLISHED</c> or <c>REFUSED</c>; a refusal carries the reason code and nothing was posted.</summary>
public sealed record PublishDueResult(string State, string? Code, string? ReceiptRef)
{
    public const string Published = "PUBLISHED";
    public const string Refused = "REFUSED";
}

/// <summary>The reason codes publish-due gives the scheduler; each is an existing refusal of the owner's publish, named for the workflow.</summary>
public static class PublishDueCodes
{
    public const string NotApproved = "NOT_APPROVED";
    public const string PublishAuthorityMissing = "PUBLISH_AUTHORITY_MISSING";
    public const string NotConnected = "NOT_CONNECTED";
    public const string SandboxOnly = "SANDBOX_ONLY";
    public const string ScopeNotConfirmed = "SCOPE_NOT_CONFIRMED";
    public const string ScopeTargetChanged = "SCOPE_TARGET_CHANGED";
    public const string EvidenceRefused = "EVIDENCE_REFUSED";
    public const string Stopped = "STOPPED";
    public const string GateBlocked = "GATE_BLOCKED";
    public const string NotFound = "ITEM_NOT_FOUND";
    public const string PublishFailed = "PUBLISH_FAILED";
    public const string NotDue = "SLOT_NOT_DUE";

    public static string Of(AgentOperationException failure) =>
        failure.Status >= 500
            ? PublishFailed
            : failure.Code switch
            {
                AgentOperationCodes.NotApproved => NotApproved,
                AgentOperationCodes.PublishAuthorityMissing => PublishAuthorityMissing,
                AgentOperationCodes.NotConnected => NotConnected,
                AgentOperationCodes.SandboxOnly => SandboxOnly,
                SlotProposalCodes.NotConfirmed => ScopeNotConfirmed,
                AgentOperationCodes.ScopeTargetChanged => ScopeTargetChanged,
                PublishGuardCodes.EvidenceRefused => EvidenceRefused,
                AgentOperationCodes.Stopped => Stopped,
                AgentOperationCodes.GateBlocked => GateBlocked,
                AgentOperationCodes.NotFound => NotFound,
                AgentOperationCodes.SlotNotDue => NotDue,
                _ => failure.Code,
            };
}

public static class SlotProposalCodes
{
    public const string NotConfirmed = "OPERATION_SLOT_NOT_CONFIRMED";
}

/// <summary>The scheduler's slot proposal and publish-due, behind <c>Scheduler:Enabled</c> (default off).</summary>
public static class Wc216P4Registration
{
    public static IServiceCollection AddWc216SlotsAndPublishDue(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton(SchedulerOptions.From(configuration));
        return services;
    }
}
