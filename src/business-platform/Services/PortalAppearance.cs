// Implements: work-contracts/WC-203-portal-appearance-account-and-welcome.md WC203-R001
// Constitutional basis: C-023 (Evidence First), C-059 (Implementation Traceability), C-063 (Data Minimisation)

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// The look and layout choices a person keeps on the account, as one compact query string
/// (skin=classic&amp;accent=%23ad994c&amp;dock=bottom). Only known names with known values are accepted, so the field can
/// carry no free text and no personal data. The web application writes the same names into its cosmetic cookies.
/// </summary>
public static class PortalAppearance
{
    public const int MaxLength = 512;

    private static readonly Dictionary<string, string[]?> Allowed = new(StringComparer.Ordinal)
    {
        ["skin"] = ["pulse", "classic", "sunrise"],
        ["accent"] = null, // a percent-encoded #rrggbb colour, checked below
        ["tone"] = ["neutral", "cool", "warm", "ink"],
        ["corners"] = ["sharp", "soft", "round"],
        ["depth"] = ["flat", "rich"],
        ["pulse"] = ["on", "off"],
        ["density"] = ["comfortable", "compact"],
        ["motion"] = ["reduce"],
        ["dock"] = ["right", "bottom"],
        ["edit"] = ["panel", "modal", "inline"],
        ["voice"] = ["both", "agent", "guide"],
        ["sections"] = ["tabs", "steps"],
        ["welcomed"] = ["1"],
    };

    public static bool IsValid(string? value)
    {
        if (string.IsNullOrEmpty(value))
            return true;
        if (value.Length > MaxLength)
            return false;
        var seen = new HashSet<string>(StringComparer.Ordinal);
        foreach (var part in value.Split('&'))
        {
            var separator = part.IndexOf('=');
            if (separator <= 0 || separator == part.Length - 1)
                return false;
            var name = part[..separator];
            var text = part[(separator + 1)..];
            if (!Allowed.TryGetValue(name, out var options) || !seen.Add(name))
                return false;
            var valid = options is null ? IsColour(text) : Array.IndexOf(options, text) >= 0;
            if (!valid)
                return false;
        }
        return true;
    }

    private static bool IsColour(string text) =>
        text.Length == 9
        && text.StartsWith("%23", StringComparison.Ordinal)
        && text[3..].All(char.IsAsciiHexDigit);
}

/// <summary>The saved look and layout of one signed-in person, found by the validated issuer and subject.</summary>
public interface IPortalAppearanceStore
{
    /// <summary>The saved appearance, or an empty string when the person has saved none.</summary>
    Task<string> GetAsync(string issuer, string subject, CancellationToken ct);

    /// <summary>Replaces the saved appearance. The caller has already checked it with <see cref="PortalAppearance.IsValid"/>.</summary>
    Task SaveAsync(string issuer, string subject, string appearance, CancellationToken ct);
}

public sealed class PostgresPortalAppearanceStore(string connectionString, TimeProvider clock)
    : IPortalAppearanceStore
{
    public async Task<string> GetAsync(string issuer, string subject, CancellationToken ct)
    {
        await using var connection = new Npgsql.NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var transaction = await connection.BeginTransactionAsync(ct);
        await SetActorAsync(connection, transaction, issuer, subject, ct);
        await using var command = new Npgsql.NpgsqlCommand(
            "SELECT appearance FROM business.person_appearance WHERE actor_issuer = @issuer AND actor_subject = @subject",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("issuer", issuer);
        command.Parameters.AddWithValue("subject", subject);
        var found = await command.ExecuteScalarAsync(ct) as string;
        await transaction.CommitAsync(ct);
        return found ?? string.Empty;
    }

    public async Task SaveAsync(
        string issuer,
        string subject,
        string appearance,
        CancellationToken ct
    )
    {
        await using var connection = new Npgsql.NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var transaction = await connection.BeginTransactionAsync(ct);
        await SetActorAsync(connection, transaction, issuer, subject, ct);
        await using var command = new Npgsql.NpgsqlCommand(
            """
            INSERT INTO business.person_appearance (actor_issuer, actor_subject, appearance, updated_at)
            VALUES (@issuer, @subject, @appearance, @now)
            ON CONFLICT (actor_issuer, actor_subject)
            DO UPDATE SET appearance = EXCLUDED.appearance, updated_at = EXCLUDED.updated_at
            """,
            connection,
            transaction
        );
        command.Parameters.AddWithValue("issuer", issuer);
        command.Parameters.AddWithValue("subject", subject);
        command.Parameters.AddWithValue("appearance", appearance);
        command.Parameters.AddWithValue("now", clock.GetUtcNow());
        await command.ExecuteNonQueryAsync(ct);
        await transaction.CommitAsync(ct);
    }

    // Row security lets this role see and write only the row of the actor named here, inside this transaction.
    private static async Task SetActorAsync(
        Npgsql.NpgsqlConnection connection,
        Npgsql.NpgsqlTransaction transaction,
        string issuer,
        string subject,
        CancellationToken ct
    )
    {
        await using var command = new Npgsql.NpgsqlCommand(
            "SELECT set_config('app.identity_issuer', @issuer, true), set_config('app.identity_subject', @subject, true)",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("issuer", issuer);
        command.Parameters.AddWithValue("subject", subject);
        await command.ExecuteNonQueryAsync(ct);
    }
}
