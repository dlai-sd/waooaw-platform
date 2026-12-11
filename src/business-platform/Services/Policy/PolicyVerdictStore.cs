// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §6, §8, §9 GI-R010, GI-R013, GI-R015 (WC216-R022, WC216-R025, WC216-R027)
// Constitutional basis: C-049, C-059, C-062, C-063

using System.Text.Json;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Policy;

/// <summary>The wire form of a verdict, read back. An unknown stored value is never read as a pass.</summary>
public static class PolicyVerdictWire
{
    public static PolicyVerdict Parse(string wire) =>
        wire switch
        {
            "ALLOW" => PolicyVerdict.Allow,
            "ALLOW_WITH_CHANGES" => PolicyVerdict.AllowWithChanges,
            "HOLD_FOR_OWNER" => PolicyVerdict.HoldForOwner,
            "BLOCK" => PolicyVerdict.Block,
            _ => PolicyVerdict.HoldForOwner,
        };
}

/// <summary>What one check decided, kept beside its findings so a recheck can reuse the static part and replay can compare check by check.</summary>
public sealed record StoredCheckOutcome(string CheckId, string Verdict, bool Dynamic);

/// <summary>
/// The stored body of a verdict. Finding codes and rule text only: the message text, the wording changes and the hand-over summary
/// are not stored (the text lives in the artifact, C-063).
/// </summary>
public sealed record PolicyVerdictBody(
    IReadOnlyList<PolicyFinding> Checks,
    IReadOnlyList<StoredCheckOutcome> Outcomes
)
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public string ToJson() => JsonSerializer.Serialize(this, Json);

    public static PolicyVerdictBody Parse(string json) =>
        JsonSerializer.Deserialize<PolicyVerdictBody>(json, Json)
        ?? throw new JsonException("policy verdict body is empty");
}

/// <summary>
/// One row of <c>policy_verdicts</c>. A row is never edited. A later check of the same digest is a new row (new rule-set version, or a
/// new revision when the outcome changed) that names the row it supersedes; the latest row of a digest is the current one.
/// </summary>
public sealed record StoredPolicyVerdict(
    Guid VerdictId,
    Guid TenantId,
    Guid RelationshipId,
    Guid ArtifactId,
    string ArtifactDigest,
    string RuleSetVersion,
    int Revision,
    string Verdict,
    string ChecksJson,
    DateTimeOffset CreatedAt,
    Guid? SupersedesVerdictId
);

public interface IPolicyVerdictStore
{
    /// <summary>
    /// Stores the verdict of a digest. When the latest row of that digest already says the same under the same rule-set version, that
    /// row is returned and nothing is written; otherwise a new row is appended and names the row it supersedes.
    /// </summary>
    Task<StoredPolicyVerdict> AppendAsync(StoredPolicyVerdict candidate, CancellationToken ct);

    /// <summary>The current verdict of this exact digest. A changed text is a new digest, so no verdict is inherited (WC216-R022).</summary>
    Task<StoredPolicyVerdict?> LatestAsync(
        Guid tenantId,
        Guid relationshipId,
        string artifactDigest,
        CancellationToken ct
    );

    /// <summary>The same read for the synchronous seam of WC-215 (<c>IArtifactPolicyVerdicts</c>).</summary>
    StoredPolicyVerdict? Latest(Guid tenantId, Guid relationshipId, string artifactDigest);

    Task<IReadOnlyList<StoredPolicyVerdict>> ForArtifactAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        CancellationToken ct
    );
}

public sealed class InMemoryPolicyVerdictStore : IPolicyVerdictStore
{
    private readonly object _gate = new();
    private readonly List<StoredPolicyVerdict> _rows = [];

    public IReadOnlyList<StoredPolicyVerdict> Rows
    {
        get
        {
            lock (_gate)
                return _rows.ToArray();
        }
    }

    public Task<StoredPolicyVerdict> AppendAsync(
        StoredPolicyVerdict candidate,
        CancellationToken ct
    )
    {
        lock (_gate)
        {
            var same = _rows
                .Where(row => Scope(row, candidate.TenantId, candidate.RelationshipId))
                .Where(row => row.ArtifactDigest == candidate.ArtifactDigest)
                .ToArray();
            var latest = same.LastOrDefault();
            if (
                latest is not null
                && latest.RuleSetVersion == candidate.RuleSetVersion
                && latest.Verdict == candidate.Verdict
                && latest.ChecksJson == candidate.ChecksJson
            )
                return Task.FromResult(latest);
            var revision =
                same.Where(row => row.RuleSetVersion == candidate.RuleSetVersion)
                    .Select(row => row.Revision)
                    .DefaultIfEmpty(0)
                    .Max() + 1;
            var stored = candidate with
            {
                Revision = revision,
                SupersedesVerdictId = latest?.VerdictId,
            };
            _rows.Add(stored);
            return Task.FromResult(stored);
        }
    }

    public Task<StoredPolicyVerdict?> LatestAsync(
        Guid tenantId,
        Guid relationshipId,
        string artifactDigest,
        CancellationToken ct
    ) => Task.FromResult(Latest(tenantId, relationshipId, artifactDigest));

    public StoredPolicyVerdict? Latest(Guid tenantId, Guid relationshipId, string artifactDigest)
    {
        lock (_gate)
            return _rows.LastOrDefault(row =>
                Scope(row, tenantId, relationshipId) && row.ArtifactDigest == artifactDigest
            );
    }

    public Task<IReadOnlyList<StoredPolicyVerdict>> ForArtifactAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult<IReadOnlyList<StoredPolicyVerdict>>(
                _rows
                    .Where(row =>
                        Scope(row, tenantId, relationshipId) && row.ArtifactId == artifactId
                    )
                    .ToArray()
            );
    }

    private static bool Scope(StoredPolicyVerdict row, Guid tenantId, Guid relationshipId) =>
        row.TenantId == tenantId && row.RelationshipId == relationshipId;
}

public sealed class PostgresPolicyVerdictStore(string connectionString) : IPolicyVerdictStore
{
    private const string Columns =
        "verdict_id, tenant_id, relationship_id, artifact_id, artifact_digest, rule_set_version, revision, verdict, checks_json::text, created_at, supersedes_verdict_id";

    public async Task<StoredPolicyVerdict> AppendAsync(
        StoredPolicyVerdict candidate,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            candidate.TenantId,
            candidate.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            StoredPolicyVerdict? latest;
            bool same;
            await using (
                var select = new NpgsqlCommand(
                    $"SELECT {Columns}, (checks_json = @c::jsonb) FROM business.policy_verdicts "
                        + "WHERE tenant_id = @t AND relationship_id = @r AND artifact_digest = @d ORDER BY seq DESC LIMIT 1",
                    connection,
                    transaction
                )
            )
            {
                select.Parameters.AddWithValue("t", candidate.TenantId);
                select.Parameters.AddWithValue("r", candidate.RelationshipId);
                select.Parameters.AddWithValue("d", candidate.ArtifactDigest);
                select.Parameters.AddWithValue("c", candidate.ChecksJson);
                await using var reader = await select.ExecuteReaderAsync(ct);
                latest = await reader.ReadAsync(ct) ? Map(reader) : null;
                same = latest is not null && reader.GetBoolean(11);
            }
            if (
                latest is not null
                && same
                && latest.RuleSetVersion == candidate.RuleSetVersion
                && latest.Verdict == candidate.Verdict
            )
            {
                await transaction.CommitAsync(ct);
                return latest;
            }
            int revision;
            await using (
                var next = new NpgsqlCommand(
                    "SELECT COALESCE(MAX(revision), 0) + 1 FROM business.policy_verdicts "
                        + "WHERE tenant_id = @t AND relationship_id = @r AND artifact_digest = @d AND rule_set_version = @v",
                    connection,
                    transaction
                )
            )
            {
                next.Parameters.AddWithValue("t", candidate.TenantId);
                next.Parameters.AddWithValue("r", candidate.RelationshipId);
                next.Parameters.AddWithValue("d", candidate.ArtifactDigest);
                next.Parameters.AddWithValue("v", candidate.RuleSetVersion);
                revision = Convert.ToInt32(await next.ExecuteScalarAsync(ct));
            }
            var stored = candidate with
            {
                Revision = revision,
                SupersedesVerdictId = latest?.VerdictId,
            };
            await using var insert = new NpgsqlCommand(
                "INSERT INTO business.policy_verdicts (verdict_id, tenant_id, relationship_id, artifact_id, artifact_digest, rule_set_version, revision, verdict, checks_json, created_at, supersedes_verdict_id) "
                    + "VALUES (@id,@t,@r,@a,@d,@v,@n,@verdict,@c::jsonb,@at,@s) ON CONFLICT DO NOTHING",
                connection,
                transaction
            );
            insert.Parameters.AddWithValue("id", stored.VerdictId);
            insert.Parameters.AddWithValue("t", stored.TenantId);
            insert.Parameters.AddWithValue("r", stored.RelationshipId);
            insert.Parameters.AddWithValue("a", stored.ArtifactId);
            insert.Parameters.AddWithValue("d", stored.ArtifactDigest);
            insert.Parameters.AddWithValue("v", stored.RuleSetVersion);
            insert.Parameters.AddWithValue("n", stored.Revision);
            insert.Parameters.AddWithValue("verdict", stored.Verdict);
            insert.Parameters.AddWithValue("c", stored.ChecksJson);
            insert.Parameters.AddWithValue("at", stored.CreatedAt.ToUniversalTime());
            insert.Parameters.AddWithValue(
                "s",
                (object?)stored.SupersedesVerdictId ?? DBNull.Value
            );
            var written = await insert.ExecuteNonQueryAsync(ct) > 0;
            await transaction.CommitAsync(ct);
            if (written)
                return stored;
            // A concurrent check stored the same revision first: the row that stands is the answer.
            return await LatestAsync(
                    candidate.TenantId,
                    candidate.RelationshipId,
                    candidate.ArtifactDigest,
                    ct
                ) ?? throw new InvalidOperationException("policy verdict was not stored");
        }
    }

    public async Task<StoredPolicyVerdict?> LatestAsync(
        Guid tenantId,
        Guid relationshipId,
        string artifactDigest,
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
                $"SELECT {Columns} FROM business.policy_verdicts "
                    + "WHERE tenant_id = @t AND relationship_id = @r AND artifact_digest = @d ORDER BY seq DESC LIMIT 1",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("t", tenantId);
            select.Parameters.AddWithValue("r", relationshipId);
            select.Parameters.AddWithValue("d", artifactDigest);
            StoredPolicyVerdict? found;
            await using (var reader = await select.ExecuteReaderAsync(ct))
                found = await reader.ReadAsync(ct) ? Map(reader) : null;
            await transaction.CommitAsync(ct);
            return found;
        }
    }

    public StoredPolicyVerdict? Latest(Guid tenantId, Guid relationshipId, string artifactDigest) =>
        LatestAsync(tenantId, relationshipId, artifactDigest, CancellationToken.None)
            .GetAwaiter()
            .GetResult();

    public async Task<IReadOnlyList<StoredPolicyVerdict>> ForArtifactAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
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
                $"SELECT {Columns} FROM business.policy_verdicts "
                    + "WHERE tenant_id = @t AND relationship_id = @r AND artifact_id = @a ORDER BY seq",
                connection,
                transaction
            );
            select.Parameters.AddWithValue("t", tenantId);
            select.Parameters.AddWithValue("r", relationshipId);
            select.Parameters.AddWithValue("a", artifactId);
            var rows = new List<StoredPolicyVerdict>();
            await using (var reader = await select.ExecuteReaderAsync(ct))
                while (await reader.ReadAsync(ct))
                    rows.Add(Map(reader));
            await transaction.CommitAsync(ct);
            return rows;
        }
    }

    private static StoredPolicyVerdict Map(NpgsqlDataReader reader) =>
        new(
            reader.GetGuid(0),
            reader.GetGuid(1),
            reader.GetGuid(2),
            reader.GetGuid(3),
            reader.GetString(4).Trim(),
            reader.GetString(5),
            reader.GetInt32(6),
            reader.GetString(7),
            reader.GetString(8),
            reader.GetFieldValue<DateTimeOffset>(9),
            reader.IsDBNull(10) ? null : reader.GetGuid(10)
        );
}
