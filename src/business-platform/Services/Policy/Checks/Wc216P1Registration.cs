// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §7, §8 (WC216-R013, WC216-R015)
// Constitutional basis: C-048, C-049, C-059, C-063

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// The eleven policy checks of pack I, and the fail-closed default of every reader that group J (WC-219) will supply. A real reader
/// registered before this call wins (<c>TryAdd</c>); a later one must use <c>Replace</c>. Nothing here is switched on by itself:
/// <c>Policy:Enabled</c> is read by the service.
/// </summary>
public static class Wc216P1Registration
{
    public static IServiceCollection AddWc216PolicyChecks(this IServiceCollection services)
    {
        services.TryAddSingleton<IConsentReader, UnavailableConsentReader>();
        services.TryAddSingleton<IContactThreadReader, UnavailableContactThreadReader>();
        services.TryAddSingleton<IActionPermissionReader, UnavailableActionPermissionReader>();
        services.TryAddSingleton<ILikenessConsentReader, UnavailableLikenessConsentReader>();

        services.TryAddEnumerable(ServiceDescriptor.Singleton<IPolicyCheck, ConsentOptInCheck>());
        services.TryAddEnumerable(ServiceDescriptor.Singleton<IPolicyCheck, ChannelWindowCheck>());
        services.TryAddEnumerable(ServiceDescriptor.Singleton<IPolicyCheck, QuietHoursCheck>());
        services.TryAddEnumerable(ServiceDescriptor.Singleton<IPolicyCheck, ClaimsDomainCheck>());
        // The approved offer list is WC-215's store; without it the check holds the item instead of failing the container.
        services.TryAddEnumerable(
            ServiceDescriptor.Singleton<IPolicyCheck, OfferTermsCheck>(
                provider => new OfferTermsCheck(provider.GetService<IApprovedOfferStore>())
            )
        );
        services.TryAddEnumerable(ServiceDescriptor.Singleton<IPolicyCheck, AiLabelCheck>());
        services.TryAddEnumerable(
            ServiceDescriptor.Singleton<IPolicyCheck, LikenessConsentCheck>()
        );
        services.TryAddEnumerable(ServiceDescriptor.Singleton<IPolicyCheck, AiDisclosureCheck>());
        services.TryAddEnumerable(ServiceDescriptor.Singleton<IPolicyCheck, VoiceConductCheck>());
        services.TryAddEnumerable(ServiceDescriptor.Singleton<IPolicyCheck, ActionOptInCheck>());
        services.TryAddEnumerable(ServiceDescriptor.Singleton<IPolicyCheck, ReviewFairAskCheck>());
        // The professional's own restrictions, as data in the rule set; with none declared the check passes. Needs the fact store and a clock.
        services.TryAddEnumerable(
            ServiceDescriptor.Singleton<IPolicyCheck, RestrictionsFactsCheck>(
                provider => new RestrictionsFactsCheck(
                    provider.GetService<IContextFactStore>(),
                    provider.GetService<TimeProvider>() ?? TimeProvider.System
                )
            )
        );
        return services;
    }
}
