// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5.1, §8 (WC219-R019: logs and tool results never show a full number)
// Constitutional basis: C-059, C-063, ADR-068

using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Inbox;

public static partial class InboxText
{
    [GeneratedRegex(@"\+?\d(?:[\s\-().]?\d){6,}")]
    private static partial Regex Number();

    [GeneratedRegex(@"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")]
    private static partial Regex Address();

    /// <summary>
    /// Replaces any run of seven or more digits and any email address with a masked form, then cuts to <paramref name="max"/> characters.
    /// What is kept as a summary or quoted words never carries a full number.
    /// </summary>
    public static string Scrub(string text, int max)
    {
        var masked = Address().Replace(text, "[address]");
        masked = Number()
            .Replace(
                masked,
                match =>
                {
                    var digits = new string(match.Value.Where(char.IsDigit).ToArray());
                    return $"[number xx{digits[^2..]}]";
                }
            );
        masked = masked.Trim();
        return masked.Length <= max ? masked : masked[..max];
    }

    /// <summary>The STOP words that withdraw consent; anything else is a message.</summary>
    public static string? StopKeyword(string text)
    {
        var normalized = Regex.Replace(text.Trim().ToUpperInvariant(), @"[\s.!]+", " ").Trim();
        return normalized is "STOP" or "STOP ALL" or "UNSUBSCRIBE" or "STOPALL" ? normalized : null;
    }
}
