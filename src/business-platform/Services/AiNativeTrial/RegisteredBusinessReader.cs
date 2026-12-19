// Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC-220 D16, rule 3: observe before asking)
// Constitutional basis: C-001, C-023, C-026, C-059

using System.Text;
using Microsoft.EntityFrameworkCore;
using Waooaw.BusinessPlatform.Infrastructure;

namespace Waooaw.BusinessPlatform.Services.AiNativeTrial;

/// <summary>The business name and the kind of business the customer typed when registering; either may be absent.</summary>
public sealed record RegisteredBusiness(string? Name, string? Type);

public interface IRegisteredBusinessReader
{
    /// <summary>What the customer behind this message typed at registration, or null when it cannot be read. It never throws: a failed read only means the agent asks.</summary>
    Task<RegisteredBusiness?> ReadAsync(Guid messageId, CancellationToken cancellationToken);
}

/// <summary>
/// Reads the registration of the account that sent the message, through <c>identity.registered_business_for_account</c>. The account is the one the
/// runtime identity fence already bound to the message's execution, so no caller-supplied identifier decides whose registration is read.
/// </summary>
public sealed class RegisteredBusinessReader(
    IDbContextFactory<ConversationStoreDbContext> stores,
    ILogger<RegisteredBusinessReader>? logger = null
) : IRegisteredBusinessReader
{
    public const int MaximumNameCharacters = 160;
    public const int MaximumTypeCharacters = 100;

    public async Task<RegisteredBusiness?> ReadAsync(
        Guid messageId,
        CancellationToken cancellationToken
    )
    {
        try
        {
            await using var store = await stores.CreateDbContextAsync(cancellationToken);
            var account = await store
                .Executions.AsNoTracking()
                .Where(execution => execution.MessageId == messageId)
                .Select(execution => execution.RuntimeAccountId)
                .FirstOrDefaultAsync(cancellationToken);
            if (account is not { } accountId)
                return null;
            var rows = await store
                .Database.SqlQuery<RegisteredBusinessRow>(
                    $"""
                    SELECT business_name AS "BusinessName", business_domain AS "BusinessType"
                    FROM identity.registered_business_for_account({accountId})
                    """
                )
                .ToListAsync(cancellationToken);
            return rows.Count == 1 ? Clean(rows[0].BusinessName, rows[0].BusinessType) : null;
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            logger?.LogWarning(
                "Registered business could not be read; the agent will ask: {ExceptionType}",
                exception.GetType().Name
            );
            return null;
        }
    }

    /// <summary>Plain text only (control characters and angle brackets removed, spaces collapsed, length bounded); null when nothing is left.</summary>
    public static RegisteredBusiness? Clean(string? name, string? type)
    {
        var cleanName = Plain(name, MaximumNameCharacters);
        var cleanType = Plain(type, MaximumTypeCharacters);
        return cleanName is null && cleanType is null
            ? null
            : new RegisteredBusiness(cleanName, cleanType);
    }

    private static string? Plain(string? value, int maximum)
    {
        if (string.IsNullOrWhiteSpace(value))
            return null;
        var builder = new StringBuilder(value.Length);
        var space = false;
        foreach (var character in value)
        {
            if (char.IsWhiteSpace(character))
            {
                space = builder.Length > 0;
                continue;
            }
            if (char.IsControl(character) || character is '<' or '>')
                continue;
            if (space)
                builder.Append(' ');
            space = false;
            builder.Append(character);
        }
        var text = builder.ToString();
        if (text.Length > maximum)
        {
            var end = char.IsHighSurrogate(text[maximum - 1]) ? maximum - 1 : maximum;
            text = text[..end].TrimEnd();
        }
        return text.Length == 0 ? null : text;
    }

    private sealed class RegisteredBusinessRow
    {
        public string? BusinessName { get; init; }
        public string? BusinessType { get; init; }
    }
}
