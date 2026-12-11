// Implements: architecture/reference/components/dma-executors-pack.md §4.4 (facts 3 and 4), §4.8, §4.11 GX-EML-R006, GX-EML-R009, GX-EML-R012 (WC219-R028, WC219-R031, WC219-R034)
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.Email;

/// <summary>
/// Signs and checks the unsubscribe token. The key never leaves the implementation: nothing here returns or accepts one, so no member
/// of the email interfaces can carry a secret.
/// </summary>
public interface IEmailLinkSigner
{
    /// <summary>The signature of the payload; null when no signing secret is configured, so no link is issued.</summary>
    string? Sign(string payload);

    bool Verify(string payload, string? signature);
}

/// <summary>Checks the provider's signature over the raw body of a bounce or complaint event; false for an absent secret or signature.</summary>
public interface IEmailEventVerifier
{
    bool Verify(byte[] rawBody, string? signature);
}

internal static class EmailHmac
{
    public static string? Hex(string? secret, byte[] data) =>
        string.IsNullOrEmpty(secret)
            ? null
            : Convert.ToHexStringLower(HMACSHA256.HashData(Encoding.UTF8.GetBytes(secret), data));

    public static bool Matches(string? expected, string? signature) =>
        expected is not null
        && !string.IsNullOrWhiteSpace(signature)
        && CryptographicOperations.FixedTimeEquals(
            Encoding.ASCII.GetBytes(expected),
            Encoding.ASCII.GetBytes(signature.Trim().ToLowerInvariant())
        );
}

/// <summary>HMAC-SHA256 with the platform's own unsubscribe secret, read from configuration at the moment of use and never held.</summary>
public sealed class ConfiguredEmailLinkSigner(IConfiguration configuration) : IEmailLinkSigner
{
    public const string SecretSetting = "EmailExecutor:UnsubscribeSecret";

    public string? Sign(string payload) =>
        EmailHmac.Hex(configuration[SecretSetting], Encoding.UTF8.GetBytes(payload));

    public bool Verify(string payload, string? signature) =>
        EmailHmac.Matches(Sign(payload), signature);
}

/// <summary>
/// HMAC-SHA256 over the raw body. There is no setting that turns the check off in any environment (the hire flow's bypass is not copied).
/// The header name and shape are the provider's and are unverified until it confirms them in writing (pack 4.4 fact 4).
/// </summary>
public sealed class ConfiguredEmailEventVerifier(IConfiguration configuration) : IEmailEventVerifier
{
    public const string SecretSetting = "EmailExecutor:EventSecret";

    public bool Verify(byte[] rawBody, string? signature) =>
        EmailHmac.Matches(EmailHmac.Hex(configuration[SecretSetting], rawBody), signature);
}

/// <summary>Who a valid unsubscribe token is for: the tenant, the relationship and the contact, as opaque references.</summary>
public sealed record EmailUnsubscribeClaim(Guid TenantId, Guid RelationshipId, string ContactId);

/// <summary>
/// The signed, per-recipient unsubscribe token (pack 4.4 fact 3, GX-EML-R006). It carries references only, no address; it does not expire,
/// because an unsubscribe link in an old email must keep working. A token whose signature fails, or that is malformed, reads as null.
/// </summary>
public sealed class EmailUnsubscribeTokens(IEmailLinkSigner signer)
{
    private const string Version = "u1";

    public string? Issue(Guid tenantId, Guid relationshipId, string contactId)
    {
        if (!EmailRendering.IsValidReference(contactId))
            return null;
        var payload = $"{Version}|{tenantId:N}|{relationshipId:N}|{contactId}";
        var signature = signer.Sign(payload);
        return signature is null ? null : $"{Encode(payload)}.{signature}";
    }

    public EmailUnsubscribeClaim? Read(string? token)
    {
        var dot = token?.IndexOf('.') ?? -1;
        if (token is null || dot <= 0 || token.Length > 512)
            return null;
        string payload;
        try
        {
            payload = Encoding.UTF8.GetString(Convert.FromBase64String(Pad(token[..dot])));
        }
        catch (FormatException)
        {
            return null;
        }
        if (!signer.Verify(payload, token[(dot + 1)..]))
            return null;
        var parts = payload.Split('|');
        return
            parts is [Version, var tenant, var relationship, var contact]
            && Guid.TryParseExact(tenant, "N", out var tenantId)
            && Guid.TryParseExact(relationship, "N", out var relationshipId)
            && EmailRendering.IsValidReference(contact)
            ? new EmailUnsubscribeClaim(tenantId, relationshipId, contact)
            : null;
    }

    private static string Encode(string payload) =>
        Convert
            .ToBase64String(Encoding.UTF8.GetBytes(payload))
            .TrimEnd('=')
            .Replace('+', '-')
            .Replace('/', '_');

    private static string Pad(string value)
    {
        var text = value.Replace('-', '+').Replace('_', '/');
        return text.PadRight(text.Length + ((4 - (text.Length % 4)) % 4), '=');
    }
}

/// <summary>The unsubscribe link of one recipient; null while no signing secret or no https base URL is configured, and then nothing is sent.</summary>
public sealed class EmailUnsubscribeLinks(EmailOptions options, EmailUnsubscribeTokens tokens)
{
    public string? UrlFor(Guid tenantId, Guid relationshipId, string contactId)
    {
        if (
            !Uri.TryCreate(options.UnsubscribeBaseUrl, UriKind.Absolute, out var baseUri)
            || baseUri.Scheme != Uri.UriSchemeHttps
        )
            return null;
        return tokens.Issue(tenantId, relationshipId, contactId) is { } token
            ? $"{baseUri.AbsoluteUri.TrimEnd('/')}/{token}"
            : null;
    }
}
