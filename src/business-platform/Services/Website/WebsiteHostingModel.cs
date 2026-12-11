// Implements: architecture/reference/components/dma-mesh-ba-batch-2-2026-12-10.md P7 (website hosting model); work-contracts/WC-219-inbox-channels-environments-and-skills.md (WC-219 package W1)
// Constitutional basis: C-023, C-059, C-063

using Microsoft.Extensions.Configuration;

namespace Waooaw.BusinessPlatform.Services.Website;

/// <summary>
/// The closed values of the website hosting model (<c>Website:HostingModel</c>). <see cref="Undecided"/> is the default and also what an
/// absent, empty or unknown value reads as: the website skill refuses. Nothing here chooses a model; the Founder does, and the recommendation
/// is only shown to him.
/// </summary>
public static class WebsiteHostingModels
{
    public const string Key = "Website:HostingModel";
    public const string Undecided = "UNDECIDED";
    public const string WaooawHostedStatic = "WAOOAW_HOSTED_STATIC";
    public const string OwnerDomainStatic = "OWNER_DOMAIN_STATIC";
    public const string OwnerBuilderHandoff = "OWNER_BUILDER_HANDOFF";

    public const string Recommended = WaooawHostedStatic;

    public static readonly IReadOnlyList<string> All =
    [
        Undecided,
        WaooawHostedStatic,
        OwnerDomainStatic,
        OwnerBuilderHandoff,
    ];

    public static string Normalize(string? value)
    {
        var text = value?.Trim().ToUpperInvariant();
        return text is WaooawHostedStatic or OwnerDomainStatic or OwnerBuilderHandoff
            ? text
            : Undecided;
    }
}

public static class WebsiteHostingCodes
{
    public const string ModelUndecided = "HOSTING_MODEL_UNDECIDED";
}

/// <summary>The closed owner steps a model asks for. They are codes for the owner screen, never prose.</summary>
public static class WebsiteOwnerSteps
{
    public const string ApprovesSitePackage = "OWNER_APPROVES_SITE_PACKAGE";
    public const string ChoosesAddress = "OWNER_CHOOSES_ADDRESS";
    public const string HoldsDomain = "OWNER_HOLDS_DOMAIN";
    public const string ProvidesHosting = "OWNER_PROVIDES_HOSTING";
    public const string AppliesApprovedFiles = "OWNER_APPLIES_APPROVED_FILES";
    public const string HoldsBuilderAccount = "OWNER_HOLDS_BUILDER_ACCOUNT";
    public const string AppliesChangePackage = "OWNER_APPLIES_CHANGE_PACKAGE";
}

/// <summary>
/// What one hosting model means. <see cref="WaooawHosts"/> says who would serve the site; <see cref="Provisioned"/> is always false: this
/// contract only states the model, no domain, host, certificate or account is created by it.
/// </summary>
public sealed record WebsiteHostingContract(
    string Model,
    bool WaooawHosts,
    IReadOnlyList<string> OwnerMustDo
)
{
    public bool Provisioned => false;
}

public sealed record WebsiteHostingDecision(
    bool Allowed,
    string? Code,
    WebsiteHostingContract? Contract
)
{
    public static WebsiteHostingDecision Refuse(string code) => new(false, code, null);
}

public interface IWebsiteHostingModel
{
    string Current { get; }
}

public sealed class ConfigurationWebsiteHostingModel(IConfiguration configuration)
    : IWebsiteHostingModel
{
    public string Current =>
        WebsiteHostingModels.Normalize(configuration[WebsiteHostingModels.Key]);
}

/// <summary>The executor-side contract of the website skill: it states, per model, what the owner must do, and refuses while the model is undecided.</summary>
public sealed class WebsiteHostingGate(IWebsiteHostingModel model)
{
    private static readonly IReadOnlyDictionary<string, WebsiteHostingContract> Contracts =
        new Dictionary<string, WebsiteHostingContract>(StringComparer.Ordinal)
        {
            [WebsiteHostingModels.WaooawHostedStatic] = new(
                WebsiteHostingModels.WaooawHostedStatic,
                true,
                [WebsiteOwnerSteps.ApprovesSitePackage, WebsiteOwnerSteps.ChoosesAddress]
            ),
            [WebsiteHostingModels.OwnerDomainStatic] = new(
                WebsiteHostingModels.OwnerDomainStatic,
                false,
                [
                    WebsiteOwnerSteps.HoldsDomain,
                    WebsiteOwnerSteps.ProvidesHosting,
                    WebsiteOwnerSteps.AppliesApprovedFiles,
                ]
            ),
            [WebsiteHostingModels.OwnerBuilderHandoff] = new(
                WebsiteHostingModels.OwnerBuilderHandoff,
                false,
                [WebsiteOwnerSteps.HoldsBuilderAccount, WebsiteOwnerSteps.AppliesChangePackage]
            ),
        };

    public WebsiteHostingDecision Decide() =>
        Contracts.TryGetValue(model.Current, out var contract)
            ? new WebsiteHostingDecision(true, null, contract)
            : WebsiteHostingDecision.Refuse(WebsiteHostingCodes.ModelUndecided);
}
