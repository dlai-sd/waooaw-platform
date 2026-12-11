// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §6, §10 GJ-R002, GJ-R006, GJ-R009, GJ-R010, GJ-R023 (WC219-R002, WC219-R004, WC219-R011, WC219-R013, WC219-R015, WC219-R018, WC219-R019)
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22, ADR-068

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Inbox;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Inbox;

/// <summary>One PostgreSQL with the real migrations of the Contact Book, replayed once to prove they are idempotent, and the application role the services really use.</summary>
public sealed class Wc219AInboxDatabase : IAsyncLifetime
{
    private static readonly string[] Migrations =
    [
        "infrastructure/postgres/init/99zzzzzzzz-wc212-04-observations.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-03-context-facts.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-04-improvement-ledger.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc213-05-retention-and-erasure.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc217-03-booking-holds.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc219-a1-inbox-contact-book.sql",
        "infrastructure/postgres/init/99zzzzzzzz-wc219-a2-booking-holds-contact.sql",
    ];

    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("inbox")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public string App { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        await ExecuteAsync(
            "CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'app-password'; CREATE SCHEMA business AUTHORIZATION bp_owner; "
                + "GRANT USAGE ON SCHEMA business TO business_app;"
        );
        foreach (var migration in Migrations)
        {
            var sql = await File.ReadAllTextAsync(RepositoryPaths.Resolve(migration));
            await ExecuteAsync(sql);
            await ExecuteAsync(sql);
        }
        App = new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "business_app",
            Password = "app-password",
        }.ConnectionString;
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    /// <summary>Runs as the owner of the container (a superuser), the way an operator or a migration would.</summary>
    public async Task<object?> ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }

    /// <summary>Runs as the application role with row security set for one tenant and one relationship.</summary>
    public async Task<object?> AsAppAsync(
        InboxScope scope,
        string sql,
        params (string Name, object Value)[] parameters
    )
    {
        await using var connection = new NpgsqlConnection(App);
        await connection.OpenAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        await using (
            var set = new NpgsqlCommand(
                "SELECT set_config('app.current_tenant_id', @t, true), set_config('app.current_relationship_id', @r, true)",
                connection,
                transaction
            )
        )
        {
            set.Parameters.AddWithValue("t", scope.TenantId.ToString("D"));
            set.Parameters.AddWithValue("r", scope.RelationshipId.ToString("D"));
            await set.ExecuteNonQueryAsync();
        }
        await using var command = new NpgsqlCommand(sql, connection, transaction);
        foreach (var (name, value) in parameters)
            command.Parameters.AddWithValue(name, value);
        var result = await command.ExecuteScalarAsync();
        await transaction.CommitAsync();
        return result;
    }

    public async Task ResetAsync() =>
        await ExecuteAsync(
            "TRUNCATE business.contacts, business.contact_identities, business.contact_fields, business.threads, business.consent_entries, "
                + "business.contact_suppressions, business.merge_proposals, business.lead_case_versions, business.inbox_webhook_events, "
                + "business.contact_sends, business.inbox_outbox, business.booking_holds, business.memory_deletion_records"
        );
}

public sealed class Wc219AInboxPostgresTests(Wc219AInboxDatabase database)
    : IClassFixture<Wc219AInboxDatabase>
{
    private const string Meera = "+91 98765 43210";
    private static readonly InboxScope A = InboxRig.Scope;
    private static readonly InboxScope B = InboxRig.OtherScope;
    private static readonly DateTimeOffset Slot = InboxRig.Start.AddDays(3);

    private InboxRig Rig() => new(new PostgresInboxStore(database.App));

    private async Task<long> CountAsync(InboxScope scope, string table) =>
        (long)(await database.AsAppAsync(scope, $"SELECT count(*) FROM business.{table}"))!;

    private async Task<string> DumpAsync()
    {
        var tables = new[]
        {
            "contacts",
            "contact_identities",
            "contact_fields",
            "threads",
            "consent_entries",
            "contact_suppressions",
            "merge_proposals",
            "lead_case_versions",
            "inbox_webhook_events",
            "contact_sends",
            "inbox_outbox",
        };
        var parts = new List<string>();
        foreach (var table in tables)
            parts.Add(
                (string?)
                    await database.ExecuteAsync(
                        $"SELECT coalesce(string_agg(t::text, ' | '), '') FROM business.{table} t"
                    )
                    ?? ""
            );
        return string.Join("\n", parts);
    }

    // ───────────────────────── WC219-R011 / R002 / R019 on PostgreSQL ─────────────────────────

    [Fact]
    public async Task AMessageFromAnAdCreatesTheContactThreadConsentAndLeadInPostgresWithOnlyHashesAndMaskedForms()
    {
        await database.ResetAsync();
        var rig = Rig();

        var inbound = await rig.MessageAsync(
            Meera,
            "Call me on 9876543210",
            InboxChannels.WhatsApp
        );

        var card = await rig.Contacts.GetCardAsync(A, inbound.ContactId, default);
        Assert.Equal("captured", card.Stage);
        Assert.Equal(new CardSource("ad", "cmp_trial_look"), card.Source);
        Assert.Equal(ConsentPurposes.Reply, Assert.Single(card.Consent).Purpose);
        Assert.Equal("CAPTURED", card.Lead!.State);
        Assert.Equal(ThreadStates.Open, card.Thread!.State);
        var dump = await DumpAsync();
        Assert.DoesNotContain("98765", dump, StringComparison.Ordinal);
        Assert.DoesNotContain("919876543210", dump, StringComparison.Ordinal);
        Assert.Contains("+xxxxxxxxxx10", dump, StringComparison.Ordinal);
        // A second message of the same person reuses the contact.
        Assert.Equal(
            inbound.ContactId,
            (
                await rig.MessageAsync("0091 98765 43210", "Friday?", InboxChannels.WhatsApp)
            ).ContactId
        );
        Assert.Equal(1, await CountAsync(A, "contacts"));
    }

    [Fact]
    public async Task TheSamePersonInTwoRelationshipsIsTwoContactsWithTwoHashesAndNeitherSeesTheOther()
    {
        await database.ResetAsync();
        var rig = Rig();
        var mine = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var theirs = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp, scope: B);

        Assert.NotEqual(mine.ContactId, theirs.ContactId);
        Assert.Equal(
            2,
            (long)
                (
                    await database.ExecuteAsync(
                        "SELECT count(DISTINCT identity_hash) FROM business.contact_identities"
                    )
                )!
        );
        Assert.Equal(1, await CountAsync(A, "contacts"));
        Assert.Equal(1, await CountAsync(B, "contacts"));
        Assert.Equal(
            InboxCodes.ContactNotFound,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Contacts.GetCardAsync(A, theirs.ContactId, default)
                )
            ).Code
        );
        // With no scope set the application role sees nothing at all.
        await using var connection = new NpgsqlConnection(database.App);
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(
            "SELECT count(*) FROM business.contacts",
            connection
        );
        Assert.Equal(0L, (long)(await command.ExecuteScalarAsync())!);
    }

    [Fact]
    public async Task ARowOfAnotherRelationshipCannotBeWrittenUnderThisScope()
    {
        await database.ResetAsync();
        var error = await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                A,
                "INSERT INTO business.contacts (contact_id, tenant_id, relationship_id, source_type) VALUES (gen_random_uuid(), @t, @r, 'ad')",
                ("t", InboxRig.Tenant),
                ("r", InboxRig.OtherRelationship)
            )
        );
        Assert.Equal(PostgresErrorCodes.InsufficientPrivilege, error.SqlState);
    }

    // ───────────────────────── WC219-R013 / R014 / R012 ─────────────────────────

    [Fact]
    public async Task TheOwnerTypingMutesTheThreadInPostgresBeforeTheNextReplyEvenWhenTheyRace()
    {
        await database.ResetAsync();
        for (var round = 0; round < 4; round++)
        {
            var rig = Rig();
            var inbound = await rig.MessageAsync(
                $"+91 90000 1000{round}",
                channel: InboxChannels.WhatsApp
            );
            var replies = Enumerable
                .Range(0, 6)
                .Select(_ =>
                    Task.Run(async () =>
                    {
                        try
                        {
                            await rig.Threads.AcceptAgentReplyAsync(
                                A,
                                inbound.ThreadId,
                                null,
                                default
                            );
                            return true;
                        }
                        catch (InboxException error) when (error.Code == InboxCodes.ThreadMuted)
                        {
                            return false;
                        }
                    })
                )
                .ToList();
            await Task.Run(() => rig.Threads.TakeOverAsync(A, inbound.ThreadId, default));

            var late = await Assert.ThrowsAsync<InboxException>(() =>
                rig.Threads.AcceptAgentReplyAsync(A, inbound.ThreadId, null, default)
            );
            Assert.Equal(InboxCodes.ThreadMuted, late.Code);
            var accepted = (await Task.WhenAll(replies)).Count(ok => ok);
            Assert.Equal(
                accepted,
                (
                    await rig.Store.ListSendsAsync(
                        A,
                        inbound.ContactId,
                        InboxRig.Start.AddDays(-1),
                        default
                    )
                ).Count
            );
        }
    }

    [Fact]
    public async Task StopIsKeptInPostgresAsASuppressionEntryThatNoOneCanChangeOrDelete()
    {
        await database.ResetAsync();
        var rig = Rig();
        var inbound = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        await rig.Consent.RecordOptInAsync(
            A,
            inbound.ContactId,
            InboxChannels.WhatsApp,
            ConsentPurposes.Marketing,
            "Yes",
            default
        );

        await rig.MessageAsync(Meera, "STOP", InboxChannels.WhatsApp);

        var entries = await rig.Store.ListConsentAsync(A, inbound.ContactId, default);
        Assert.DoesNotContain(entries, e => e.Live && e.Purpose == ConsentPurposes.Marketing);
        Assert.Equal(1L, await CountAsync(A, "contact_suppressions"));
        Assert.Equal(
            "STOP",
            (string?)
                await database.ExecuteAsync("SELECT wording FROM business.contact_suppressions")
        );
        foreach (
            var sql in new[]
            {
                "UPDATE business.contact_suppressions SET wording = 'x'",
                "DELETE FROM business.contact_suppressions",
            }
        )
            Assert.Contains(
                "suppression_kept",
                (
                    await Assert.ThrowsAsync<PostgresException>(() => database.ExecuteAsync(sql))
                ).MessageText,
                StringComparison.Ordinal
            );
        // The application role has no grant to delete either.
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(A, "DELETE FROM business.contact_suppressions")
        );
    }

    [Fact]
    public async Task HerOwnTypedLinkMergesTwoContactsInPostgres()
    {
        await database.ResetAsync();
        var rig = Rig();
        var whatsApp = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        await rig.Contacts.WriteFactAsync(
            A,
            whatsApp.ContactId,
            "service",
            "bridal",
            Provenances.Said,
            "m-1",
            "platform",
            default
        );

        var instagram = await rig.MessageAsync(
            "meera.k",
            "That is my number",
            InboxChannels.Instagram,
            typedChannel: InboxChannels.WhatsApp,
            typedIdentity: Meera
        );

        Assert.True(instagram.Merged);
        Assert.Equal(whatsApp.ContactId, instagram.ContactId);
        var card = await rig.Contacts.GetCardAsync(A, whatsApp.ContactId, default);
        Assert.Equal(2, card.Identities.Count);
        Assert.Equal("bridal", Assert.Single(card.Fields).Value);
        Assert.Equal(2, (await rig.Store.ListConsentAsync(A, whatsApp.ContactId, default)).Count);
        var proposal = Assert.Single(
            await rig.Store.ListMergeProposalsAsync(A, MergeStates.Merged, default)
        );
        Assert.Equal(MergeConfidences.TypedLink, proposal.Confidence);
        // The absorbed contact reads as the kept one, and a weak proposal on two other contacts waits for the owner.
        var absorbed =
            proposal.ContactA == whatsApp.ContactId ? proposal.ContactB : proposal.ContactA;
        Assert.Equal(
            whatsApp.ContactId,
            (await rig.Contacts.GetCardAsync(A, absorbed, default)).ContactId
        );
        var other = await rig.MessageAsync("+91 90000 55555", channel: InboxChannels.WhatsApp);
        var weak = await rig.Merges.ProposeAsync(
            A,
            whatsApp.ContactId,
            other.ContactId,
            [new MergeEvidence(MergeProposalService.SameDate)],
            default
        );
        Assert.Single(await rig.Merges.ListOpenAsync(A, default));
        var decided = await rig.Merges.DecideAsync(
            A,
            weak.Proposal.ProposalId,
            true,
            "owner:1",
            default
        );
        Assert.NotNull(decided.MergedInto);
        Assert.Empty(await rig.Merges.ListOpenAsync(A, default));
    }

    // ───────────────────────── WC219-R015 and WC219-R004 ─────────────────────────

    private async Task HoldAsync(
        InboxScope scope,
        string contactRef,
        DateTimeOffset slot,
        string state = "HELD",
        string? paymentRef = null
    ) =>
        await database.AsAppAsync(
            scope,
            "INSERT INTO business.booking_holds (hold_id, tenant_id, relationship_id, contact_ref, service, slot_start, slot_end, state, hold_expires_at, payment_ref) "
                + "VALUES (gen_random_uuid(), @t, @r, @c, 'svc', @s, @e, @st, @x, @p)",
            ("t", scope.TenantId),
            ("r", scope.RelationshipId),
            ("c", contactRef),
            ("s", slot),
            ("e", slot.AddHours(1)),
            ("st", state),
            ("x", slot.AddHours(-1)),
            ("p", (object?)paymentRef ?? DBNull.Value)
        );

    [Fact]
    public async Task ErasureRemovesTheContactAndHerBookingsAndKeepsTheSuppressionEntry()
    {
        await database.ResetAsync();
        var rig = Rig();
        var meera = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var other = await rig.MessageAsync("+91 90000 77777", channel: InboxChannels.WhatsApp);
        await rig.Contacts.WriteFactAsync(
            A,
            meera.ContactId,
            "service",
            "bridal",
            Provenances.Said,
            "m-1",
            "platform",
            default
        );
        await rig.MessageAsync(Meera, "STOP", InboxChannels.WhatsApp);
        await HoldAsync(A, meera.ContactId.ToString("D"), Slot);
        await HoldAsync(A, other.ContactId.ToString("D"), Slot.AddDays(1));

        Assert.True(await rig.Contacts.EraseAsync(A, meera.ContactId, "owner:1", default));

        Assert.Null(await rig.Store.GetContactAsync(A, meera.ContactId, default));
        Assert.Null(await rig.Store.GetLeadAsync(A, meera.ContactId, default));
        Assert.Empty(await rig.Store.ListConsentAsync(A, meera.ContactId, default));
        Assert.Empty(await rig.Store.ListCurrentFieldsAsync(A, meera.ContactId, default));
        Assert.Equal(1L, await CountAsync(A, "contact_suppressions"));
        Assert.Equal(1L, await CountAsync(A, "booking_holds"));
        Assert.NotNull(await rig.Store.GetContactAsync(A, other.ContactId, default));
        Assert.Equal(
            1,
            (int)
                (
                    await database.ExecuteAsync(
                        "SELECT rows_removed FROM business.memory_deletion_records WHERE source_table = 'booking_holds' AND reason = 'ERASURE'"
                    )
                )!
        );
        Assert.True(
            (long)
                (
                    await database.ExecuteAsync(
                        "SELECT count(*) FROM business.memory_deletion_records WHERE source_table = 'contacts' AND rows_removed = 1"
                    )
                )! >= 1
        );
        Assert.False(await rig.Contacts.EraseAsync(A, meera.ContactId, "owner:1", default));
        // A new message of hers starts a new contact that is born suppressed.
        var again = await rig.MessageAsync(Meera, "Hello again", InboxChannels.WhatsApp);
        var reader = new ContactThreadReader(rig.Configuration, rig.Store, rig.Clock);
        Assert.True(
            (
                await reader.ReadAsync(
                    A.TenantId,
                    A.RelationshipId,
                    again.ContactId.ToString("D"),
                    default
                )
            )!.StopReceived
        );
        // The scope must be the one of the call.
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                B,
                "SELECT business.wc219_erase_contact(@t, @r, @c, 'x')",
                ("t", A.TenantId),
                ("r", A.RelationshipId),
                ("c", other.ContactId)
            )
        );
    }

    [Fact]
    public async Task ErasureOfAMergedContactRemovesTheContactsMergedIntoItInPostgres()
    {
        await database.ResetAsync();
        var rig = Rig();
        var whatsApp = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var instagram = await rig.MessageAsync(
            "meera.k",
            channel: InboxChannels.Instagram,
            typedChannel: InboxChannels.WhatsApp,
            typedIdentity: Meera
        );
        Assert.True(instagram.Merged);
        await rig.Contacts.WriteFactAsync(
            A,
            whatsApp.ContactId,
            "place",
            "Pune",
            Provenances.Said,
            "m-1",
            "p",
            default
        );

        Assert.True(await rig.Contacts.EraseAsync(A, whatsApp.ContactId, "owner:1", default));

        Assert.Equal(0L, await CountAsync(A, "contacts"));
        Assert.Equal(0L, await CountAsync(A, "threads"));
        Assert.Equal(0L, await CountAsync(A, "contact_fields"));
        Assert.Equal(0L, await CountAsync(A, "merge_proposals"));
        Assert.Equal(0L, await CountAsync(A, "contact_identities"));
    }

    [Fact]
    public async Task BookingHoldsLiveInTheContactBookUnderRowSecurityWithOneLiveHoldPerOwnerAndSlotAndAnOpaquePaymentReference()
    {
        await database.ResetAsync();
        var rig = Rig();
        var meera = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var contactRef = meera.ContactId.ToString("D");

        await HoldAsync(A, contactRef, Slot, paymentRef: "pay_abc-123");

        // One live hold per owner and slot, by the database.
        var second = await Assert.ThrowsAsync<PostgresException>(() =>
            HoldAsync(A, contactRef, Slot)
        );
        Assert.Equal(PostgresErrorCodes.UniqueViolation, second.SqlState);
        // The same slot of another owner is a different slot.
        await HoldAsync(B, contactRef, Slot);
        // A cancelled hold frees the slot.
        await database.ExecuteAsync(
            "UPDATE business.booking_holds SET state = 'CANCELLED' WHERE relationship_id = '"
                + A.RelationshipId
                + "'"
        );
        await HoldAsync(A, contactRef, Slot);
        // The payment reference is opaque: no spaces, no credentials-looking free text.
        var opaque = await Assert.ThrowsAsync<PostgresException>(() =>
            HoldAsync(A, contactRef, Slot.AddDays(1), paymentRef: "key = rzp live secret")
        );
        Assert.Equal(PostgresErrorCodes.CheckViolation, opaque.SqlState);
        // Row security: each relationship sees only its own holds.
        Assert.Equal(2L, await CountAsync(A, "booking_holds"));
        Assert.Equal(1L, await CountAsync(B, "booking_holds"));
        // A hold is found by the contact reference inside the relationship.
        Assert.Equal(
            2L,
            await database.AsAppAsync(
                A,
                "SELECT count(*) FROM business.booking_holds WHERE contact_ref = @c",
                ("c", contactRef)
            )
        );
    }

    [Fact]
    public async Task RetentionKeepsTheContactBookFor90DaysAfterTheRelationshipAndErasureOfTheRelationshipTakesItAllButTheSuppression()
    {
        await database.ResetAsync();
        var rig = Rig();
        var meera = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        await rig.MessageAsync(Meera, "STOP", InboxChannels.WhatsApp);
        var theirs = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp, scope: B);
        await HoldAsync(A, meera.ContactId.ToString("D"), Slot);
        var ended = InboxRig.Start;

        const string purge =
            "SELECT business.wc219_purge_contact_book_after_relationship(@t, @r, @ended, @asof)";
        Assert.Equal(
            0,
            await database.AsAppAsync(
                A,
                purge,
                ("t", A.TenantId),
                ("r", A.RelationshipId),
                ("ended", ended),
                ("asof", ended.AddDays(89))
            )
        );
        Assert.Equal(1L, await CountAsync(A, "contacts"));
        Assert.Equal(1L, await CountAsync(A, "booking_holds"));

        var removed = (int)
            (
                await database.AsAppAsync(
                    A,
                    purge,
                    ("t", A.TenantId),
                    ("r", A.RelationshipId),
                    ("ended", ended),
                    ("asof", ended.AddDays(91))
                )
            )!;

        Assert.True(removed >= 2);
        Assert.Equal(0L, await CountAsync(A, "contacts"));
        Assert.Equal(0L, await CountAsync(A, "booking_holds"));
        Assert.Equal(1L, await CountAsync(A, "contact_suppressions"));
        Assert.Equal(1L, await CountAsync(B, "contacts"));
        Assert.NotNull(await rig.Store.GetContactAsync(B, theirs.ContactId, default));

        // Erasure of the whole relationship, in the scope of the call only.
        await Assert.ThrowsAsync<PostgresException>(() =>
            database.AsAppAsync(
                A,
                "SELECT business.wc219_erase_contact_book(@t, @r, 'x')",
                ("t", B.TenantId),
                ("r", B.RelationshipId)
            )
        );
        await database.AsAppAsync(
            B,
            "SELECT business.wc219_erase_contact_book(@t, @r, 'owner:1')",
            ("t", B.TenantId),
            ("r", B.RelationshipId)
        );
        Assert.Equal(0L, await CountAsync(B, "contacts"));
    }

    [Fact]
    public async Task HistoryIsAppendOnlyAndTheApplicationRoleCannotRewriteIt()
    {
        await database.ResetAsync();
        var rig = Rig();
        var meera = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        await rig.Contacts.WriteFactAsync(
            A,
            meera.ContactId,
            "service",
            "bridal",
            Provenances.Said,
            "m-1",
            "p",
            default
        );
        var (body, signature) = FakeChannel.Inbound(
            InboxRig.ChannelSecret,
            A,
            "evt-append",
            "+91 90000 88888",
            "Hello"
        );
        await rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default);

        foreach (
            var table in new[] { "lead_case_versions", "contact_fields", "inbox_webhook_events" }
        )
        {
            var update =
                table == "lead_case_versions" ? "state = 'WON'"
                : table == "contact_fields" ? "field_value = 'x'"
                : "payload_digest = repeat('a', 64)";
            // The application role has no grant to update them at all; the owner is refused by the trigger.
            await Assert.ThrowsAsync<PostgresException>(() =>
                database.AsAppAsync(A, $"UPDATE business.{table} SET {update}")
            );
            Assert.Contains(
                "append_only_row",
                (
                    await Assert.ThrowsAsync<PostgresException>(() =>
                        database.ExecuteAsync($"UPDATE business.{table} SET {update}")
                    )
                ).MessageText,
                StringComparison.Ordinal
            );
            Assert.Contains(
                "append_only_row",
                (
                    await Assert.ThrowsAsync<PostgresException>(() =>
                        database.ExecuteAsync($"DELETE FROM business.{table}")
                    )
                ).MessageText,
                StringComparison.Ordinal
            );
        }
    }

    // ───────────────────────── store behaviour on PostgreSQL ─────────────────────────

    [Fact]
    public async Task TheReceiverAndTheLeadCaseWorkOnPostgresWithRepeatsConflictsAndVersionChecks()
    {
        await database.ResetAsync();
        var rig = Rig();
        var (body, signature) = FakeChannel.Inbound(
            InboxRig.ChannelSecret,
            A,
            "evt-pg-1",
            Meera,
            "Hello",
            "ad",
            "cmp_trial_look"
        );
        var first = await rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default);
        var repeat = await rig.Receiver.ReceiveAsync(InboxChannels.Fake, body, signature, default);
        Assert.Equal(("accepted", "ignored"), (first.Status, repeat.Status));
        var (changed, changedSignature) = FakeChannel.Inbound(
            InboxRig.ChannelSecret,
            A,
            "evt-pg-1",
            Meera,
            "Different"
        );
        Assert.Equal(
            InboxCodes.IdempotencyConflict,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Receiver.ReceiveAsync(
                        InboxChannels.Fake,
                        changed,
                        changedSignature,
                        default
                    )
                )
            ).Code
        );

        var contactId = first.Result!.ContactId;
        var lead = (await rig.Store.GetLeadAsync(A, contactId, default))!;
        var next = await rig.Leads.TransitionAsync(
            A,
            contactId,
            "ACKNOWLEDGEMENT_PENDING",
            "CAPTURED",
            default
        );
        Assert.Equal(2, next.Version);
        // A writer holding the old version is refused by the database.
        Assert.False(
            await rig.Store.AppendLeadVersionAsync(
                A,
                lead with
                {
                    Version = 2,
                    State = "SPAM",
                },
                1,
                default
            )
        );
        Assert.False(
            await rig.Store.AppendLeadVersionAsync(A, next with { Version = 5 }, 2, default)
        );
        Assert.True(
            await rig.Store.AppendLeadVersionAsync(
                A,
                next with
                {
                    Version = 3,
                    State = "ACKNOWLEDGED",
                },
                2,
                default
            )
        );
        Assert.Equal(3, (await rig.Store.GetLeadByIdAsync(A, lead.LeadId, default))!.Version);
        Assert.Null(await rig.Store.GetLeadByIdAsync(B, lead.LeadId, default));
        Assert.Equal(
            "acknowledgement_pending",
            (await rig.Store.GetContactAsync(A, contactId, default))!.Stage
        );
    }

    [Fact]
    public async Task TheStoreRefusesADuplicateIdentityAndUpdatesTheContactAndTheOutboxOnPostgres()
    {
        await database.ResetAsync();
        var rig = Rig();
        var inbound = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        var identity = rig.Hasher.Create(
            A.RelationshipId,
            InboxChannels.WhatsApp,
            Meera,
            Provenances.Said
        );
        Assert.Equal(
            InboxCodes.IdempotencyConflict,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Store.AddIdentityAsync(A, inbound.ContactId, identity, default)
                )
            ).Code
        );
        var duplicate = new ContactRecord(
            Guid.NewGuid(),
            null,
            "en-IN",
            "captured",
            null,
            "ad",
            null,
            null,
            InboxRig.Start,
            InboxRig.Start
        );
        var thread = new ThreadRecord(
            Guid.NewGuid(),
            duplicate.ContactId,
            "whatsapp",
            ThreadStates.Open,
            null,
            null,
            false,
            null,
            InboxRig.Start
        );
        var lead = rig.Leads.NewCase(duplicate.ContactId, thread.ThreadId, "ad");
        Assert.Equal(
            InboxCodes.IdempotencyConflict,
            (
                await Assert.ThrowsAsync<InboxException>(() =>
                    rig.Store.CreateContactAsync(
                        A,
                        duplicate,
                        identity,
                        thread,
                        rig.Consent.NewEnquiryConsent(duplicate.ContactId, "whatsapp", lead.LeadId),
                        lead,
                        default
                    )
                )
            ).Code
        );
        Assert.Equal(1L, await CountAsync(A, "contacts"));

        await rig.Store.UpdateContactAsync(
            A,
            inbound.ContactId,
            "Meera K",
            "hi-IN",
            null,
            "too_far",
            InboxRig.Start.AddHours(1),
            default
        );
        var contact = (await rig.Store.GetContactAsync(A, inbound.ContactId, default))!;
        Assert.Equal(
            ("Meera K", "hi-IN", "captured", "too_far"),
            (contact.DisplayName, contact.Language, contact.Stage, contact.LostReason)
        );

        var events = await rig.Store.ListEventsAsync(A, true, 10, default);
        Assert.NotEmpty(events);
        await rig.Store.MarkEventDeliveredAsync(A, events[0].EventId, InboxRig.Start, default);
        Assert.Equal(
            events.Count - 1,
            (await rig.Store.ListEventsAsync(A, true, 10, default)).Count
        );
        await rig.Store.AppendEventAsync(A, events[0], default);
        Assert.Equal(events.Count, (await rig.Store.ListEventsAsync(A, false, 10, default)).Count);
        Assert.Empty(
            await rig.Store.ListSendsAsync(
                A,
                inbound.ContactId,
                InboxRig.Start.AddDays(-1),
                default
            )
        );
        Assert.Empty(await rig.Store.ListMergeProposalsAsync(A, MergeStates.Proposed, default));
        Assert.Null(await rig.Store.GetMergeProposalAsync(A, Guid.NewGuid(), default));
        Assert.Null(await rig.Store.FindThreadAsync(A, Guid.NewGuid(), null, default));
    }

    [Fact]
    public async Task AHandoverRaisesTheOwnerItemOnPostgresAndAClosedThreadReopensWithANewLead()
    {
        await database.ResetAsync();
        var rig = Rig();
        var inbound = await rig.MessageAsync(Meera, channel: InboxChannels.WhatsApp);
        await rig.WalkAsync(inbound.ContactId, "ACKNOWLEDGEMENT_PENDING", "ACKNOWLEDGED");

        var thread = await rig.Threads.HandoverAsync(
            A,
            inbound.ThreadId,
            "She asked for a discount",
            "HIGH_VALUE",
            default
        );

        Assert.Equal(ThreadStates.WaitingOwner, thread.State);
        Assert.Equal([inbound.ThreadId], rig.Notifier.Opened);
        Assert.Equal(
            LeadStates.HumanTakeover,
            (await rig.Store.GetLeadAsync(A, inbound.ContactId, default))!.State
        );
        Assert.Equal(
            "She asked for a discount",
            (await rig.Store.GetThreadAsync(A, inbound.ThreadId, default))!.HandoverSummary
        );
        await rig.Threads.TakeOverAsync(A, inbound.ThreadId, default);
        await rig.Threads.CloseAsync(A, inbound.ThreadId, default);

        var again = await rig.MessageAsync(Meera, "Hello once more", InboxChannels.WhatsApp);

        Assert.Equal(
            ThreadStates.Open,
            (await rig.Store.GetThreadAsync(A, again.ThreadId, default))!.State
        );
        Assert.Equal(1, (await rig.Store.GetLeadAsync(A, again.ContactId, default))!.Version);
        await rig.Store.MarkAssistantIntroducedAsync(A, again.ThreadId, default);
        Assert.True(
            (await rig.Store.GetThreadAsync(A, again.ThreadId, default))!.AssistantIntroduced
        );
    }
}
