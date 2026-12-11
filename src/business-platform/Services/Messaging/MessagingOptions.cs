// Implements: architecture/reference/components/dma-executors-pack.md §7.5, §7.11 GX-MSG-R005, GX-MSG-R012, GX-MSG-R014 (WC219-R041, WC219-R048, WC219-R050)
// Constitutional basis: C-023, C-059, C-063

using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.Messaging;

/// <summary>
/// The settings of the messaging executor. <c>MessagingExecutor:Enabled</c> switches the executor and its sweep and is off by default; an
/// absent or unreadable value is off. The timings are code constants, not settings. No key, token or secret is part of it.
/// </summary>
public sealed record MessagingOptions(
    bool Enabled,
    string Environment,
    TimeSpan SweepInterval,
    TimeSpan ReconcileGiveUp,
    TimeSpan RateLimitRetryDelay,
    TimeSpan InFlightWindow
)
{
    public const string EnabledKey = "MessagingExecutor:Enabled";
    public const string SweepSecondsKey = "MessagingExecutor:SweepSeconds";

    public static MessagingOptions From(IConfiguration configuration, string? environmentName)
    {
        var seconds =
            int.TryParse(configuration[SweepSecondsKey], out var parsed) && parsed > 0
                ? parsed
                : 60;
        return new MessagingOptions(
            string.Equals(configuration[EnabledKey], "true", StringComparison.OrdinalIgnoreCase),
            (environmentName ?? string.Empty).Trim().ToLowerInvariant(),
            TimeSpan.FromSeconds(seconds),
            TimeSpan.FromHours(24),
            TimeSpan.FromSeconds(5),
            TimeSpan.FromMinutes(5)
        );
    }
}
