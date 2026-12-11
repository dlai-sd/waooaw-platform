// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.3, §7, §8, §9 GI-R012, GI-R022 (WC216-R003, WC216-R024)
// Constitutional basis: C-023, C-049, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Policy;

public static class RuleSetStatuses
{
    public const string Draft = "DRAFT";
    public const string Published = "PUBLISHED";
    public const string Retired = "RETIRED";
}

public static class CounselStatuses
{
    public const string NotReviewed = "NOT_REVIEWED";
    public const string Reviewed = "REVIEWED";
}

/// <summary>Why a rule set was refused. <c>Code</c> is stable and safe to return to the Founder.</summary>
public sealed class RuleSetRefusedException(string code) : Exception(code)
{
    public string Code { get; } = code;
}

/// <summary>
/// One row of <c>policy_rule_sets</c>. <c>CounselStatus</c> is null only for a row that was written without it; the loader refuses such a row.
/// A published version is never edited: a change is a new version.
/// </summary>
public sealed record StoredRuleSet(
    Guid RuleSetId,
    string Name,
    string Version,
    string Status,
    string? CounselStatus,
    JsonElement Body,
    string Owner,
    DateTimeOffset? PublishedAt,
    string TextDigest,
    DateTimeOffset CreatedAt
);

public interface IRuleSetStore
{
    /// <summary>False when that name and version already exist.</summary>
    Task<bool> AddDraftAsync(StoredRuleSet draft, CancellationToken ct);

    /// <summary>Administration read: any status.</summary>
    Task<StoredRuleSet?> FindAsync(Guid ruleSetId, CancellationToken ct);

    /// <summary>The newest published version of a name, read in the scope of one tenant and relationship (a draft is never visible here).</summary>
    Task<StoredRuleSet?> LatestPublishedAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
        CancellationToken ct
    );

    /// <summary>One published or retired version, read in the scope of one tenant and relationship.</summary>
    Task<StoredRuleSet?> FindVersionAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
        string version,
        CancellationToken ct
    );

    /// <summary>The published row, or null when the rule set is not a draft.</summary>
    Task<StoredRuleSet?> PublishAsync(Guid ruleSetId, DateTimeOffset at, CancellationToken ct);

    /// <summary>The retired row, or null when the rule set is not published.</summary>
    Task<StoredRuleSet?> RetireAsync(Guid ruleSetId, CancellationToken ct);
}

public sealed class InMemoryRuleSetStore : IRuleSetStore
{
    private readonly object _gate = new();
    private readonly List<StoredRuleSet> _rows = [];

    public Task<bool> AddDraftAsync(StoredRuleSet draft, CancellationToken ct)
    {
        lock (_gate)
        {
            if (_rows.Any(row => row.Name == draft.Name && row.Version == draft.Version))
                return Task.FromResult(false);
            _rows.Add(draft);
            return Task.FromResult(true);
        }
    }

    /// <summary>Test seam: adds a row exactly as given, in any status, with no validation.</summary>
    public void Seed(StoredRuleSet row)
    {
        lock (_gate)
            _rows.Add(row);
    }

    public Task<StoredRuleSet?> FindAsync(Guid ruleSetId, CancellationToken ct)
    {
        lock (_gate)
            return Task.FromResult(_rows.FirstOrDefault(row => row.RuleSetId == ruleSetId));
    }

    public Task<StoredRuleSet?> LatestPublishedAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult(
                _rows
                    .Select((row, index) => (Row: row, Index: index))
                    .Where(item =>
                        item.Row.Name == name && item.Row.Status == RuleSetStatuses.Published
                    )
                    .OrderByDescending(item => item.Row.PublishedAt)
                    .ThenByDescending(item => item.Index)
                    .Select(item => item.Row)
                    .FirstOrDefault()
            );
    }

    public Task<StoredRuleSet?> FindVersionAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
        string version,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult(
                _rows.FirstOrDefault(row =>
                    row.Name == name
                    && row.Version == version
                    && row.Status != RuleSetStatuses.Draft
                )
            );
    }

    public Task<StoredRuleSet?> PublishAsync(
        Guid ruleSetId,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        Transition(
            ruleSetId,
            RuleSetStatuses.Draft,
            row => row with { Status = RuleSetStatuses.Published, PublishedAt = at }
        );

    public Task<StoredRuleSet?> RetireAsync(Guid ruleSetId, CancellationToken ct) =>
        Transition(
            ruleSetId,
            RuleSetStatuses.Published,
            row => row with { Status = RuleSetStatuses.Retired }
        );

    private Task<StoredRuleSet?> Transition(
        Guid ruleSetId,
        string from,
        Func<StoredRuleSet, StoredRuleSet> change
    )
    {
        lock (_gate)
        {
            var index = _rows.FindIndex(row => row.RuleSetId == ruleSetId && row.Status == from);
            if (index < 0)
                return Task.FromResult<StoredRuleSet?>(null);
            _rows[index] = change(_rows[index]);
            return Task.FromResult<StoredRuleSet?>(_rows[index]);
        }
    }
}

public sealed class PostgresRuleSetStore(string connectionString) : IRuleSetStore
{
    private const string Columns =
        "rule_set_id, name, version, status, counsel_status, body_json::text, owner, published_at, text_digest, created_at";

    public async Task<bool> AddDraftAsync(StoredRuleSet draft, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var insert = new NpgsqlCommand(
            "INSERT INTO business.policy_rule_sets (rule_set_id, name, version, status, counsel_status, body_json, owner, text_digest, created_at) "
                + "VALUES (@id,@n,@v,'DRAFT',@c,@b::jsonb,@o,@d,@at) ON CONFLICT (name, version) DO NOTHING",
            connection
        );
        insert.Parameters.AddWithValue("id", draft.RuleSetId);
        insert.Parameters.AddWithValue("n", draft.Name);
        insert.Parameters.AddWithValue("v", draft.Version);
        insert.Parameters.AddWithValue("c", (object?)draft.CounselStatus ?? DBNull.Value);
        insert.Parameters.AddWithValue("b", draft.Body.GetRawText());
        insert.Parameters.AddWithValue("o", draft.Owner);
        insert.Parameters.AddWithValue("d", draft.TextDigest);
        insert.Parameters.AddWithValue("at", draft.CreatedAt.ToUniversalTime());
        return await insert.ExecuteNonQueryAsync(ct) > 0;
    }

    public async Task<StoredRuleSet?> FindAsync(Guid ruleSetId, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var select = new NpgsqlCommand(
            $"SELECT {Columns} FROM business.policy_rule_sets WHERE rule_set_id = @id",
            connection
        );
        select.Parameters.AddWithValue("id", ruleSetId);
        return await ReadOneAsync(select, ct);
    }

    public async Task<StoredRuleSet?> LatestPublishedAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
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
            await using var select = new NpgsqlCommand(
                $"SELECT {Columns} FROM business.policy_rule_sets WHERE name = @n AND status = 'PUBLISHED' "
                    + "ORDER BY published_at DESC, created_at DESC LIMIT 1",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("n", name);
            var found = await ReadOneAsync(select, ct);
            await transaction.CommitAsync(ct);
            return found;
        }
    }

    public async Task<StoredRuleSet?> FindVersionAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
        string version,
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
            await using var select = new NpgsqlCommand(
                $"SELECT {Columns} FROM business.policy_rule_sets WHERE name = @n AND version = @v AND status <> 'DRAFT'",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("n", name);
            select.Parameters.AddWithValue("v", version);
            var found = await ReadOneAsync(select, ct);
            await transaction.CommitAsync(ct);
            return found;
        }
    }

    public async Task<StoredRuleSet?> PublishAsync(
        Guid ruleSetId,
        DateTimeOffset at,
        CancellationToken ct
    )
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var update = new NpgsqlCommand(
            "UPDATE business.policy_rule_sets SET status = 'PUBLISHED', published_at = @at "
                + $"WHERE rule_set_id = @id AND status = 'DRAFT' RETURNING {Columns}",
            connection
        );
        update.Parameters.AddWithValue("id", ruleSetId);
        update.Parameters.AddWithValue("at", at.ToUniversalTime());
        return await ReadOneAsync(update, ct);
    }

    public async Task<StoredRuleSet?> RetireAsync(Guid ruleSetId, CancellationToken ct)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(ct);
        await using var update = new NpgsqlCommand(
            "UPDATE business.policy_rule_sets SET status = 'RETIRED' "
                + $"WHERE rule_set_id = @id AND status = 'PUBLISHED' RETURNING {Columns}",
            connection
        );
        update.Parameters.AddWithValue("id", ruleSetId);
        return await ReadOneAsync(update, ct);
    }

    private static async Task<StoredRuleSet?> ReadOneAsync(
        NpgsqlCommand command,
        CancellationToken ct
    )
    {
        await using var reader = await command.ExecuteReaderAsync(ct);
        if (!await reader.ReadAsync(ct))
            return null;
        using var document = JsonDocument.Parse(reader.GetString(5));
        return new StoredRuleSet(
            reader.GetGuid(0),
            reader.GetString(1),
            reader.GetString(2),
            reader.GetString(3),
            reader.IsDBNull(4) ? null : reader.GetString(4),
            document.RootElement.Clone(),
            reader.GetString(6),
            reader.IsDBNull(7) ? null : reader.GetFieldValue<DateTimeOffset>(7),
            reader.GetString(8).Trim(),
            reader.GetFieldValue<DateTimeOffset>(9)
        );
    }
}

/// <summary>A credential-looking value in a rule-set body is refused (the same shapes the tool catalogue and the context read refuse).</summary>
public static class RuleSetCredentialScan
{
    public static bool LooksLikeCredential(JsonElement body) => Scan(body, null);

    private static bool Scan(JsonElement value, string? name)
    {
        switch (value.ValueKind)
        {
            case JsonValueKind.Object:
                return value.EnumerateObject().Any(property => Scan(property.Value, property.Name));
            case JsonValueKind.Array:
                return value.EnumerateArray().Any(item => Scan(item, name));
            case JsonValueKind.String:
                var text = value.GetString() ?? string.Empty;
                return ContextCredentialScan.LooksLikeCredential(text)
                    || (
                        name is not null
                        && ContextCredentialScan.LooksLikeCredential($"{name}={text}")
                    );
            default:
                return false;
        }
    }
}

/// <summary>
/// Published versions with a short cache, the loader that refuses a rule set without <c>counsel_status</c>, and the Founder's
/// administration (draft, publish, retire). Rule sets are append-only data: nothing here edits a stored body.
/// </summary>
public sealed partial class RuleSetRepository(
    IRuleSetStore store,
    PolicyOptions options,
    TimeProvider clock
)
{
    private const int MaxBodyBytes = 262144;
    private readonly object _gate = new();
    private (PolicyRuleSet? Value, DateTimeOffset At)? _cached;

    [GeneratedRegex("^[a-z][a-z0-9._-]{2,63}$")]
    private static partial Regex NamePattern();

    [GeneratedRegex("^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")]
    private static partial Regex VersionPattern();

    /// <summary>The newest published version, or null when none is published. A published row without a valid counsel status is refused.</summary>
    public async Task<PolicyRuleSet?> GetPublishedAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        lock (_gate)
            if (_cached is { } cached && now - cached.At < options.CacheTtl)
                return cached.Value;
        var row = await store.LatestPublishedAsync(
            tenantId,
            relationshipId,
            options.RuleSetName,
            ct
        );
        var loaded = row is null ? null : Load(row);
        lock (_gate)
            _cached = (loaded, now);
        return loaded;
    }

    /// <summary>One published or retired version (for a replay); null when there is no such version.</summary>
    public async Task<PolicyRuleSet?> GetVersionAsync(
        Guid tenantId,
        Guid relationshipId,
        string version,
        CancellationToken ct
    )
    {
        var row = await store.FindVersionAsync(
            tenantId,
            relationshipId,
            options.RuleSetName,
            version,
            ct
        );
        return row is null ? null : Load(row);
    }

    /// <summary>WC216-R003: a rule set without a valid <c>counsel_status</c> is refused at load; <c>NOT_REVIEWED</c> loads and the checks apply the stricter defaults.</summary>
    public static PolicyRuleSet Load(StoredRuleSet row)
    {
        if (row.CounselStatus is not (CounselStatuses.NotReviewed or CounselStatuses.Reviewed))
            throw new RuleSetRefusedException(PolicyCodes.CounselStatusMissing);
        if (row.Body.ValueKind != JsonValueKind.Object)
            throw new RuleSetRefusedException(PolicyCodes.RuleSetBodyInvalid);
        return new PolicyRuleSet(row.Name, row.Version, row.CounselStatus, row.Body);
    }

    public async Task<StoredRuleSet> DraftAsync(
        string name,
        string version,
        string? counselStatus,
        JsonElement body,
        string owner,
        CancellationToken ct
    )
    {
        if (!NamePattern().IsMatch(name) || !VersionPattern().IsMatch(version))
            throw new RuleSetRefusedException(PolicyCodes.RuleSetInvalid);
        if (counselStatus is not (CounselStatuses.NotReviewed or CounselStatuses.Reviewed))
            throw new RuleSetRefusedException(PolicyCodes.CounselStatusMissing);
        if (body.ValueKind != JsonValueKind.Object)
            throw new RuleSetRefusedException(PolicyCodes.RuleSetBodyInvalid);
        var raw = body.GetRawText();
        if (Encoding.UTF8.GetByteCount(raw) > MaxBodyBytes)
            throw new RuleSetRefusedException(PolicyCodes.RuleSetBodyInvalid);
        if (RuleSetCredentialScan.LooksLikeCredential(body))
            throw new RuleSetRefusedException(PolicyCodes.RuleSetCredentialRefused);
        var draft = new StoredRuleSet(
            Guid.NewGuid(),
            name,
            version,
            RuleSetStatuses.Draft,
            counselStatus,
            body.Clone(),
            owner,
            null,
            Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(raw))),
            clock.GetUtcNow()
        );
        if (!await store.AddDraftAsync(draft, ct))
            throw new RuleSetRefusedException(PolicyCodes.RuleSetVersionExists);
        return draft;
    }

    public Task<StoredRuleSet?> FindAsync(Guid ruleSetId, CancellationToken ct) =>
        store.FindAsync(ruleSetId, ct);

    /// <summary>Only a draft is published; the credential scan runs again so a row written around the draft path cannot be published.</summary>
    public async Task<StoredRuleSet> PublishAsync(Guid ruleSetId, CancellationToken ct)
    {
        var found =
            await store.FindAsync(ruleSetId, ct)
            ?? throw new RuleSetRefusedException(PolicyCodes.RuleSetNotFound);
        if (found.Status != RuleSetStatuses.Draft)
            throw new RuleSetRefusedException(PolicyCodes.RuleSetNotDraft);
        _ = Load(found);
        if (RuleSetCredentialScan.LooksLikeCredential(found.Body))
            throw new RuleSetRefusedException(PolicyCodes.RuleSetCredentialRefused);
        var published =
            await store.PublishAsync(ruleSetId, clock.GetUtcNow(), ct)
            ?? throw new RuleSetRefusedException(PolicyCodes.RuleSetNotDraft);
        Invalidate();
        return published;
    }

    public async Task<StoredRuleSet> RetireAsync(Guid ruleSetId, CancellationToken ct)
    {
        if (await store.FindAsync(ruleSetId, ct) is null)
            throw new RuleSetRefusedException(PolicyCodes.RuleSetNotFound);
        var retired =
            await store.RetireAsync(ruleSetId, ct)
            ?? throw new RuleSetRefusedException(PolicyCodes.RuleSetNotPublished);
        Invalidate();
        return retired;
    }

    private void Invalidate()
    {
        lock (_gate)
            _cached = null;
    }
}
