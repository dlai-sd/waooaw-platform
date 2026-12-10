// Implements: architecture/reference/components/dma-group-f-approvals-build-pack.md §5 F3, F4, §8, §9 GF-R007, GF-R008 (WC213-R062, WC213-R063)
// Constitutional basis: C-023, C-059, C-063, ADR-046, ADR-058

using System.Globalization;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Hosting;

namespace Waooaw.BusinessPlatform.Services.RealWork;

public sealed class ApprovalWindowNotConfiguredException(string message)
    : InvalidOperationException(message);

/// <summary>
/// How long an approval stays good, read from the environment's settings (<c>SkillEngine:ApprovalWindowHours</c> for the 24-hour
/// class and <c>SkillEngine:ApprovalLongWindowHours</c> for briefs and calendars). A setting that is missing or outside
/// 1 to 168 hours throws: nothing falls back to a built-in number (ADR-058, settings policy S5).
/// </summary>
public sealed class ApprovalWindowOptions
{
    public const string HoursKey = "SkillEngine:ApprovalWindowHours";
    public const string ExtendedHoursKey = "SkillEngine:ApprovalLongWindowHours";
    public const string ExpiryKey = "SkillEngine:ApprovalExpiryEnabled";
    public const int MinimumHours = 1;
    public const int MaximumHours = 168;

    private static readonly IReadOnlySet<string> ExtendedKinds = new HashSet<string>(
        ["CAMPAIGN_BRIEF", "PLAN_NODE"],
        StringComparer.Ordinal
    );

    private ApprovalWindowOptions(int hours, int extendedHours)
    {
        Hours = hours;
        ExtendedHours = extendedHours;
    }

    public int Hours { get; }
    public int ExtendedHours { get; }

    public static ApprovalWindowOptions From(IConfiguration configuration) =>
        new(Read(configuration, HoursKey), Read(configuration, ExtendedHoursKey));

    /// <summary>An environment that declares the expiry switch is a deployed one and must carry both windows.</summary>
    public static bool IsDeclared(IConfiguration configuration) =>
        configuration[ExpiryKey] is not null;

    public TimeSpan WindowFor(string artifactType) =>
        TimeSpan.FromHours(ExtendedKinds.Contains(artifactType) ? ExtendedHours : Hours);

    private static int Read(IConfiguration configuration, string key)
    {
        var text = configuration[key];
        if (
            text is null
            || !int.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out var hours)
            || hours is < MinimumHours or > MaximumHours
        )
            throw new ApprovalWindowNotConfiguredException(
                $"{key} must be a whole number of hours from {MinimumHours} to {MaximumHours}; the approval window has no built-in default."
            );
        return hours;
    }
}

/// <summary>Fails start-up, loudly, when an environment that declares the approval settings left a window out.</summary>
public sealed class ApprovalWindowStartupCheck(IConfiguration configuration) : IHostedService
{
    public Task StartAsync(CancellationToken cancellationToken)
    {
        if (ApprovalWindowOptions.IsDeclared(configuration))
            ApprovalWindowOptions.From(configuration);
        return Task.CompletedTask;
    }

    public Task StopAsync(CancellationToken cancellationToken) => Task.CompletedTask;
}

/// <summary>What the dispatcher is told: an owner decision was recorded for this exact artifact version.</summary>
public sealed record ApprovalDecidedNotice(
    Guid TenantId,
    Guid RelationshipId,
    Guid ArtifactId,
    string ArtifactDigest,
    string Decision,
    Guid EvidenceId,
    DateTimeOffset DecidedAt
)
{
    public const string EventName = "approval.decided";
}

/// <summary>The signed push to the runtime. It returns false (or throws) when the runtime could not be reached.</summary>
public interface IApprovalDecidedPublisher
{
    Task<bool> PublishAsync(ApprovalDecidedNotice notice, CancellationToken cancellationToken);
}

/// <summary>No push route is wired yet: the runtime's polling picks every decision up from the timeline within its interval.</summary>
public sealed class UnconfiguredApprovalDecidedPublisher : IApprovalDecidedPublisher
{
    public Task<bool> PublishAsync(
        ApprovalDecidedNotice notice,
        CancellationToken cancellationToken
    ) => Task.FromResult(false);
}

/// <summary>
/// Pushes <c>approval.decided</c> with a bounded retry. A failure is never raised to the owner's act: the decision stands and
/// the runtime's polling fallback dispatches it, once.
/// </summary>
public sealed class ApprovalDecidedNotifier(
    IApprovalDecidedPublisher publisher,
    Func<TimeSpan, CancellationToken, Task>? delay = null,
    int attempts = 3
)
{
    private static readonly TimeSpan Backoff = TimeSpan.FromMilliseconds(200);
    private readonly Func<TimeSpan, CancellationToken, Task> _delay =
        delay ?? ((span, token) => Task.Delay(span, token));

    public async Task<bool> NotifyAsync(
        ApprovalDecidedNotice notice,
        CancellationToken cancellationToken
    )
    {
        for (var attempt = 1; attempt <= Math.Max(1, attempts); attempt++)
        {
            try
            {
                if (await publisher.PublishAsync(notice, cancellationToken))
                    return true;
            }
            catch (Exception exception) when (exception is not OperationCanceledException)
            {
                // The polling fallback covers a push that never lands.
            }
            if (attempt < attempts)
                await _delay(Backoff * attempt, cancellationToken);
        }
        return false;
    }

    /// <summary>Starts the push without holding the owner's decision on it.</summary>
    public void Dispatch(ApprovalDecidedNotice notice) =>
        _ = Task.Run(() => NotifyAsync(notice, CancellationToken.None));
}
