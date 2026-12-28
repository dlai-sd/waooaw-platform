// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §6 (WC219-R002, WC219-R004, WC219-R015, WC219-R018, WC219-R019)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-068

using Npgsql;
using NpgsqlTypes;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>
/// The Contact Book through the application role. Every call runs in one transaction scoped to one tenant and one relationship, so row
/// security shows nothing else; the erasure and retention run through the security-definer functions of the migration, which keep the
/// suppression entries.
/// </summary>
public sealed class PostgresInboxStore(string connectionString) : IInboxStore
{
    private const string ContactColumns =
        "contact_id, display_name, language, stage, lost_reason, source_type, source_ref, merged_into, created_at, updated_at";
    private const string ThreadColumns =
        "thread_id, contact_id, channel, state, last_inbound_at, summary, assistant_introduced, handover_summary, updated_at";
    private const string ConsentColumns =
        "consent_id, contact_id, channel, purpose, source, basis, wording, enquiry_ref, recorded_at, revoked_at";
    private const string LeadColumns =
        "lead_id, version, contact_id, thread_id, state, classification, source_ref, recorded_at";
    private const string MergeColumns =
        "proposal_id, contact_a, contact_b, evidence, confidence, state, created_at, decided_at, decided_by";

    // A contact and the contacts that were merged into it share one history.
    private const string Family =
        "(contact_id = @c OR contact_id IN (SELECT m.contact_id FROM business.contacts m WHERE m.merged_into = @c))";

    private async Task<T> RunAsync<T>(
        InboxScope scope,
        Func<NpgsqlConnection, NpgsqlTransaction, Task<T>> work,
        CancellationToken ct
    )
    {
        var (connection, transaction) = await ScopedPostgres.OpenAsync(
            connectionString,
            scope.TenantId,
            scope.RelationshipId,
            ct
        );
        await using (connection)
        await using (transaction)
        {
            var result = await work(connection, transaction);
            await transaction.CommitAsync(ct);
            return result;
        }
    }

    private static NpgsqlCommand Command(
        NpgsqlConnection connection,
        NpgsqlTransaction transaction,
        string sql,
        InboxScope scope,
        params (string Name, object? Value, NpgsqlDbType Type)[] parameters
    )
    {
        var command = new NpgsqlCommand(sql, connection, transaction);
        command.Parameters.Add(
            new NpgsqlParameter("t", NpgsqlDbType.Uuid) { Value = scope.TenantId }
        );
        command.Parameters.Add(
            new NpgsqlParameter("r", NpgsqlDbType.Uuid) { Value = scope.RelationshipId }
        );
        foreach (var (name, value, type) in parameters)
            command.Parameters.Add(
                new NpgsqlParameter(name, type) { Value = value ?? DBNull.Value }
            );
        return command;
    }

    private static (string, object?, NpgsqlDbType) Id(string name, Guid? value) =>
        (name, value, NpgsqlDbType.Uuid);

    private static (string, object?, NpgsqlDbType) Text(string name, string? value) =>
        (name, value, NpgsqlDbType.Text);

    private static (string, object?, NpgsqlDbType) Time(string name, DateTimeOffset? value) =>
        (name, value?.ToUniversalTime(), NpgsqlDbType.TimestampTz);

    private static (string, object?, NpgsqlDbType) Int(string name, int value) =>
        (name, value, NpgsqlDbType.Integer);

    private static (string, object?, NpgsqlDbType) Flag(string name, bool value) =>
        (name, value, NpgsqlDbType.Boolean);

    private static (string, object?, NpgsqlDbType) List(string name, IEnumerable<string> values) =>
        (name, values.ToArray(), NpgsqlDbType.Array | NpgsqlDbType.Text);

    private static ContactRecord ReadContact(NpgsqlDataReader r) =>
        new(
            r.GetGuid(0),
            r.IsDBNull(1) ? null : r.GetString(1),
            r.GetString(2),
            r.GetString(3),
            r.IsDBNull(4) ? null : r.GetString(4),
            r.GetString(5),
            r.IsDBNull(6) ? null : r.GetString(6),
            r.IsDBNull(7) ? null : r.GetGuid(7),
            r.GetFieldValue<DateTimeOffset>(8),
            r.GetFieldValue<DateTimeOffset>(9)
        );

    private static ThreadRecord ReadThread(NpgsqlDataReader r) =>
        new(
            r.GetGuid(0),
            r.GetGuid(1),
            r.GetString(2),
            r.GetString(3),
            r.IsDBNull(4) ? null : r.GetFieldValue<DateTimeOffset>(4),
            r.IsDBNull(5) ? null : r.GetString(5),
            r.GetBoolean(6),
            r.IsDBNull(7) ? null : r.GetString(7),
            r.GetFieldValue<DateTimeOffset>(8)
        );

    private static ConsentRecord ReadConsent(NpgsqlDataReader r) =>
        new(
            r.GetGuid(0),
            r.GetGuid(1),
            r.GetString(2),
            r.GetString(3),
            r.GetString(4),
            r.GetString(5),
            r.GetString(6),
            r.IsDBNull(7) ? null : r.GetString(7),
            r.GetFieldValue<DateTimeOffset>(8),
            r.IsDBNull(9) ? null : r.GetFieldValue<DateTimeOffset>(9)
        );

    private static LeadCaseRecord ReadLead(NpgsqlDataReader r) =>
        new(
            r.GetGuid(0),
            r.GetInt32(1),
            r.GetGuid(2),
            r.IsDBNull(3) ? null : r.GetGuid(3),
            r.GetString(4),
            r.IsDBNull(5) ? null : r.GetString(5),
            r.GetString(6),
            r.GetFieldValue<DateTimeOffset>(7)
        );

    private static MergeProposalRecord ReadMerge(NpgsqlDataReader r) =>
        new(
            r.GetGuid(0),
            r.GetGuid(1),
            r.GetGuid(2),
            r.GetString(3),
            r.GetString(4),
            r.GetString(5),
            r.GetFieldValue<DateTimeOffset>(6),
            r.IsDBNull(7) ? null : r.GetFieldValue<DateTimeOffset>(7),
            r.IsDBNull(8) ? null : r.GetString(8)
        );

    private static async Task<List<T>> ReadAllAsync<T>(
        NpgsqlCommand command,
        Func<NpgsqlDataReader, T> read,
        CancellationToken ct
    )
    {
        var rows = new List<T>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
            rows.Add(read(reader));
        return rows;
    }

    public Task<ContactRecord?> GetContactAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    ) =>
        RunAsync<ContactRecord?>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT {ContactColumns} FROM business.contacts WHERE tenant_id = @t AND relationship_id = @r AND contact_id = @c",
                    scope,
                    Id("c", contactId)
                );
                return (await ReadAllAsync(cmd, ReadContact, ct)).FirstOrDefault();
            },
            ct
        );

    public Task<IReadOnlyList<ContactRecord>> ListContactsAsync(
        InboxScope scope,
        CancellationToken ct
    ) =>
        RunAsync<IReadOnlyList<ContactRecord>>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT {ContactColumns} FROM business.contacts WHERE tenant_id = @t AND relationship_id = @r ORDER BY created_at, contact_id",
                    scope
                );
                return await ReadAllAsync(cmd, ReadContact, ct);
            },
            ct
        );

    public Task<ContactRecord?> FindContactByIdentityAsync(
        InboxScope scope,
        string channel,
        string identityHash,
        CancellationToken ct
    ) =>
        RunAsync<ContactRecord?>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "SELECT k.contact_id, k.display_name, k.language, k.stage, k.lost_reason, k.source_type, k.source_ref, k.merged_into, "
                        + "k.created_at, k.updated_at FROM business.contact_identities i JOIN business.contacts k ON k.contact_id = i.contact_id "
                        + "WHERE i.tenant_id = @t AND i.relationship_id = @r AND i.channel = @ch AND i.identity_hash = @h",
                    scope,
                    Text("ch", channel),
                    Text("h", identityHash)
                );
                return (await ReadAllAsync(cmd, ReadContact, ct)).FirstOrDefault();
            },
            ct
        );

    public Task<IReadOnlyList<ContactIdentity>> ListIdentitiesAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    ) =>
        RunAsync<IReadOnlyList<ContactIdentity>>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "SELECT channel, identity_hash, identity_masked, provenance FROM business.contact_identities "
                        + "WHERE tenant_id = @t AND relationship_id = @r AND contact_id = @c ORDER BY created_at, channel",
                    scope,
                    Id("c", contactId)
                );
                return await ReadAllAsync(
                    cmd,
                    r => new ContactIdentity(
                        r.GetString(0),
                        r.GetString(1),
                        r.GetString(2),
                        r.GetString(3)
                    ),
                    ct
                );
            },
            ct
        );

    private static async Task InsertIdentityAsync(
        NpgsqlConnection c,
        NpgsqlTransaction tx,
        InboxScope scope,
        Guid contactId,
        ContactIdentity identity,
        CancellationToken ct
    )
    {
        await using var cmd = Command(
            c,
            tx,
            "INSERT INTO business.contact_identities (identity_id, tenant_id, relationship_id, contact_id, channel, identity_hash, identity_masked, provenance) "
                + "VALUES (@id, @t, @r, @c, @ch, @h, @m, @p)",
            scope,
            Id("id", Guid.NewGuid()),
            Id("c", contactId),
            Text("ch", identity.Channel),
            Text("h", identity.IdentityHash),
            Text("m", identity.IdentityMasked),
            Text("p", identity.Provenance)
        );
        try
        {
            await cmd.ExecuteNonQueryAsync(ct);
        }
        catch (PostgresException error) when (error.SqlState == PostgresErrorCodes.UniqueViolation)
        {
            throw new InboxException(InboxCodes.IdempotencyConflict);
        }
    }

    private static async Task InsertThreadAsync(
        NpgsqlConnection c,
        NpgsqlTransaction tx,
        InboxScope scope,
        ThreadRecord t,
        CancellationToken ct
    )
    {
        await using var cmd = Command(
            c,
            tx,
            "INSERT INTO business.threads (thread_id, tenant_id, relationship_id, contact_id, channel, state, last_inbound_at, summary, "
                + "assistant_introduced, handover_summary, created_at, updated_at) "
                + "VALUES (@id, @t, @r, @c, @ch, @st, @li, @su, @ai, @hs, @at, @at)",
            scope,
            Id("id", t.ThreadId),
            Id("c", t.ContactId),
            Text("ch", t.Channel),
            Text("st", t.State),
            Time("li", t.LastInboundAt),
            Text("su", t.Summary),
            Flag("ai", t.AssistantIntroduced),
            Text("hs", t.HandoverSummary),
            Time("at", t.UpdatedAt)
        );
        await cmd.ExecuteNonQueryAsync(ct);
    }

    private static async Task InsertConsentAsync(
        NpgsqlConnection c,
        NpgsqlTransaction tx,
        InboxScope scope,
        ConsentRecord e,
        CancellationToken ct
    )
    {
        await using var cmd = Command(
            c,
            tx,
            "INSERT INTO business.consent_entries (consent_id, tenant_id, relationship_id, contact_id, channel, purpose, source, basis, wording, "
                + "enquiry_ref, recorded_at, revoked_at) VALUES (@id, @t, @r, @c, @ch, @p, @s, @b, @w, @e, @at, @rv)",
            scope,
            Id("id", e.ConsentId),
            Id("c", e.ContactId),
            Text("ch", e.Channel),
            Text("p", e.Purpose),
            Text("s", e.Source),
            Text("b", e.Basis),
            Text("w", e.Wording),
            Text("e", e.EnquiryRef),
            Time("at", e.RecordedAt),
            Time("rv", e.RevokedAt)
        );
        await cmd.ExecuteNonQueryAsync(ct);
    }

    private static async Task InsertLeadAsync(
        NpgsqlConnection c,
        NpgsqlTransaction tx,
        InboxScope scope,
        LeadCaseRecord l,
        CancellationToken ct
    )
    {
        await using var cmd = Command(
            c,
            tx,
            "INSERT INTO business.lead_case_versions (lead_id, version, tenant_id, relationship_id, contact_id, thread_id, state, classification, "
                + "source_ref, recorded_at) VALUES (@l, @v, @t, @r, @c, @th, @st, @cl, @sr, @at)",
            scope,
            Id("l", l.LeadId),
            Int("v", l.Version),
            Id("c", l.ContactId),
            Id("th", l.ThreadId),
            Text("st", l.State),
            Text("cl", l.Classification),
            Text("sr", l.SourceRef),
            Time("at", l.RecordedAt)
        );
        await cmd.ExecuteNonQueryAsync(ct);
    }

    public Task CreateContactAsync(
        InboxScope scope,
        ContactRecord contact,
        ContactIdentity identity,
        ThreadRecord thread,
        ConsentRecord consent,
        LeadCaseRecord lead,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using (
                    var cmd = Command(
                        c,
                        tx,
                        "INSERT INTO business.contacts (contact_id, tenant_id, relationship_id, display_name, language, stage, lost_reason, source_type, "
                            + "source_ref, created_at, updated_at) VALUES (@c, @t, @r, @dn, @lg, @sg, @lr, @st, @sr, @at, @at)",
                        scope,
                        Id("c", contact.ContactId),
                        Text("dn", contact.DisplayName),
                        Text("lg", contact.Language),
                        Text("sg", contact.Stage),
                        Text("lr", contact.LostReason),
                        Text("st", contact.SourceType),
                        Text("sr", contact.SourceRef),
                        Time("at", contact.CreatedAt)
                    )
                )
                    await cmd.ExecuteNonQueryAsync(ct);
                await InsertIdentityAsync(c, tx, scope, contact.ContactId, identity, ct);
                await InsertThreadAsync(c, tx, scope, thread, ct);
                await InsertConsentAsync(c, tx, scope, consent, ct);
                await InsertLeadAsync(c, tx, scope, lead, ct);
                return true;
            },
            ct
        );

    public Task AddIdentityAsync(
        InboxScope scope,
        Guid contactId,
        ContactIdentity identity,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await InsertIdentityAsync(c, tx, scope, contactId, identity, ct);
                return true;
            },
            ct
        );

    public Task UpdateContactAsync(
        InboxScope scope,
        Guid contactId,
        string? displayName,
        string? language,
        string? stage,
        string? lostReason,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "UPDATE business.contacts SET display_name = COALESCE(@dn, display_name), language = COALESCE(@lg, language), "
                        + "stage = COALESCE(@sg, stage), lost_reason = COALESCE(@lr, lost_reason), updated_at = @at "
                        + "WHERE tenant_id = @t AND relationship_id = @r AND contact_id = @c",
                    scope,
                    Id("c", contactId),
                    Text("dn", displayName),
                    Text("lg", language),
                    Text("sg", stage),
                    Text("lr", lostReason),
                    Time("at", at)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task<ThreadRecord?> GetThreadAsync(
        InboxScope scope,
        Guid threadId,
        CancellationToken ct
    ) =>
        RunAsync<ThreadRecord?>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT {ThreadColumns} FROM business.threads WHERE tenant_id = @t AND relationship_id = @r AND thread_id = @id",
                    scope,
                    Id("id", threadId)
                );
                return (await ReadAllAsync(cmd, ReadThread, ct)).FirstOrDefault();
            },
            ct
        );

    public Task<ThreadRecord?> FindThreadAsync(
        InboxScope scope,
        Guid contactId,
        string? channel,
        CancellationToken ct
    ) =>
        RunAsync<ThreadRecord?>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT {ThreadColumns} FROM business.threads WHERE tenant_id = @t AND relationship_id = @r AND contact_id = @c "
                        + "AND (@ch::text IS NULL OR channel = @ch) ORDER BY updated_at DESC LIMIT 1",
                    scope,
                    Id("c", contactId),
                    Text("ch", channel)
                );
                return (await ReadAllAsync(cmd, ReadThread, ct)).FirstOrDefault();
            },
            ct
        );

    public Task AddThreadAsync(InboxScope scope, ThreadRecord thread, CancellationToken ct) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await InsertThreadAsync(c, tx, scope, thread, ct);
                return true;
            },
            ct
        );

    public Task<bool> TryChangeThreadStateAsync(
        InboxScope scope,
        Guid threadId,
        IReadOnlyCollection<string> from,
        string to,
        string? handoverSummary,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                // The state test and the write are one statement, so of two callers racing for a thread exactly one changes it.
                await using var cmd = Command(
                    c,
                    tx,
                    "UPDATE business.threads SET state = @to, handover_summary = COALESCE(@hs, handover_summary), updated_at = @at "
                        + "WHERE tenant_id = @t AND relationship_id = @r AND thread_id = @id AND state = ANY(@from)",
                    scope,
                    Id("id", threadId),
                    List("from", from),
                    Text("to", to),
                    Text("hs", handoverSummary),
                    Time("at", at)
                );
                return await cmd.ExecuteNonQueryAsync(ct) == 1;
            },
            ct
        );

    public Task RecordInboundAsync(
        InboxScope scope,
        Guid threadId,
        DateTimeOffset at,
        string? summary,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "UPDATE business.threads SET last_inbound_at = @at, summary = COALESCE(@su, summary), updated_at = @at "
                        + "WHERE tenant_id = @t AND relationship_id = @r AND thread_id = @id",
                    scope,
                    Id("id", threadId),
                    Text("su", summary),
                    Time("at", at)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task MarkAssistantIntroducedAsync(
        InboxScope scope,
        Guid threadId,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "UPDATE business.threads SET assistant_introduced = TRUE WHERE tenant_id = @t AND relationship_id = @r AND thread_id = @id",
                    scope,
                    Id("id", threadId)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task AppendConsentAsync(InboxScope scope, ConsentRecord consent, CancellationToken ct) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await InsertConsentAsync(c, tx, scope, consent, ct);
                return true;
            },
            ct
        );

    public Task<IReadOnlyList<ConsentRecord>> ListConsentAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    ) =>
        RunAsync<IReadOnlyList<ConsentRecord>>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT {ConsentColumns} FROM business.consent_entries WHERE tenant_id = @t AND relationship_id = @r AND {Family} ORDER BY recorded_at",
                    scope,
                    Id("c", contactId)
                );
                return await ReadAllAsync(cmd, ReadConsent, ct);
            },
            ct
        );

    public Task<int> RevokeConsentAsync(
        InboxScope scope,
        Guid contactId,
        IReadOnlyCollection<string> purposes,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"UPDATE business.consent_entries SET revoked_at = @at WHERE tenant_id = @t AND relationship_id = @r AND {Family} "
                        + "AND revoked_at IS NULL AND purpose = ANY(@p)",
                    scope,
                    Id("c", contactId),
                    List("p", purposes),
                    Time("at", at)
                );
                return await cmd.ExecuteNonQueryAsync(ct);
            },
            ct
        );

    public Task AddSuppressionAsync(
        InboxScope scope,
        string channel,
        string identityHash,
        string wording,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "INSERT INTO business.contact_suppressions (tenant_id, relationship_id, channel, identity_hash, wording, recorded_at) "
                        + "VALUES (@t, @r, @ch, @h, @w, @at) ON CONFLICT DO NOTHING",
                    scope,
                    Text("ch", channel),
                    Text("h", identityHash),
                    Text("w", wording.Length > 40 ? wording[..40] : wording),
                    Time("at", at)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task<bool> IsSuppressedAsync(
        InboxScope scope,
        string channel,
        string identityHash,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "SELECT 1 FROM business.contact_suppressions WHERE tenant_id = @t AND relationship_id = @r AND channel = @ch AND identity_hash = @h",
                    scope,
                    Text("ch", channel),
                    Text("h", identityHash)
                );
                return await cmd.ExecuteScalarAsync(ct) is not null;
            },
            ct
        );

    public Task AppendFieldAsync(
        InboxScope scope,
        Guid contactId,
        ContactField field,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "INSERT INTO business.contact_fields (field_id, tenant_id, relationship_id, contact_id, field_key, field_value, provenance, hidden, "
                        + "evidence_ref, written_by, recorded_at) VALUES (@id, @t, @r, @c, @k, @v, @p, @h, @e, @w, @at)",
                    scope,
                    Id("id", Guid.NewGuid()),
                    Id("c", contactId),
                    Text("k", field.Key),
                    Text("v", field.Value),
                    Text("p", field.Provenance),
                    Flag("h", field.Hidden),
                    Text("e", field.EvidenceRef),
                    Text("w", field.WrittenBy),
                    Time("at", field.RecordedAt)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task<IReadOnlyList<ContactField>> ListCurrentFieldsAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    ) =>
        RunAsync<IReadOnlyList<ContactField>>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "SELECT DISTINCT ON (field_key) field_key, field_value, provenance, hidden, evidence_ref, written_by, recorded_at "
                        + $"FROM business.contact_fields WHERE tenant_id = @t AND relationship_id = @r AND {Family} ORDER BY field_key, recorded_at DESC",
                    scope,
                    Id("c", contactId)
                );
                return await ReadAllAsync(
                    cmd,
                    r => new ContactField(
                        r.GetString(0),
                        r.GetString(1),
                        r.GetString(2),
                        r.GetBoolean(3),
                        r.IsDBNull(4) ? null : r.GetString(4),
                        r.GetString(5),
                        r.GetFieldValue<DateTimeOffset>(6)
                    ),
                    ct
                );
            },
            ct
        );

    public Task AddMergeProposalAsync(
        InboxScope scope,
        MergeProposalRecord p,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "INSERT INTO business.merge_proposals (proposal_id, tenant_id, relationship_id, contact_a, contact_b, evidence, confidence, state, "
                        + "created_at, decided_at, decided_by) VALUES (@id, @t, @r, @a, @b, @e, @cf, @st, @at, @da, @db)",
                    scope,
                    Id("id", p.ProposalId),
                    Id("a", p.ContactA),
                    Id("b", p.ContactB),
                    Text("e", p.Evidence),
                    Text("cf", p.Confidence),
                    Text("st", p.State),
                    Time("at", p.CreatedAt),
                    Time("da", p.DecidedAt),
                    Text("db", p.DecidedBy)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task<MergeProposalRecord?> GetMergeProposalAsync(
        InboxScope scope,
        Guid proposalId,
        CancellationToken ct
    ) =>
        RunAsync<MergeProposalRecord?>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT {MergeColumns} FROM business.merge_proposals WHERE tenant_id = @t AND relationship_id = @r AND proposal_id = @id",
                    scope,
                    Id("id", proposalId)
                );
                return (await ReadAllAsync(cmd, ReadMerge, ct)).FirstOrDefault();
            },
            ct
        );

    public Task<IReadOnlyList<MergeProposalRecord>> ListMergeProposalsAsync(
        InboxScope scope,
        string? state,
        CancellationToken ct
    ) =>
        RunAsync<IReadOnlyList<MergeProposalRecord>>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT {MergeColumns} FROM business.merge_proposals WHERE tenant_id = @t AND relationship_id = @r "
                        + "AND (@st::text IS NULL OR state = @st) ORDER BY created_at",
                    scope,
                    Text("st", state)
                );
                return await ReadAllAsync(cmd, ReadMerge, ct);
            },
            ct
        );

    public Task SetMergeProposalStateAsync(
        InboxScope scope,
        Guid proposalId,
        string state,
        string decidedBy,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "UPDATE business.merge_proposals SET state = @st, decided_by = @db, decided_at = @at "
                        + "WHERE tenant_id = @t AND relationship_id = @r AND proposal_id = @id",
                    scope,
                    Id("id", proposalId),
                    Text("st", state),
                    Text("db", decidedBy),
                    Time("at", at)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task MergeContactsAsync(
        InboxScope scope,
        Guid kept,
        Guid absorbed,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                foreach (
                    var table in new[] { "contact_identities", "consent_entries", "contact_sends" }
                )
                {
                    await using var move = Command(
                        c,
                        tx,
                        $"UPDATE business.{table} SET contact_id = @k WHERE tenant_id = @t AND relationship_id = @r AND contact_id = @a",
                        scope,
                        Id("k", kept),
                        Id("a", absorbed)
                    );
                    await move.ExecuteNonQueryAsync(ct);
                }
                await using var threads = Command(
                    c,
                    tx,
                    "UPDATE business.threads SET contact_id = @k, updated_at = @at WHERE tenant_id = @t AND relationship_id = @r AND contact_id = @a",
                    scope,
                    Id("k", kept),
                    Id("a", absorbed),
                    Time("at", at)
                );
                await threads.ExecuteNonQueryAsync(ct);
                await using var pointer = Command(
                    c,
                    tx,
                    "UPDATE business.contacts SET merged_into = @k, updated_at = @at WHERE tenant_id = @t AND relationship_id = @r AND contact_id = @a",
                    scope,
                    Id("k", kept),
                    Id("a", absorbed),
                    Time("at", at)
                );
                await pointer.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task<LeadCaseRecord?> GetLeadAsync(
        InboxScope scope,
        Guid contactId,
        CancellationToken ct
    ) =>
        RunAsync<LeadCaseRecord?>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT {LeadColumns} FROM business.lead_case_versions WHERE tenant_id = @t AND relationship_id = @r AND {Family} "
                        + "ORDER BY seq DESC LIMIT 1",
                    scope,
                    Id("c", contactId)
                );
                return (await ReadAllAsync(cmd, ReadLead, ct)).FirstOrDefault();
            },
            ct
        );

    public Task StartLeadAsync(InboxScope scope, LeadCaseRecord lead, CancellationToken ct) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await InsertLeadAsync(c, tx, scope, lead, ct);
                return true;
            },
            ct
        );

    public Task<LeadCaseRecord?> GetLeadByIdAsync(
        InboxScope scope,
        Guid leadId,
        CancellationToken ct
    ) =>
        RunAsync<LeadCaseRecord?>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT {LeadColumns} FROM business.lead_case_versions WHERE tenant_id = @t AND relationship_id = @r AND lead_id = @l "
                        + "ORDER BY version DESC LIMIT 1",
                    scope,
                    Id("l", leadId)
                );
                return (await ReadAllAsync(cmd, ReadLead, ct)).FirstOrDefault();
            },
            ct
        );

    public Task<bool> AppendLeadVersionAsync(
        InboxScope scope,
        LeadCaseRecord next,
        int expectedVersion,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "INSERT INTO business.lead_case_versions (lead_id, version, tenant_id, relationship_id, contact_id, thread_id, state, classification, "
                        + "source_ref, recorded_at) SELECT @l, @v, @t, @r, @c, @th, @st, @cl, @sr, @at "
                        + "WHERE (SELECT max(version) FROM business.lead_case_versions WHERE tenant_id = @t AND relationship_id = @r AND lead_id = @l) = @ev",
                    scope,
                    Id("l", next.LeadId),
                    Int("v", next.Version),
                    Id("c", next.ContactId),
                    Id("th", next.ThreadId),
                    Text("st", next.State),
                    Text("cl", next.Classification),
                    Text("sr", next.SourceRef),
                    Time("at", next.RecordedAt),
                    Int("ev", expectedVersion)
                );
                try
                {
                    return next.Version == expectedVersion + 1
                        && await cmd.ExecuteNonQueryAsync(ct) == 1;
                }
                catch (PostgresException error)
                    when (error.SqlState == PostgresErrorCodes.UniqueViolation)
                {
                    return false;
                }
            },
            ct
        );

    public Task<WebhookEventOutcome> RecordWebhookEventAsync(
        InboxScope scope,
        string channel,
        string eventId,
        string payloadDigest,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using (
                    var insert = Command(
                        c,
                        tx,
                        "INSERT INTO business.inbox_webhook_events (tenant_id, relationship_id, channel, event_id, payload_digest, received_at) "
                            + "VALUES (@t, @r, @ch, @e, @d, @at) ON CONFLICT DO NOTHING",
                        scope,
                        Text("ch", channel),
                        Text("e", eventId),
                        Text("d", payloadDigest),
                        Time("at", at)
                    )
                )
                    if (await insert.ExecuteNonQueryAsync(ct) == 1)
                        return WebhookEventOutcome.New;
                await using var read = Command(
                    c,
                    tx,
                    "SELECT payload_digest FROM business.inbox_webhook_events WHERE tenant_id = @t AND relationship_id = @r AND channel = @ch AND event_id = @e",
                    scope,
                    Text("ch", channel),
                    Text("e", eventId)
                );
                return (string?)await read.ExecuteScalarAsync(ct) == payloadDigest
                    ? WebhookEventOutcome.Replay
                    : WebhookEventOutcome.Conflict;
            },
            ct
        );

    public Task AppendSendAsync(
        InboxScope scope,
        Guid contactId,
        string purpose,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "INSERT INTO business.contact_sends (send_id, tenant_id, relationship_id, contact_id, purpose, sent_at) VALUES (@id, @t, @r, @c, @p, @at)",
                    scope,
                    Id("id", Guid.NewGuid()),
                    Id("c", contactId),
                    Text("p", purpose),
                    Time("at", at)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task<IReadOnlyList<(string Purpose, DateTimeOffset At)>> ListSendsAsync(
        InboxScope scope,
        Guid contactId,
        DateTimeOffset since,
        CancellationToken ct
    ) =>
        RunAsync<IReadOnlyList<(string Purpose, DateTimeOffset At)>>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    $"SELECT purpose, sent_at FROM business.contact_sends WHERE tenant_id = @t AND relationship_id = @r AND {Family} AND sent_at >= @since ORDER BY sent_at",
                    scope,
                    Id("c", contactId),
                    Time("since", since)
                );
                return await ReadAllAsync(
                    cmd,
                    r => (r.GetString(0), r.GetFieldValue<DateTimeOffset>(1)),
                    ct
                );
            },
            ct
        );

    public Task<bool> EraseContactAsync(
        InboxScope scope,
        Guid contactId,
        string requestedBy,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "SELECT business.wc219_erase_contact(@t, @r, @c, @by, @at)",
                    scope,
                    Id("c", contactId),
                    Text("by", requestedBy),
                    Time("at", at)
                );
                return Convert.ToInt32(await cmd.ExecuteScalarAsync(ct)) > 0;
            },
            ct
        );

    public Task AppendEventAsync(InboxScope scope, InboxEvent e, CancellationToken ct) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "INSERT INTO business.inbox_outbox (event_id, tenant_id, relationship_id, event_type, contact_id, thread_id, body, created_at) "
                        + "VALUES (@id, @t, @r, @ty, @c, @th, @b, @at) ON CONFLICT (event_id) DO NOTHING",
                    scope,
                    Id("id", e.EventId),
                    Text("ty", e.Type),
                    Id("c", e.ContactId),
                    Id("th", e.ThreadId),
                    Text("b", e.Body),
                    Time("at", e.CreatedAt)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );

    public Task<IReadOnlyList<InboxEvent>> ListEventsAsync(
        InboxScope scope,
        bool pendingOnly,
        int take,
        CancellationToken ct
    ) =>
        RunAsync<IReadOnlyList<InboxEvent>>(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "SELECT event_id, event_type, contact_id, thread_id, body, created_at FROM business.inbox_outbox "
                        + "WHERE tenant_id = @t AND relationship_id = @r AND (NOT @p OR delivered_at IS NULL) ORDER BY seq LIMIT @n",
                    scope,
                    Flag("p", pendingOnly),
                    Int("n", take)
                );
                return await ReadAllAsync(
                    cmd,
                    r => new InboxEvent(
                        r.GetGuid(0),
                        r.GetString(1),
                        r.IsDBNull(2) ? null : r.GetGuid(2),
                        r.IsDBNull(3) ? null : r.GetGuid(3),
                        r.GetString(4),
                        r.GetFieldValue<DateTimeOffset>(5)
                    ),
                    ct
                );
            },
            ct
        );

    public Task MarkEventDeliveredAsync(
        InboxScope scope,
        Guid eventId,
        DateTimeOffset at,
        CancellationToken ct
    ) =>
        RunAsync(
            scope,
            async (c, tx) =>
            {
                await using var cmd = Command(
                    c,
                    tx,
                    "UPDATE business.inbox_outbox SET delivered_at = @at WHERE tenant_id = @t AND relationship_id = @r AND event_id = @id",
                    scope,
                    Id("id", eventId),
                    Time("at", at)
                );
                await cmd.ExecuteNonQueryAsync(ct);
                return true;
            },
            ct
        );
}
