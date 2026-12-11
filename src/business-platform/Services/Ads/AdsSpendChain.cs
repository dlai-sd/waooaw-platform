// Implements: architecture/reference/components/dma-executors-pack.md §5.5, §5.6 check 3, §5.11 GX-ADS-R003, GX-ADS-R004 (WC218-R037, WC218-R043, WC218-R044)
// Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md GM-R022, GM-R023, GM-R025 (WC218-R037, WC218-R038)
// Constitutional basis: C-043, C-051, C-056, C-059, C-063, C-088, ADR-066 decision 8

using System.Security.Cryptography;
using System.Text;
using Npgsql;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Ads;

/// <summary>The one place that says what ad spend may and may not buy (ADR-066 decision 8; the converse of the credit guard of the billing engine).</summary>
public static class AdSpendFunding
{
    public const string TopUpCannotFundBoost = "TOPUP_CANNOT_FUND_BOOST";
    public const string AdSpendCannotBuyUnits = "AD_SPEND_CANNOT_BUY_UNITS";

    /// <summary>
    /// A credit top-up never funds ad spend, and an <c>ad_spend</c> or <c>GRANT_INCLUDED</c> entry never settles a unit component. The
    /// result is null when the pairing is allowed, otherwise the stable code.
    /// </summary>
    public static string? Check(string fundingSource, string componentId)
    {
        var boost =
            componentId.StartsWith("boost.", StringComparison.Ordinal)
            || componentId.StartsWith("ads.", StringComparison.Ordinal);
        if (fundingSource == AdsFunding.CreditTopUp && boost)
            return TopUpCannotFundBoost;
        if (fundingSource is AdsFunding.AdSpend or "GRANT_INCLUDED" && !boost)
            return AdSpendCannotBuyUnits;
        return null;
    }
}

/// <summary>What a reservation asks for. Amounts are minor units of the approved currency; no rate or price is typed in code.</summary>
public sealed record SpendReservationRequest(
    Guid TenantId,
    Guid RelationshipId,
    string ReservationRef,
    string Operation,
    Guid ItemId,
    int ItemVersion,
    string ArtifactDigest,
    Guid? CampaignId,
    BoostTerms Terms
);

public sealed record SpendReservationDecision(bool Reserved, string? Code, Guid? CampaignId)
{
    public static SpendReservationDecision Refuse(string code) => new(false, code, null);
}

/// <summary>Check 3 for the advertising family: a reservation tied to the approved digest, taken before the provider call and released when the call is refused.</summary>
public interface IAdSpendReservations
{
    Task<SpendReservationDecision> ReserveAsync(
        SpendReservationRequest request,
        CancellationToken ct
    );

    /// <summary>Activation spends what an earlier reservation already holds: the campaign must exist, hold it and not be blocked.</summary>
    Task<SpendReservationDecision> VerifyHeldAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        string artifactDigest,
        CancellationToken ct
    );

    Task ReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string reservationRef,
        Guid? campaignId,
        CancellationToken ct
    );
}

public sealed class UnconfiguredAdSpendReservations : IAdSpendReservations
{
    public Task<SpendReservationDecision> ReserveAsync(
        SpendReservationRequest request,
        CancellationToken ct
    ) => Task.FromResult(SpendReservationDecision.Refuse(PublicationCodes.NotConfigured));

    public Task<SpendReservationDecision> VerifyHeldAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        string artifactDigest,
        CancellationToken ct
    ) => Task.FromResult(SpendReservationDecision.Refuse(PublicationCodes.NotConfigured));

    public Task ReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string reservationRef,
        Guid? campaignId,
        CancellationToken ct
    ) => Task.CompletedTask;
}

public static class AdsIds
{
    /// <summary>One campaign per tenant, relationship and create idempotency key, so a retry finds the row it made.</summary>
    public static Guid CampaignFor(Guid tenantId, Guid relationshipId, string idempotencyKey)
    {
        var hash = SHA256.HashData(
            Encoding.UTF8.GetBytes($"ads-campaign|{tenantId:N}|{relationshipId:N}|{idempotencyKey}")
        );
        return new Guid(hash.AsSpan(0, 16));
    }
}

/// <summary>
/// The reservation before the provider call (WC218-R043, WC218-R044). It refuses any bucket other than <c>ad_spend</c>, an unregistered
/// Thread Catalog unit (<c>price_unknown</c>), a budget that would pass the artifact cap, the remaining included grant (there is no
/// customer-funded top-up while it is dormant) or the approved monthly ceiling, which counts the grant. The reservation and the campaign
/// are one row, so a replay finds what it already took and never takes it twice.
/// </summary>
public sealed class AdSpendReservations(
    IBoostCampaignStore campaigns,
    IAdGrantBalance grants,
    IAdMonthlyCeilingReader ceilings,
    IAdThreadCatalogUnits units,
    TimeProvider clock,
    IAdsWalletModel? walletModel = null
) : IAdSpendReservations
{
    /// <summary>No model source means the model of WC-218: the prepaid wallet.</summary>
    private string Model => walletModel?.Current ?? AdsWalletModels.PrepaidBoostWallet;

    public async Task<SpendReservationDecision> ReserveAsync(
        SpendReservationRequest request,
        CancellationToken ct
    )
    {
        var terms = request.Terms;
        var model = Model;
        if (model == AdsWalletModels.Undecided)
            return SpendReservationDecision.Refuse(AdsWalletCodes.ModelUndecided);
        if (terms.FundingSource != AdsWalletModels.FundingSourceOf(model))
            return SpendReservationDecision.Refuse(AdsCodes.FundingSourceNotAllowed);
        // An owner-direct boost sells no included spend and draws no WAOOAW wallet, so neither the unit nor the grant is consulted.
        var ownerDirect = model == AdsWalletModels.OwnerDirectToMeta;
        if (!ownerDirect && !await units.IsRegisteredAsync(AdsUnits.IncludedSpend, ct))
            return SpendReservationDecision.Refuse(AdsCodes.PriceUnknown);

        var now = clock.GetUtcNow();
        var all = await campaigns.ListAsync(request.TenantId, request.RelationshipId, ct);
        var ownId =
            request.CampaignId
            ?? AdsIds.CampaignFor(request.TenantId, request.RelationshipId, request.ReservationRef);
        var own = all.FirstOrDefault(row => row.CampaignId == ownId);
        var others = all.Where(row => row.CampaignId != ownId).ToList();
        if (request.Operation == ExecutorOperations.AdsBudgetUpdate && own is null)
            return SpendReservationDecision.Refuse(AdsCodes.CampaignNotFound);

        var days = Math.Max(1, (long)Math.Ceiling((terms.EndsAt - terms.StartsAt).TotalDays));
        if ((decimal)terms.DailyBudgetMinor * days > terms.TotalCapMinor)
            return SpendReservationDecision.Refuse(AdsCodes.CapExceeded);

        var spent = own?.SpentMinor ?? 0;
        var needed = Math.Max(0, terms.TotalCapMinor - spent);
        var heldElsewhere = others.Sum(row => row.HeldMinor(now));
        if (!ownerDirect)
        {
            var remainingGrant = await grants.RemainingMinorAsync(
                request.TenantId,
                request.RelationshipId,
                now,
                ct
            );
            if (needed > remainingGrant - heldElsewhere)
                return SpendReservationDecision.Refuse(AdsCodes.CapExceeded);
        }

        var ceiling = await ceilings.CeilingMinorAsync(
            request.TenantId,
            request.RelationshipId,
            now,
            ct
        );
        var spentThisMonth = all.Where(row => OverlapsMonth(row, now)).Sum(row => row.SpentMinor);
        if (ceiling is not { } limit || spentThisMonth + heldElsewhere + needed > limit)
            return SpendReservationDecision.Refuse(AdsCodes.CapExceeded);

        if (request.Operation == ExecutorOperations.AdsBoostCreate)
            return await TakeCreateAsync(request, ownId, ct);
        var updated = await campaigns.UpdateAsync(
            request.TenantId,
            request.RelationshipId,
            ownId,
            row =>
                row with
                {
                    PendingTerms = terms,
                    PendingItemVersion = request.ItemVersion,
                    PendingDigest = request.ArtifactDigest,
                    PendingRequestRef = request.ReservationRef,
                },
            clock,
            ct
        );
        return updated is null
            ? SpendReservationDecision.Refuse(AdsCodes.CampaignNotFound)
            : new SpendReservationDecision(true, null, ownId);
    }

    public async Task<SpendReservationDecision> VerifyHeldAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        string artifactDigest,
        CancellationToken ct
    )
    {
        var campaign = await campaigns.GetAsync(tenantId, relationshipId, campaignId, ct);
        if (campaign is null)
            return SpendReservationDecision.Refuse(AdsCodes.CampaignNotFound);
        var model = Model;
        if (model == AdsWalletModels.Undecided)
            return SpendReservationDecision.Refuse(AdsWalletCodes.ModelUndecided);
        // A boost reserved under one model is not activated under another.
        if (campaign.Terms.FundingSource != AdsWalletModels.FundingSourceOf(model))
            return SpendReservationDecision.Refuse(AdsCodes.FundingSourceNotAllowed);
        if (campaign.SpendBlocked)
            return SpendReservationDecision.Refuse(AdsCodes.SpendDiscrepancy);
        if (
            campaign.State is not AdsCampaignStates.Paused
            || campaign.ArtifactDigest != artifactDigest
            || campaign.HeldMinor(clock.GetUtcNow()) <= 0
        )
            return SpendReservationDecision.Refuse(PublicationCodes.NotApproved);
        return new SpendReservationDecision(true, null, campaignId);
    }

    public async Task ReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string reservationRef,
        Guid? campaignId,
        CancellationToken ct
    )
    {
        var found = campaignId is { } id
            ? await campaigns.GetAsync(tenantId, relationshipId, id, ct)
            : await campaigns.FindByRequestRefAsync(tenantId, relationshipId, reservationRef, ct);
        if (found is null)
            return;
        // Only a hold this very request took is let go: an untouched RESERVED row, or a pending change under this key.
        if (found.State == AdsCampaignStates.Reserved && found.IdempotencyKey == reservationRef)
            await campaigns.UpdateAsync(
                tenantId,
                relationshipId,
                found.CampaignId,
                row => row with { State = AdsCampaignStates.Failed },
                clock,
                ct
            );
        else if (found.PendingRequestRef == reservationRef)
            await campaigns.UpdateAsync(
                tenantId,
                relationshipId,
                found.CampaignId,
                row =>
                    row with
                    {
                        PendingTerms = null,
                        PendingItemVersion = 0,
                        PendingDigest = null,
                        PendingRequestRef = null,
                    },
                clock,
                ct
            );
    }

    private async Task<SpendReservationDecision> TakeCreateAsync(
        SpendReservationRequest request,
        Guid campaignId,
        CancellationToken ct
    )
    {
        var now = clock.GetUtcNow();
        var (stored, created) = await campaigns.BeginAsync(
            new BoostCampaign(
                campaignId,
                request.TenantId,
                request.RelationshipId,
                request.ReservationRef,
                request.ItemId,
                request.ItemVersion,
                request.ArtifactDigest,
                request.Terms,
                AdsCampaignStates.Reserved,
                ProviderCampaignRef: null,
                CreateDecisionId: null,
                PendingTerms: null,
                PendingItemVersion: 0,
                PendingDigest: null,
                PendingRequestRef: null,
                SpentMinor: 0,
                DrawnMinor: 0,
                LatchedTrigger: null,
                SpendBlocked: false,
                Version: 1,
                CreatedAt: now,
                UpdatedAt: now
            ),
            ct
        );
        return !created && stored.Terms != request.Terms
            ? SpendReservationDecision.Refuse(PublicationCodes.IdempotencyConflict)
            : new SpendReservationDecision(true, null, stored.CampaignId);
    }

    private static bool OverlapsMonth(BoostCampaign campaign, DateTimeOffset now)
    {
        static int Index(DateTimeOffset value) => value.Year * 12 + value.Month;
        return Index(campaign.Terms.StartsAt) <= Index(now)
            && Index(campaign.Terms.EndsAt) >= Index(now);
    }
}

/// <summary>
/// Check 3 of the shared pre-flight for the advertising family; every other family goes to the port it replaced. The approved terms are
/// read again and must equal the request before anything is reserved, a pause spends nothing, and an activation needs the reservation the
/// create took.
/// </summary>
public sealed class AdsCostReservationPort(
    ICostReservationPort inner,
    IAdSpendReservations reservations,
    IBoostApprovalReader approvals
) : ICostReservationPort
{
    public async Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
    {
        if (request.Family != SandboxFamilies.Ads)
            return await inner.CheckAsync(request, ct);
        if (request.Operation == ExecutorOperations.AdsBoostPause)
            return PreflightResult.Pass;
        var rendering = AdsRendering.TryParse(request.Rendering);
        if (rendering is null)
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);
        if (request.Operation == ExecutorOperations.AdsBoostActivate)
            return rendering.CampaignId is { } campaign
                ? ToResult(
                    await reservations.VerifyHeldAsync(
                        request.TenantId,
                        request.RelationshipId,
                        campaign,
                        request.ArtifactDigest,
                        ct
                    )
                )
                : PreflightResult.Refuse(PublicationCodes.InvalidRequest);
        if (rendering.Terms is null)
            return PreflightResult.Refuse(PublicationCodes.InvalidRequest);
        var approval = await approvals.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            request.ItemId,
            request.ItemVersion,
            ct
        );
        if (approval is null)
            return PreflightResult.Refuse(PublicationCodes.NotApproved);
        if (approval.Terms != rendering.Terms)
            return PreflightResult.Refuse(PublicationCodes.DigestMismatch);
        return ToResult(
            await reservations.ReserveAsync(
                new SpendReservationRequest(
                    request.TenantId,
                    request.RelationshipId,
                    request.IdempotencyKey,
                    request.Operation,
                    request.ItemId,
                    request.ItemVersion,
                    request.ArtifactDigest,
                    rendering.CampaignId,
                    approval.Terms
                ),
                ct
            )
        );
    }

    private static PreflightResult ToResult(SpendReservationDecision decision) =>
        decision.Reserved
            ? PreflightResult.Pass
            : PreflightResult.Refuse(decision.Code ?? PublicationCodes.NotConfigured);
}

/// <summary>Resolves the wallet record of a relationship's Ad Spend Wallet. Nothing recorded is null.</summary>
public interface IAdWalletDirectory
{
    Task<Guid?> WalletOfAsync(Guid tenantId, Guid relationshipId, CancellationToken ct);
}

public sealed class UnconfiguredAdWalletDirectory : IAdWalletDirectory
{
    public Task<Guid?> WalletOfAsync(Guid tenantId, Guid relationshipId, CancellationToken ct) =>
        Task.FromResult<Guid?>(null);
}

/// <summary>
/// The included boost in <c>ad_spend_ledger</c> of the customer's <c>ad_spend_wallets</c> record (WC218-R037): WAOOAW-funded
/// <c>GRANT_INCLUDED</c> entries with no cash value, no fee and no invoice, lapsing at a stated time, drawn before anything else. Every
/// rule is enforced by the database functions; this class only calls them inside the tenant's scope.
/// </summary>
public sealed class PostgresAdGrantLedger(string connectionString, IAdWalletDirectory wallets)
    : IAdGrantBalance
{
    public async Task<Guid> GrantAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid grantId,
        long amountMinor,
        DateTimeOffset lapsesAt,
        Guid? evidenceId,
        string? description,
        CancellationToken ct
    )
    {
        var wallet = await RequireWalletAsync(tenantId, relationshipId, ct);
        return await RunAsync(
            tenantId,
            relationshipId,
            "SELECT business.wc218_ad_grant_book(@t, @wallet, @id, @amount, @lapses, @evidence, @description)",
            command =>
            {
                command.Parameters.AddWithValue("wallet", wallet);
                command.Parameters.AddWithValue("id", grantId);
                command.Parameters.AddWithValue("amount", amountMinor);
                command.Parameters.AddWithValue("lapses", lapsesAt.ToUniversalTime());
                command.Parameters.AddWithValue("evidence", (object?)evidenceId ?? DBNull.Value);
                command.Parameters.AddWithValue(
                    "description",
                    (object?)description ?? DBNull.Value
                );
            },
            reader => (Guid)reader,
            ct
        );
    }

    public async Task<long> RemainingMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset asOf,
        CancellationToken ct
    )
    {
        if (await wallets.WalletOfAsync(tenantId, relationshipId, ct) is not { } wallet)
            return 0;
        return await RunAsync(
            tenantId,
            relationshipId,
            "SELECT business.wc218_ad_grant_remaining(@t, @wallet, @asof)",
            command =>
            {
                command.Parameters.AddWithValue("wallet", wallet);
                command.Parameters.AddWithValue("asof", asOf.ToUniversalTime());
            },
            value => (long)value,
            ct
        );
    }

    public async Task<long> DrawMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid drawId,
        long amountMinor,
        string campaignRef,
        Guid? evidenceId,
        DateTimeOffset asOf,
        CancellationToken ct
    )
    {
        var wallet = await RequireWalletAsync(tenantId, relationshipId, ct);
        return await RunAsync(
            tenantId,
            relationshipId,
            "SELECT business.wc218_ad_grant_draw(@t, @wallet, @draw, @amount, @campaign, @evidence, @asof)",
            command =>
            {
                command.Parameters.AddWithValue("wallet", wallet);
                command.Parameters.AddWithValue("draw", drawId);
                command.Parameters.AddWithValue("amount", amountMinor);
                command.Parameters.AddWithValue("campaign", campaignRef);
                command.Parameters.AddWithValue("evidence", (object?)evidenceId ?? DBNull.Value);
                command.Parameters.AddWithValue("asof", asOf.ToUniversalTime());
            },
            value => (long)value,
            ct
        );
    }

    private async Task<Guid> RequireWalletAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) =>
        await wallets.WalletOfAsync(tenantId, relationshipId, ct)
        ?? throw new AdsNotConfiguredException();

    private async Task<T> RunAsync<T>(
        Guid tenantId,
        Guid relationshipId,
        string sql,
        Action<NpgsqlCommand> bind,
        Func<object, T> read,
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
            await using var command = new NpgsqlCommand(sql, connection, transaction);
            command.Parameters.AddWithValue("t", tenantId);
            bind(command);
            var value = read((await command.ExecuteScalarAsync(ct))!);
            await transaction.CommitAsync(ct);
            return value;
        }
    }
}
