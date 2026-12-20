// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002
// Constitutional basis: C-001, C-059, C-063

using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.FounderViewAs;

/// <summary>
/// The Founder switch and the fixed terms of "View as customer" (WC222-R002). The switch is off unless the settings value or a Founder
/// runtime value says exactly true; with no value anywhere nothing changes for anyone.
/// </summary>
public static class FounderViewAsSwitch
{
    public const string Key = "founder_view_as_enabled";
    public const string ConfigurationKey = "FounderViewAs:Enabled";

    /// <summary>The request header that carries the view ticket. It is honoured only for a Founder, with the switch on, on GET and HEAD.</summary>
    public const string HeaderName = "x-waooaw-view-as";

    /// <summary>Added to every response served as a viewed customer so the web can tell a view from the Founder's own page.</summary>
    public const string ModeHeaderName = "x-waooaw-view-as-mode";

    public const string ReadOnlyMode = "read-only";

    public static readonly TimeSpan Lifetime = TimeSpan.FromMinutes(15);

    public static bool On(IConfiguration? configuration) =>
        string.Equals(configuration?[ConfigurationKey], "true", StringComparison.OrdinalIgnoreCase);
}

/// <summary>What a view ticket says: which Founder may use it, which customer registration it shows, and when it ends.</summary>
public sealed record ViewAsTicket(
    string FounderSubject,
    Guid RegistrationId,
    DateTimeOffset IssuedAt,
    DateTimeOffset ExpiresAt
);

/// <summary>
/// Issues and reads the signed, time-limited ticket of a view. The ticket is protected by the platform's data protection keys, so nobody
/// can write one, change the customer or extend the time; it names the Founder, so no other person can use it. It holds no customer data.
/// </summary>
public sealed class ViewAsTicketService(IDataProtectionProvider provider, TimeProvider clock)
{
    private const int MaximumLength = 1_024;
    private readonly IDataProtector _protector = provider.CreateProtector(
        "WAOOAW.FounderViewAs.Ticket.v1"
    );

    internal sealed record Payload(string Founder, Guid Registration, long Issued, long Expires);

    public (string Value, DateTimeOffset ExpiresAt) Issue(
        string founderSubject,
        Guid registrationId
    )
    {
        var now = clock.GetUtcNow();
        var expires = (now + FounderViewAsSwitch.Lifetime).ToUnixTimeSeconds();
        var json = JsonSerializer.Serialize(
            new Payload(founderSubject, registrationId, now.ToUnixTimeSeconds(), expires)
        );
        return (_protector.Protect(json), DateTimeOffset.FromUnixTimeSeconds(expires));
    }

    /// <summary>The ticket, or null when it is missing, changed, not ours or ended.</summary>
    public ViewAsTicket? Read(string? value)
    {
        if (string.IsNullOrWhiteSpace(value) || value.Length > MaximumLength)
            return null;
        try
        {
            var payload = JsonSerializer.Deserialize<Payload>(_protector.Unprotect(value));
            if (
                payload is null
                || string.IsNullOrWhiteSpace(payload.Founder)
                || payload.Registration == Guid.Empty
            )
                return null;
            var ticket = new ViewAsTicket(
                payload.Founder,
                payload.Registration,
                DateTimeOffset.FromUnixTimeSeconds(payload.Issued),
                DateTimeOffset.FromUnixTimeSeconds(payload.Expires)
            );
            return clock.GetUtcNow() < ticket.ExpiresAt ? ticket : null;
        }
        catch (Exception exception)
            when (exception
                    is CryptographicException
                        or JsonException
                        or FormatException
                        or ArgumentOutOfRangeException
            )
        {
            return null;
        }
    }
}
