// Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R037, WC218-R039, WC218-R040, WC218-R055
// Constitutional basis: C-023, C-043, C-056, C-059, C-062, C-063, ADR-066, ADR-069

using Npgsql;
using Testcontainers.PostgreSql;
using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Ads;

/// <summary>
/// One PostgreSQL with the real tables of the Ad Spend Wallet and its ledger (cut from the platform's own table script, with stand-ins for
/// the three parents they point at) and the real migration of the paid advertising executor, replayed once to prove it is idempotent, and
/// the application role the service really uses.
/// </summary>
public sealed class Wc218AdsDatabase : IAsyncLifetime
{
    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("pgvector/pgvector:pg16")
        .WithDatabase("ads")
        .WithUsername("test_owner")
        .WithPassword("owner-password")
        .Build();

    public string App { get; private set; } = null!;

    public async Task InitializeAsync()
    {
        await _postgres.StartAsync();
        var tables = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve("infrastructure/postgres/init/03-enums-and-tables.sql")
        );
        var from = tables.IndexOf(
            "CREATE TABLE IF NOT EXISTS business.ad_spend_wallets (",
            StringComparison.Ordinal
        );
        var to = tables.IndexOf(
            "CREATE TABLE IF NOT EXISTS institutional.dma_performance_portfolio",
            StringComparison.Ordinal
        );
        var ledger = tables[from..to];
        await ExecuteAsync(
            "CREATE ROLE bp_owner; CREATE ROLE business_app LOGIN PASSWORD 'app-password'; CREATE SCHEMA business AUTHORIZATION bp_owner; "
                + "GRANT USAGE ON SCHEMA business TO business_app; "
                + "CREATE TABLE business.organisations (id UUID PRIMARY KEY); "
                + "CREATE TABLE business.employment_contracts (id UUID PRIMARY KEY); "
                + "CREATE TABLE business.customer_ad_accounts (id UUID PRIMARY KEY); "
                + ledger
                + " ALTER TABLE business.ad_spend_wallets OWNER TO bp_owner; ALTER TABLE business.ad_spend_ledger OWNER TO bp_owner; "
                + "ALTER TYPE ad_spend_transaction_type OWNER TO bp_owner;"
        );
        var migration = await File.ReadAllTextAsync(
            RepositoryPaths.Resolve(
                "infrastructure/postgres/init/99zzzzzzzz-wc218-31-ads-executor.sql"
            )
        );
        await ExecuteAsync(migration);
        await ExecuteAsync(migration);
        App = new NpgsqlConnectionStringBuilder(_postgres.GetConnectionString())
        {
            Username = "business_app",
            Password = "app-password",
        }.ConnectionString;
    }

    public async Task DisposeAsync() => await _postgres.DisposeAsync();

    /// <summary>Runs as the container's superuser, the way an operator or a migration would.</summary>
    public async Task<object?> ExecuteAsync(string sql)
    {
        await using var connection = new NpgsqlConnection(_postgres.GetConnectionString());
        await connection.OpenAsync();
        await using var command = new NpgsqlCommand(sql, connection);
        return await command.ExecuteScalarAsync();
    }

    /// <summary>Runs as the application role with row security set for one tenant and one relationship.</summary>
    public async Task<object?> AsAppAsync(Guid tenant, Guid relationship, string sql)
    {
        await using var connection = new NpgsqlConnection(App);
        await connection.OpenAsync();
        await using var transaction = await connection.BeginTransactionAsync();
        await using (
            var scope = new NpgsqlCommand(
                "SELECT set_config('app.current_tenant_id', @t, true), set_config('app.current_relationship_id', @r, true)",
                connection,
                transaction
            )
        )
        {
            scope.Parameters.AddWithValue("t", tenant.ToString("D"));
            scope.Parameters.AddWithValue("r", relationship.ToString("D"));
            await scope.ExecuteNonQueryAsync();
        }
        await using var command = new NpgsqlCommand(sql, connection, transaction);
        var result = await command.ExecuteScalarAsync();
        await transaction.CommitAsync();
        return result;
    }

    /// <summary>A customer's wallet record in the stand-in tables.</summary>
    public async Task<Guid> NewWalletAsync(Guid tenant)
    {
        var (organisation, contract, account, wallet) = (
            Guid.NewGuid(),
            Guid.NewGuid(),
            Guid.NewGuid(),
            Guid.NewGuid()
        );
        await ExecuteAsync(
            $"INSERT INTO business.organisations VALUES ('{organisation}'); INSERT INTO business.employment_contracts VALUES ('{contract}'); "
                + $"INSERT INTO business.customer_ad_accounts VALUES ('{account}'); "
                + "INSERT INTO business.ad_spend_wallets (id, organisation_id, employment_contract_id, ad_account_id, monthly_budget_cap_paise, tenant_id) "
                + $"VALUES ('{wallet}', '{organisation}', '{contract}', '{account}', 100000, '{tenant}')"
        );
        return wallet;
    }
}

public sealed class AdsPostgresTests(Wc218AdsDatabase database) : IClassFixture<Wc218AdsDatabase>
{
    private static readonly DateTimeOffset Now = new(2030, 3, 1, 9, 0, 0, TimeSpan.Zero);

    private sealed class FixedWallet(Guid? wallet) : IAdWalletDirectory
    {
        public Task<Guid?> WalletOfAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken ct
        ) => Task.FromResult(wallet);
    }

    private async Task<(
        PostgresAdGrantLedger Ledger,
        Guid Tenant,
        Guid Relationship,
        Guid Wallet
    )> WalletAsync()
    {
        var tenant = Guid.NewGuid();
        var wallet = await database.NewWalletAsync(tenant);
        return (
            new PostgresAdGrantLedger(database.App, new FixedWallet(wallet)),
            tenant,
            Guid.NewGuid(),
            wallet
        );
    }

    private static async Task<PostgresException> RefusedAsync(Func<Task> action) =>
        await Assert.ThrowsAsync<PostgresException>(action);

    [Fact]
    public async Task TheIncludedBoostIsAWaooawFundedGrantWithNoCashValueNoFeeNoInvoiceAndTheWalletHoldsNoCustomerMoney()
    {
        var (ledger, tenant, relationship, wallet) = await WalletAsync();
        var grant = Guid.NewGuid();

        var booked = await ledger.GrantAsync(
            tenant,
            relationship,
            grant,
            5000,
            Now.AddDays(30),
            Guid.NewGuid(),
            "included boost",
            default
        );
        var again = await ledger.GrantAsync(
            tenant,
            relationship,
            grant,
            5000,
            Now.AddDays(30),
            null,
            null,
            default
        );

        Assert.Equal(grant, booked);
        Assert.Equal(grant, again);
        Assert.Equal(
            1L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.ad_spend_ledger WHERE wallet_id='{wallet}'"
            )
        );
        Assert.Equal(
            "GRANT_INCLUDED|WAOOAW|5000|true|true|true",
            await database.ExecuteAsync(
                "SELECT transaction_type::text || '|' || platform || '|' || amount_paise || '|' || (razorpay_payment_id IS NULL) || '|' || "
                    + "(external_invoice_id IS NULL) || '|' || (management_fee_basis_paise IS NULL) "
                    + $"FROM business.ad_spend_ledger WHERE id='{grant}'"
            )
        );
        Assert.Equal(
            0L,
            await database.ExecuteAsync(
                $"SELECT funded_balance_paise FROM business.ad_spend_wallets WHERE id='{wallet}'"
            )
        );
        Assert.Equal(5000, await ledger.RemainingMinorAsync(tenant, relationship, Now, default));
    }

    [Fact]
    public async Task AGrantThatHasLapsedIsWorthNothingAndNothingIsCarriedOver()
    {
        var (ledger, tenant, relationship, _) = await WalletAsync();
        await ledger.GrantAsync(
            tenant,
            relationship,
            Guid.NewGuid(),
            5000,
            Now.AddDays(30),
            null,
            null,
            default
        );

        var inside = await ledger.RemainingMinorAsync(
            tenant,
            relationship,
            Now.AddDays(29),
            default
        );
        var lapsed = await ledger.RemainingMinorAsync(
            tenant,
            relationship,
            Now.AddDays(31),
            default
        );
        var drawn = await Assert.ThrowsAsync<PostgresException>(() =>
            ledger.DrawMinorAsync(
                tenant,
                relationship,
                Guid.NewGuid(),
                1,
                "camp",
                null,
                Now.AddDays(31),
                default
            )
        );

        Assert.Equal(5000, inside);
        Assert.Equal(0, lapsed);
        Assert.Contains("grant_exhausted", drawn.MessageText);
    }

    [Fact]
    public async Task TheGrantThatLapsesFirstIsSpentFirstARepeatedDrawDrawsNothingMoreAndNothingBeyondTheGrantIsDrawn()
    {
        var (ledger, tenant, relationship, wallet) = await WalletAsync();
        var (soon, later) = (Guid.NewGuid(), Guid.NewGuid());
        await ledger.GrantAsync(
            tenant,
            relationship,
            later,
            500,
            Now.AddDays(30),
            null,
            null,
            default
        );
        await ledger.GrantAsync(
            tenant,
            relationship,
            soon,
            300,
            Now.AddDays(10),
            null,
            null,
            default
        );
        var draw = Guid.NewGuid();

        var first = await ledger.DrawMinorAsync(
            tenant,
            relationship,
            draw,
            400,
            "camp-1",
            null,
            Now,
            default
        );
        var repeat = await ledger.DrawMinorAsync(
            tenant,
            relationship,
            draw,
            400,
            "camp-1",
            null,
            Now,
            default
        );
        var tooMuch = await RefusedAsync(() =>
            ledger.DrawMinorAsync(
                tenant,
                relationship,
                Guid.NewGuid(),
                401,
                "camp-1",
                null,
                Now,
                default
            )
        );
        var invalid = await RefusedAsync(() =>
            ledger.DrawMinorAsync(
                tenant,
                relationship,
                Guid.NewGuid(),
                0,
                "camp-1",
                null,
                Now,
                default
            )
        );

        Assert.Equal(400, first);
        Assert.Equal(400, repeat);
        Assert.Contains("grant_exhausted", tooMuch.MessageText);
        Assert.Contains("draw_amount_invalid", invalid.MessageText);
        Assert.Equal(400, await ledger.RemainingMinorAsync(tenant, relationship, Now, default));
        Assert.Equal(
            $"{soon}:300,{later}:100",
            await database.ExecuteAsync(
                "SELECT string_agg(grant_ref::text || ':' || amount_paise::text, ',' ORDER BY amount_paise DESC) "
                    + $"FROM business.ad_spend_ledger WHERE wallet_id='{wallet}' AND transaction_type::text='CHARGE'"
            )
        );
    }

    [Fact]
    public async Task ACustomerFundedEntryAFeeOrAMalformedGrantIsRefusedByTheDatabaseItself()
    {
        var (_, _, _, wallet) = await WalletAsync();
        var organisation = await database.ExecuteAsync(
            $"SELECT organisation_id FROM business.ad_spend_wallets WHERE id='{wallet}'"
        );
        var contract = await database.ExecuteAsync(
            $"SELECT employment_contract_id FROM business.ad_spend_wallets WHERE id='{wallet}'"
        );
        Task Insert(
            string type,
            string extraColumns,
            string extraValues,
            string platform = "WAOOAW"
        ) =>
            database.ExecuteAsync(
                "INSERT INTO business.ad_spend_ledger (organisation_id, employment_contract_id, wallet_id, transaction_type, amount_paise, platform"
                    + extraColumns
                    + $") VALUES ('{organisation}', '{contract}', '{wallet}', '{type}', 100, '{platform}'{extraValues})"
            );

        var topUp = await RefusedAsync(() => Insert("TOPUP", "", "", "RAZORPAY"));
        var fee = await RefusedAsync(() =>
            Insert("MANAGEMENT_FEE", ", management_fee_basis_paise", ", 100", "WAOOAW")
        );
        var noLapse = await RefusedAsync(() => Insert("GRANT_INCLUDED", "", ""));
        var paid = await RefusedAsync(() =>
            Insert(
                "GRANT_INCLUDED",
                ", grant_lapses_at, razorpay_payment_id",
                ", now() + interval '1 day', 'pay_1'"
            )
        );
        var invoiced = await RefusedAsync(() =>
            Insert(
                "GRANT_INCLUDED",
                ", grant_lapses_at, external_invoice_id",
                ", now() + interval '1 day', 'inv_1'"
            )
        );
        var feeOnGrant = await RefusedAsync(() =>
            Insert(
                "GRANT_INCLUDED",
                ", grant_lapses_at, management_fee_basis_paise",
                ", now() + interval '1 day', 5"
            )
        );
        var feeOnDraw = await RefusedAsync(() =>
            Insert(
                "CHARGE",
                ", grant_ref, management_fee_basis_paise",
                $", '{Guid.NewGuid()}', 5",
                "META"
            )
        );

        Assert.Contains("customer_funded_dormant", topUp.MessageText);
        Assert.Contains("customer_funded_dormant", fee.MessageText);
        foreach (var refused in new[] { noLapse, paid, invoiced, feeOnGrant })
            Assert.Equal("23514", refused.SqlState);
        Assert.Equal("23514", feeOnDraw.SqlState);
        Assert.Equal(
            0L,
            await database.ExecuteAsync(
                $"SELECT count(*) FROM business.ad_spend_ledger WHERE wallet_id='{wallet}'"
            )
        );
    }

    [Fact]
    public async Task AWalletOfAnotherTenantIsNeverBookedOrReadAndABookingWithoutWalletOrAmountIsRefused()
    {
        var (ledger, tenant, relationship, wallet) = await WalletAsync();
        var stranger = Guid.NewGuid();

        var foreign = await RefusedAsync(() =>
            database.AsAppAsync(
                stranger,
                relationship,
                $"SELECT business.wc218_ad_grant_remaining('{tenant}', '{wallet}', now())"
            )
        );
        var wrongOwner = await RefusedAsync(() =>
            new PostgresAdGrantLedger(database.App, new FixedWallet(wallet)).GrantAsync(
                stranger,
                relationship,
                Guid.NewGuid(),
                100,
                Now.AddDays(1),
                null,
                null,
                default
            )
        );
        var empty = await RefusedAsync(() =>
            ledger.GrantAsync(
                tenant,
                relationship,
                Guid.NewGuid(),
                0,
                Now.AddDays(1),
                null,
                null,
                default
            )
        );
        var noWallet = await RefusedAsync(() =>
            new PostgresAdGrantLedger(database.App, new FixedWallet(Guid.NewGuid())).GrantAsync(
                tenant,
                relationship,
                Guid.NewGuid(),
                100,
                Now.AddDays(1),
                null,
                null,
                default
            )
        );

        Assert.Contains("scope_denied", foreign.MessageText);
        Assert.Contains("wallet_not_found", wrongOwner.MessageText);
        Assert.Contains("grant_amount_invalid", empty.MessageText);
        Assert.Contains("wallet_not_found", noWallet.MessageText);
    }

    private static BoostCampaign Campaign(
        Guid tenant,
        Guid relationship,
        string key,
        string state = AdsCampaignStates.Reserved
    ) =>
        new(
            Guid.NewGuid(),
            tenant,
            relationship,
            key,
            PublicationKit.Item,
            1,
            PublicationKit.Digest,
            AdsKit.Terms(),
            state,
            null,
            null,
            null,
            0,
            null,
            null,
            0,
            0,
            null,
            false,
            1,
            Now,
            Now
        );

    [Fact]
    public async Task ACampaignIsReadBackWhollyAfterARestartOneRowPerKeyAndASaveUnderAStaleVersionLosesToTheNewerOne()
    {
        var (tenant, relationship) = (Guid.NewGuid(), Guid.NewGuid());
        var store = new PostgresBoostCampaignStore(database.App);
        var candidate = Campaign(tenant, relationship, "ads-create-1");

        var (stored, created) = await store.BeginAsync(candidate, default);
        var (again, createdAgain) = await store.BeginAsync(
            candidate with
            {
                CampaignId = Guid.NewGuid(),
            },
            default
        );
        var restarted = new PostgresBoostCampaignStore(database.App);
        var read = await restarted.GetAsync(tenant, relationship, stored.CampaignId, default);
        Assert.NotNull(read);
        var byKey = await restarted.FindByRequestRefAsync(
            tenant,
            relationship,
            "ads-create-1",
            default
        );
        var saved = await restarted.TrySaveAsync(
            read! with
            {
                State = AdsCampaignStates.Paused,
                ProviderCampaignRef = "camp_1",
                CreateDecisionId = Guid.NewGuid(),
            },
            1,
            default
        );
        var stale = await restarted.TrySaveAsync(
            read with
            {
                State = AdsCampaignStates.Failed,
            },
            1,
            default
        );
        var updated = await restarted.UpdateAsync(
            tenant,
            relationship,
            stored.CampaignId,
            row => row with { SpentMinor = 40, LatchedTrigger = AdsPauseReasons.StopRuleCap },
            TimeProvider.System,
            default
        );
        var listed = await restarted.ListAsync(tenant, relationship, default);

        Assert.True(created);
        Assert.False(createdAgain);
        Assert.Equal(stored.CampaignId, again.CampaignId);
        Assert.Equal(candidate.Terms, read.Terms);
        Assert.Equal(stored.CampaignId, byKey?.CampaignId);
        Assert.True(saved);
        Assert.False(stale);
        Assert.Equal(3, updated?.Version);
        var final = Assert.Single(listed);
        Assert.Equal(
            (AdsCampaignStates.Paused, "camp_1", 40L, 3),
            (final.State, final.ProviderCampaignRef, final.SpentMinor, final.Version)
        );
        Assert.Equal(AdsPauseReasons.StopRuleCap, final.LatchedTrigger);
    }

    [Fact]
    public async Task ACampaignOfAnotherRelationshipIsInvisibleNeverDeletedAndItsIdentityNeverChanges()
    {
        var (tenant, relationship, other) = (Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        var store = new PostgresBoostCampaignStore(database.App);
        var (stored, _) = await store.BeginAsync(
            Campaign(tenant, relationship, "ads-create-1"),
            default
        );

        var hidden = await store.GetAsync(tenant, other, stored.CampaignId, default);
        var hiddenList = await store.ListAsync(tenant, other, default);
        var delete = await RefusedAsync(() =>
            database.ExecuteAsync(
                $"DELETE FROM business.ads_boost_campaigns WHERE campaign_id='{stored.CampaignId}'"
            )
        );
        var rekey = await RefusedAsync(() =>
            database.ExecuteAsync(
                $"UPDATE business.ads_boost_campaigns SET idempotency_key='x' WHERE campaign_id='{stored.CampaignId}'"
            )
        );
        var appDelete = await RefusedAsync(() =>
            database.AsAppAsync(
                tenant,
                relationship,
                $"DELETE FROM business.ads_boost_campaigns WHERE campaign_id='{stored.CampaignId}'"
            )
        );

        Assert.Null(hidden);
        Assert.Empty(hiddenList);
        Assert.Contains("ads_campaign_not_deletable", delete.MessageText);
        Assert.Contains("ads_campaign_identity_immutable", rekey.MessageText);
        Assert.Equal("42501", appDelete.SqlState);
    }

    [Fact]
    public async Task TheMonitorFindsRunningBoostsOfEveryRelationshipThroughTheIdentifierOnlyFunction()
    {
        var (tenant, relationship, other) = (Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        var store = new PostgresBoostCampaignStore(database.App);
        var (running, _) = await store.BeginAsync(
            Campaign(tenant, relationship, "k-1", AdsCampaignStates.Active),
            default
        );
        var (pending, _) = await store.BeginAsync(
            Campaign(tenant, other, "k-2", AdsCampaignStates.PausePending),
            default
        );
        var (paused, _) = await store.BeginAsync(
            Campaign(tenant, relationship, "k-3", AdsCampaignStates.Paused),
            default
        );

        var live = await store.ListLiveAsync(default);

        Assert.Contains(
            live,
            item => item.CampaignId == running.CampaignId && item.RelationshipId == relationship
        );
        Assert.Contains(
            live,
            item => item.CampaignId == pending.CampaignId && item.RelationshipId == other
        );
        Assert.DoesNotContain(live, item => item.CampaignId == paused.CampaignId);
    }

    private static SafeDirectionRow Row(
        Guid tenant,
        Guid relationship,
        Guid campaign,
        string trigger = "KILL_SWITCH"
    ) =>
        new(
            SafeDirectionIds.For(
                tenant,
                relationship,
                campaign,
                SafeDirectionActions.PauseBoost,
                trigger
            ),
            0,
            tenant,
            relationship,
            campaign,
            SafeDirectionActions.PauseBoost,
            trigger,
            PublicationKit.Decision,
            Now,
            null,
            null,
            null,
            null,
            null
        );

    [Fact]
    public async Task TheJournalRowIsDurableDeterministicAppendOnlyAndReadBackAfterAServiceRestart()
    {
        var (tenant, relationship, campaign) = (Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        var journal = new PostgresSafeDirectionJournal(database.App);

        var written = await journal.AppendAsync(Row(tenant, relationship, campaign), default);
        var repeat = await journal.AppendAsync(Row(tenant, relationship, campaign), default);
        var restarted = new PostgresSafeDirectionJournal(database.App);
        var read = await restarted.GetAsync(tenant, relationship, written.JournalId, default);
        await restarted.RecordProviderCallAsync(
            tenant,
            relationship,
            written.JournalId,
            Now.AddSeconds(1),
            "DONE",
            default
        );
        await restarted.MarkSubmittedAsync(
            tenant,
            relationship,
            written.JournalId,
            Now.AddSeconds(30),
            30,
            default
        );
        await restarted.MarkAlertedAsync(
            tenant,
            relationship,
            written.JournalId,
            Now.AddSeconds(31),
            default
        );
        var final = await new PostgresSafeDirectionJournal(database.App).GetAsync(
            tenant,
            relationship,
            written.JournalId,
            default
        );
        var rewrite = await RefusedAsync(() =>
            database.ExecuteAsync(
                $"UPDATE business.safe_direction_journal SET action='CANCEL_QUEUED_SENDS' WHERE journal_id='{written.JournalId}'"
            )
        );
        var delete = await RefusedAsync(() =>
            database.ExecuteAsync(
                $"DELETE FROM business.safe_direction_journal WHERE journal_id='{written.JournalId}'"
            )
        );
        var appRewrite = await RefusedAsync(() =>
            database.AsAppAsync(
                tenant,
                relationship,
                $"UPDATE business.safe_direction_journal SET trigger_code='X' WHERE journal_id='{written.JournalId}'"
            )
        );
        var hidden = await restarted.GetAsync(tenant, Guid.NewGuid(), written.JournalId, default);

        Assert.Equal(written.JournalId, repeat.JournalId);
        Assert.Equal(written.Sequence, repeat.Sequence);
        Assert.Equal(
            SafeDirectionIds.For(
                tenant,
                relationship,
                campaign,
                SafeDirectionActions.PauseBoost,
                "KILL_SWITCH"
            ),
            read?.JournalId
        );
        Assert.Equal(PublicationKit.Decision, read?.ParentDecisionId);
        Assert.Null(read?.ProviderCalledAt);
        Assert.Equal(
            ("DONE", 30, true),
            (final?.ProviderOutcome, final?.SubmitDelaySeconds, final?.AlertedAt is not null)
        );
        Assert.Contains("safe_direction_journal_append_only", rewrite.MessageText);
        Assert.Contains("safe_direction_journal_append_only", delete.MessageText);
        Assert.Equal("42501", appRewrite.SqlState);
        Assert.Null(hidden);
    }

    [Fact]
    public async Task UnsubmittedRowsOfEveryRelationshipComeBackInTheOrderTheyWereWritten()
    {
        var journal = new PostgresSafeDirectionJournal(database.App);
        var tenant = Guid.NewGuid();
        var (first, second, third) = (
            await journal.AppendAsync(Row(tenant, Guid.NewGuid(), Guid.NewGuid()), default),
            await journal.AppendAsync(
                Row(tenant, Guid.NewGuid(), Guid.NewGuid(), "EMERGENCY_STOP"),
                default
            ),
            await journal.AppendAsync(Row(tenant, Guid.NewGuid(), Guid.NewGuid()), default)
        );
        await journal.MarkSubmittedAsync(
            tenant,
            second.RelationshipId,
            second.JournalId,
            Now,
            0,
            default
        );

        var open = (await journal.ListUnsubmittedAsync(default))
            .Where(row => row.TenantId == tenant)
            .ToList();

        Assert.Equal([first.JournalId, third.JournalId], open.Select(row => row.JournalId));
        Assert.True(open[0].Sequence < open[1].Sequence);
    }

    [Fact]
    public async Task APauseInTheSafeDirectionWritesTheRowBeforeTheProviderCallAndASecondHostSubmitsItToTheEngineOnRecovery()
    {
        var (tenant, relationship) = (PublicationKit.Tenant, Guid.NewGuid());
        var campaigns = new PostgresBoostCampaignStore(database.App);
        var journal = new PostgresSafeDirectionJournal(database.App);
        var client = new FakeAdsClient([]);
        client.Campaigns["camp_live"] = new AdsProviderCampaign(
            "camp_live",
            AdsProviderStates.Active,
            0,
            0,
            1000
        );
        var (stored, _) = await campaigns.BeginAsync(
            Campaign(tenant, relationship, "ads-create-1", AdsCampaignStates.Active) with
            {
                ProviderCampaignRef = "camp_live",
                CreateDecisionId = PublicationKit.Decision,
            },
            default
        );
        var clock = new AdsClock(Now);
        var ce = new FakeCe { Available = false };
        var stop = new FakeStop([]) { State = new PublicationStopState(true, false, false) };
        var options = new AdsOptions(
            true,
            "development",
            "TEST",
            false,
            true,
            0,
            TimeSpan.FromMinutes(5),
            TimeSpan.FromMinutes(1)
        );
        var evidence = new FakeEvidence();
        SafeDirectionRow? seenByTheProvider = null;
        client.OnPause = _ =>
            seenByTheProvider = new PostgresSafeDirectionJournal(database.App)
                .ListUnsubmittedAsync(default)
                .GetAwaiter()
                .GetResult()
                .SingleOrDefault(row => row.CampaignId == stored.CampaignId);
        var safe = new SafeDirectionPause(
            options,
            journal,
            campaigns,
            client,
            stop,
            ce,
            evidence,
            new FakeSends(),
            new FakeAdsAlerts(),
            clock
        );

        var outcome = await safe.PauseBoostAsync(
            tenant,
            relationship,
            stored.CampaignId,
            AdsPauseReasons.KillSwitch,
            default
        );

        Assert.True(outcome.Done, outcome.Code);
        Assert.NotNull(seenByTheProvider);
        Assert.Null(seenByTheProvider.ProviderCalledAt);
        Assert.Equal(
            AdsCampaignStates.Paused,
            (await campaigns.GetAsync(tenant, relationship, stored.CampaignId, default))!.State
        );

        clock.Advance(TimeSpan.FromMinutes(2));
        ce.Available = true;
        var secondHost = new SafeDirectionPause(
            options,
            new PostgresSafeDirectionJournal(database.App),
            new PostgresBoostCampaignStore(database.App),
            client,
            stop,
            ce,
            evidence,
            new FakeSends(),
            new FakeAdsAlerts(),
            clock
        );
        var recovered = await secondHost.RecoverAsync(default);

        Assert.True(recovered);
        var submitted = Assert.Single(
            evidence.Submitted,
            item => item.Row.CampaignId == stored.CampaignId
        );
        Assert.Equal(TimeSpan.FromMinutes(2), submitted.Delay);
        var row = await journal.GetAsync(tenant, relationship, submitted.Row.JournalId, default);
        Assert.Equal(120, row?.SubmitDelaySeconds);
    }
}
