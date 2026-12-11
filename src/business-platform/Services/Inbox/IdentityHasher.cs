// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §1a U2, §6, §8 (WC219-R002, WC219-R019)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-068

using System.Security.Cryptography;
using System.Text;

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>
/// Turns a channel identity (a phone number, a handle, an address) into the keyed hash and the masked form that are stored (data minimisation,
/// C-063). The key is derived per relationship from one platform root key, so the same person in two relationships produces two unrelated
/// hashes (U2). The root key comes from configuration (<c>Inbox:IdentityHashKey</c>, a vault reference in a deployed environment); when it is
/// absent every call refuses with <c>identity_key_missing</c>, so nothing is ever stored unkeyed. A full identity is never logged or returned.
/// </summary>
public sealed class IdentityHasher(IConfiguration configuration)
{
    private const int MinimumKeyBytes = 16;

    public ContactIdentity Create(
        Guid relationshipId,
        string channel,
        string raw,
        string provenance
    )
    {
        if (!InboxChannels.All.Contains(channel) || !Provenances.All.Contains(provenance))
            throw new InboxException(InboxCodes.RequestInvalid);
        var normalized = Normalize(channel, raw);
        return new ContactIdentity(
            channel,
            Hash(relationshipId, channel, normalized),
            Mask(channel, normalized),
            provenance
        );
    }

    public string Hash(Guid relationshipId, string channel, string normalized)
    {
        using var relationshipKey = new HMACSHA256(RootKey());
        var key = relationshipKey.ComputeHash(
            Encoding.UTF8.GetBytes($"relationship:{relationshipId:D}")
        );
        using var hmac = new HMACSHA256(key);
        return Convert.ToHexStringLower(
            hmac.ComputeHash(Encoding.UTF8.GetBytes($"{channel}:{normalized}"))
        );
    }

    /// <summary>A phone number keeps digits only (a leading 00 or + is dropped); any other identity is trimmed and lower-cased.</summary>
    public static string Normalize(string channel, string raw)
    {
        if (string.IsNullOrWhiteSpace(raw) || raw.Length > 256)
            throw new InboxException(InboxCodes.RequestInvalid);
        if (
            channel == InboxChannels.WhatsApp
            || (channel == InboxChannels.Fake && LooksLikeNumber(raw))
        )
        {
            var digits = new string(raw.Where(char.IsDigit).ToArray());
            if (digits.StartsWith("00", StringComparison.Ordinal))
                digits = digits[2..];
            return digits.Length is >= 7 and <= 15
                ? digits
                : throw new InboxException(InboxCodes.RequestInvalid);
        }
        return raw.Trim().ToLowerInvariant();
    }

    private static bool LooksLikeNumber(string raw) =>
        raw.All(c => char.IsDigit(c) || c is '+' or ' ' or '-' or '(' or ')');

    /// <summary>The form shown in cards and logs: the last two characters and nothing that identifies the rest.</summary>
    public static string Mask(string channel, string normalized)
    {
        if (normalized.Length <= 2)
            return new string('x', normalized.Length);
        var tail = normalized[^2..];
        if (channel == InboxChannels.Email && normalized.Contains('@'))
        {
            var domain = normalized[(normalized.IndexOf('@') + 1)..];
            return $"{normalized[0]}xxxx@{domain}";
        }
        var visible = char.IsDigit(normalized[0]) ? "+" : string.Empty;
        return $"{visible}{new string('x', Math.Min(normalized.Length - 2, 10))}{tail}";
    }

    private byte[] RootKey()
    {
        var configured = configuration[InboxSettings.IdentityKey];
        if (string.IsNullOrWhiteSpace(configured))
            throw new InboxException(InboxCodes.IdentityKeyMissing);
        var key = Encoding.UTF8.GetBytes(configured);
        return key.Length < MinimumKeyBytes
            ? throw new InboxException(InboxCodes.IdentityKeyMissing)
            : key;
    }
}
