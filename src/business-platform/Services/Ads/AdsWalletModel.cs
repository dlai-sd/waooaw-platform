// Implements: architecture/reference/components/dma-group-m-credit-guard-build-pack.md U5 (one wallet model, undecided until the Founder confirms it) (WC-219 package W1)
// Constitutional basis: C-043, C-056, C-059, C-063, ADR-066 decision 8

using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.Ads;

/// <summary>
/// The closed values of the boost wallet model (<c>AdsExecutor:WalletModel</c>). <see cref="Undecided"/> is the default and also what an
/// absent, empty or unknown value reads as: it refuses before any spend. Nothing here chooses a model; the Founder does, and the
/// recommendation is only shown to him.
/// </summary>
public static class AdsWalletModels
{
    public const string Key = "AdsExecutor:WalletModel";
    public const string Undecided = "UNDECIDED";
    public const string PrepaidBoostWallet = "PREPAID_BOOST_WALLET";
    public const string OwnerDirectToMeta = "OWNER_DIRECT_TO_META";

    /// <summary>Shown on the Founder screen as a hint; never applied automatically.</summary>
    public const string Recommended = PrepaidBoostWallet;

    public static readonly IReadOnlyList<string> All =
    [
        Undecided,
        PrepaidBoostWallet,
        OwnerDirectToMeta,
    ];

    public static string Normalize(string? value)
    {
        var text = value?.Trim().ToUpperInvariant();
        return text is PrepaidBoostWallet or OwnerDirectToMeta ? text : Undecided;
    }

    /// <summary>
    /// The funding source an approved boost must carry under the model, or null when the model is undecided. A prepaid wallet boost is
    /// the <c>ad_spend</c> bucket; an owner-direct boost is paid by the owner to Meta and touches no WAOOAW wallet.
    /// </summary>
    public static string? FundingSourceOf(string model) =>
        model switch
        {
            PrepaidBoostWallet => AdsFunding.AdSpend,
            OwnerDirectToMeta => AdsFunding.OwnerDirect,
            _ => null,
        };
}

public static class AdsWalletCodes
{
    public const string ModelUndecided = "WALLET_MODEL_UNDECIDED";
}

/// <summary>The wallet model in force now. It is read at each use, so a runtime change applies without a restart.</summary>
public interface IAdsWalletModel
{
    string Current { get; }
}

public sealed class ConfigurationAdsWalletModel(IConfiguration configuration) : IAdsWalletModel
{
    public string Current => AdsWalletModels.Normalize(configuration[AdsWalletModels.Key]);
}
