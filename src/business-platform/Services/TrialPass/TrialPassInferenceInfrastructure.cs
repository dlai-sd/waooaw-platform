// Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
// Constitutional basis: C-001, C-059, C-063, C-078

using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.TrialPass;

/// <summary>Reads the platform's own provider registry row (no tenant's row) under the relationship's scope, as the governed owner reads it.</summary>
public sealed class PostgresTrialPassProviders(string connectionString) : ITrialPassProviders
{
    public async Task<TrialPassProvider?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        string providerName,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            tenantId,
            relationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            await using var read = new NpgsqlCommand(
                "SELECT id, tenant_id, provider_name, auth_method, mcp_server_url, provider_identity_uri, scope_set, active, "
                    + "active_credential_version_id IS NOT NULL FROM business.provider_configs "
                    + "WHERE provider_name = @n AND tenant_id IS NULL AND active ORDER BY id LIMIT 1 FOR SHARE",
                connection,
                transaction
            );
            read.Parameters.AddWithValue("n", providerName);
            await using var reader = await read.ExecuteReaderAsync(ct);
            if (!await reader.ReadAsync(ct))
                return null;
            return new TrialPassProvider(
                reader.GetGuid(0),
                reader.IsDBNull(1) ? null : reader.GetGuid(1),
                reader.GetString(2),
                reader.GetString(3),
                reader.IsDBNull(4) ? null : reader.GetString(4),
                reader.IsDBNull(5) ? null : reader.GetString(5),
                reader.IsDBNull(6) ? [] : reader.GetFieldValue<string[]>(6),
                reader.GetBoolean(7),
                reader.GetBoolean(8)
            );
        }
    }
}
