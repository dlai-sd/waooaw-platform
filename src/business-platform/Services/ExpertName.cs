// Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R001, WC205-R002
// Constitutional basis: C-023, C-026, C-059, C-063

using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// The name a customer gives the professional they hired. It is short display text: two to twenty-four letters, digits,
/// spaces, full stops, apostrophes and hyphens (and the vowel signs of their script), starting with a letter or digit, in
/// any script. Anything else is refused
/// and nothing is saved. When no name has been chosen the family name <see cref="DefaultName"/> is shown.
/// </summary>
public static partial class ExpertName
{
    /// <summary>The family name of the one professional type the platform admits, read from its declared expert identity.</summary>
    public static string DefaultName => Admitted.Value;

    /// <summary>The family name this professional type declared; a type that declared none is refused.</summary>
    public static string DefaultNameFor(string professionalType) =>
        DeclaredProfessionals.Packaged.IdentityFor(professionalType).FamilyName;

    private static readonly Lazy<string> Admitted = new(() =>
        DeclaredProfessionals.Packaged.IdentityForAdmitted().FamilyName
    );
    public const int MinLength = 2;
    public const int MaxLength = 24;

    // Marks (\p{M}) are allowed after the first character because vowel signs in Indian scripts are marks, not letters.
    [GeneratedRegex(@"^[\p{L}\p{N}][\p{L}\p{M}\p{N} .'-]{1,23}$", RegexOptions.CultureInvariant)]
    private static partial Regex Allowed();

    [GeneratedRegex(@"\s+", RegexOptions.CultureInvariant)]
    private static partial Regex Whitespace();

    /// <summary>The name with the ends trimmed and inner runs of whitespace collapsed, or null when it is not allowed.</summary>
    public static string? Normalize(string? value)
    {
        if (string.IsNullOrWhiteSpace(value))
            return null;
        var name = Whitespace().Replace(value.Trim(), " ");
        return name.Length is >= MinLength and <= MaxLength && Allowed().IsMatch(name)
            ? name
            : null;
    }
}

/// <summary>The name one customer gave the professional of one hire, found by tenant and relationship.</summary>
public interface IExpertNameStore
{
    /// <summary>The saved name, or null when the customer has chosen none.</summary>
    Task<string?> GetAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);

    /// <summary>Replaces the saved name. The caller has already checked it with <see cref="ExpertName.Normalize"/>.</summary>
    Task SaveAsync(Guid tenantId, Guid relationshipId, string name, CancellationToken ct);
}

public sealed class PostgresExpertNameStore(string connectionString, TimeProvider clock)
    : IExpertNameStore
{
    public async Task<string?> GetAsync(Guid tenantId, Guid relationshipId, CancellationToken ct)
    {
        await using var connection = new Npgsql.NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var transaction = await connection.BeginTransactionAsync(ct);
        await SetTenantAsync(connection, transaction, tenantId, ct);
        await using var command = new Npgsql.NpgsqlCommand(
            "SELECT expert_name FROM business.relationship_expert_name WHERE tenant_id = @tenant AND relationship_id = @relationship",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("tenant", tenantId);
        command.Parameters.AddWithValue("relationship", relationshipId);
        var found = await command.ExecuteScalarAsync(ct) as string;
        await transaction.CommitAsync(ct);
        return found;
    }

    public async Task SaveAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
        CancellationToken ct
    )
    {
        await using var connection = new Npgsql.NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var transaction = await connection.BeginTransactionAsync(ct);
        await SetTenantAsync(connection, transaction, tenantId, ct);
        await using var command = new Npgsql.NpgsqlCommand(
            """
            INSERT INTO business.relationship_expert_name (tenant_id, relationship_id, expert_name, updated_at)
            VALUES (@tenant, @relationship, @name, @now)
            ON CONFLICT (tenant_id, relationship_id)
            DO UPDATE SET expert_name = EXCLUDED.expert_name, updated_at = EXCLUDED.updated_at
            """,
            connection,
            transaction
        );
        command.Parameters.AddWithValue("tenant", tenantId);
        command.Parameters.AddWithValue("relationship", relationshipId);
        command.Parameters.AddWithValue("name", name);
        command.Parameters.AddWithValue("now", clock.GetUtcNow());
        await command.ExecuteNonQueryAsync(ct);
        await transaction.CommitAsync(ct);
    }

    // Row security lets this role see and write only the rows of the tenant named here, inside this transaction.
    private static async Task SetTenantAsync(
        Npgsql.NpgsqlConnection connection,
        Npgsql.NpgsqlTransaction transaction,
        Guid tenantId,
        CancellationToken ct
    )
    {
        await using var command = new Npgsql.NpgsqlCommand(
            "SELECT set_config('app.current_tenant_id', @tenant, true)",
            connection,
            transaction
        );
        command.Parameters.AddWithValue("tenant", tenantId.ToString("D"));
        await command.ExecuteNonQueryAsync(ct);
    }
}
