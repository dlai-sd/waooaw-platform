// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (WC-219 package W1: wiring, models and one-tap confirm)
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Services.Website;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>
/// The wiring WC-218 left open and the three closed models of WC-219. Nothing here switches anything on: the delivery URLs are durable
/// whenever pictures are served, the wallet and hosting models read <c>AdsExecutor:WalletModel</c> and <c>Website:HostingModel</c> at each
/// use and are <c>UNDECIDED</c> (a refusal) until the Founder sets them, and the one-tap confirmation answers 404 while
/// <c>BookingExecutor:Enabled</c> is off. <c>Replace</c> makes these win whichever registration runs first.
/// </summary>
public static class Wc219WRegistration
{
    public static IServiceCollection AddWc219Wiring(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.TryAddSingleton(TimeProvider.System);

        // Durable delivery URLs: the URL a provider fetches is served by any instance and survives a restart.
        services.TryAddSingleton(MediaDeliveryOptions.From(configuration));
        services.TryAddSingleton(PublicationTiming.Default);
        services.TryAddSingleton<IApprovedAssetSource, UnconfiguredApprovedAssetSource>();
        services.TryAddSingleton<IMediaUrlGrantStore>(_ => new PostgresMediaUrlGrantStore(
            connection
        ));
        services.Replace(
            ServiceDescriptor.Singleton<IMediaDeliveryUrlService>(
                provider => new MediaDeliveryUrlService(
                    provider.GetRequiredService<IApprovedAssetSource>(),
                    provider.GetRequiredService<MediaDeliveryOptions>(),
                    provider.GetRequiredService<TimeProvider>(),
                    provider.GetRequiredService<PublicationTiming>(),
                    provider.GetService<ILogger<MediaDeliveryUrlService>>(),
                    provider.GetRequiredService<IMediaUrlGrantStore>()
                )
            )
        );

        // The two closed models, read at each use so a runtime change applies without a restart.
        services.TryAddSingleton<IAdsWalletModel>(_ => new ConfigurationAdsWalletModel(
            configuration
        ));
        services.TryAddSingleton<IWebsiteHostingModel>(_ => new ConfigurationWebsiteHostingModel(
            configuration
        ));
        services.TryAddSingleton(provider => new WebsiteHostingGate(
            provider.GetRequiredService<IWebsiteHostingModel>()
        ));

        // The one-tap confirmation of a paid hold; the booking registrations supply the rest.
        services.TryAddSingleton(provider =>
            BookingOptions.From(
                configuration,
                provider.GetService<IHostEnvironment>()?.EnvironmentName
            )
        );
        services.TryAddSingleton<IBookingHoldStore>(_ => new PostgresBookingHoldStore(connection));
        services.TryAddSingleton<IPaidBookingHolds>(_ => new PostgresPaidBookingHolds(connection));
        services.Replace(
            ServiceDescriptor.Singleton(provider => new BookingSettlement(
                provider.GetRequiredService<IBookingHoldStore>(),
                provider.GetRequiredService<IBookingOwnerAlerts>(),
                provider.GetRequiredService<TimeProvider>(),
                announcePaid: true
            ))
        );
        services.TryAddScoped<IBookingSecondAct>(provider => new ApprovalBookingSecondAct(
            provider.GetRequiredService<ApprovalArtifactService>(),
            provider.GetRequiredService<RealWorkDecisionService>()
        ));
        services.TryAddScoped(provider => new BookingOneTapConfirm(
            provider.GetRequiredService<IBookingHoldStore>(),
            provider.GetRequiredService<IPaidBookingHolds>(),
            provider.GetRequiredService<IApprovedBookingTermsReader>(),
            provider.GetRequiredService<IPaymentProviderClient>(),
            provider.GetRequiredService<BookingSettlement>(),
            provider.GetRequiredService<IBookingSecondAct>(),
            provider.GetRequiredService<IBookingPaymentConnection>(),
            provider.GetRequiredService<BookingOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<BookingOneTapConfirm>>()
        ));
        return services;
    }
}
