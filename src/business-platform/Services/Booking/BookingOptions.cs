// Implements: architecture/reference/components/dma-executors-pack.md §6.5, §6.6 check 4, §6.11 GX-BKP-R009 (WC217-R054)
// Implements: src/billing-engine/payment/money_mode.py (the pattern: a mode that disagrees with the environment stops start-up)
// Constitutional basis: C-023, C-059, C-063, C-088

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Hosting;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// The settings of the booking and payment executor, every one off or empty by default. <c>BookingExecutor:Enabled</c> switches the
/// executor, the receiver and the sweep; <c>BookingExecutor:GatewayMode</c> is <c>TEST</c> or <c>LIVE</c> and is read only while the
/// executor is on. No key, secret or webhook secret is part of it.
/// </summary>
public sealed record BookingOptions(
    bool Enabled,
    string Environment,
    string GatewayMode,
    TimeSpan SweepInterval
)
{
    public const string EnabledKey = "BookingExecutor:Enabled";
    public const string GatewayModeKey = "BookingExecutor:GatewayMode";
    public const string SweepSecondsKey = "BookingExecutor:SweepSeconds";

    public static BookingOptions From(IConfiguration configuration, string? environmentName)
    {
        var seconds =
            int.TryParse(configuration[SweepSecondsKey], out var parsed) && parsed > 0
                ? parsed
                : 60;
        return new BookingOptions(
            string.Equals(configuration[EnabledKey], "true", StringComparison.OrdinalIgnoreCase),
            (environmentName ?? string.Empty).Trim().ToLowerInvariant(),
            (configuration[GatewayModeKey] ?? string.Empty).Trim().ToUpperInvariant(),
            TimeSpan.FromSeconds(seconds)
        );
    }
}

public sealed class PaymentGatewayModeException(string code) : InvalidOperationException(code)
{
    public string Code { get; } = code;
}

/// <summary>
/// The gateway mode must agree with the environment and with the provider client: live only in production, test everywhere else, and the
/// connected provider in the same mode (pattern of <c>money_mode.py</c>). An absent or unreadable mode is a mismatch, never a default.
/// </summary>
public static class PaymentGatewayModeCheck
{
    public const string Test = "TEST";
    public const string Live = "LIVE";

    /// <summary>The code of the first disagreement, or null when environment, configured mode and provider mode agree.</summary>
    public static string? Evaluate(string environment, string configuredMode, string providerMode)
    {
        if (configuredMode is not (Test or Live))
            return BookingCodes.GatewayModeUnknown;
        var production = string.Equals(
            environment,
            "production",
            StringComparison.OrdinalIgnoreCase
        );
        if (production != (configuredMode == Live))
            return BookingCodes.GatewayModeEnvironmentMismatch;
        return string.Equals(providerMode, configuredMode, StringComparison.Ordinal)
            ? null
            : BookingCodes.GatewayProviderModeMismatch;
    }

    public static void Require(string environment, string configuredMode, string providerMode)
    {
        if (Evaluate(environment, configuredMode, providerMode) is { } code)
            throw new PaymentGatewayModeException(code);
    }
}

/// <summary>Checked once at start-up while the executor is on: a mismatch stops the host from starting, so a test charge never reaches production and a live charge never reaches a test environment.</summary>
public sealed class BookingStartupCheck(BookingOptions options, IPaymentProviderClient client)
    : IHostedService
{
    public Task StartAsync(CancellationToken cancellationToken)
    {
        if (options.Enabled)
            PaymentGatewayModeCheck.Require(options.Environment, options.GatewayMode, client.Mode);
        return Task.CompletedTask;
    }

    public Task StopAsync(CancellationToken cancellationToken) => Task.CompletedTask;
}
