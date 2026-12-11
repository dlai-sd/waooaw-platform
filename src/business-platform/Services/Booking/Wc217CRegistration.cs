// Implements: architecture/reference/components/dma-executors-pack.md §6 (WC217-R046 to WC217-R060)
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Booking;

/// <summary>
/// The booking and payment executor of WC-217 (package C). It reads the executor, the shared pre-flight, the sandbox guard and the intent
/// store from the publish pipeline's registration (<c>AddWc217Publication</c>), so that registration must be added too. Every switch is
/// off by default (<c>BookingExecutor:Enabled</c>); every port defaults to a fail-closed implementation, so with nothing connected the
/// payment provider is mode <c>NONE</c>, no approved terms exist and nothing is queued.
/// </summary>
public static class Wc217CRegistration
{
    public static IServiceCollection AddWc217Booking(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.TryAddSingleton(TimeProvider.System);
        services.TryAddSingleton(provider =>
            BookingOptions.From(
                configuration,
                provider.GetService<IHostEnvironment>()?.EnvironmentName
            )
        );
        services.TryAddSingleton<IBookingHoldStore>(_ => new PostgresBookingHoldStore(connection));
        services.TryAddSingleton<IPaymentProviderClient, UnconfiguredPaymentProviderClient>();
        services.TryAddSingleton<
            IApprovedBookingTermsReader,
            UnconfiguredApprovedBookingTermsReader
        >();
        services.TryAddSingleton<IPaymentAccountReadiness, UnconfiguredPaymentAccountReadiness>();
        services.TryAddSingleton<IBookingOutboundQueue, UnconfiguredBookingOutboundQueue>();
        services.TryAddSingleton<IBookingOwnerAlerts, UnconfiguredBookingOwnerAlerts>();
        services.TryAddSingleton<IPaymentWebhookVerifier>(_ => new ConfiguredPaymentWebhookVerifier(
            configuration
        ));
        services.TryAddSingleton<IPaymentEventParser, NeutralPaymentEventParser>();
        services.TryAddEnumerable(
            ServiceDescriptor.Singleton<IFamilyPreflight, PaymentFamilyPreflight>()
        );
        services.TryAddScoped(provider => new BookingExecutor(
            provider.GetRequiredService<IExecutorPreflight>(),
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IBookingHoldStore>(),
            provider.GetRequiredService<IPaymentProviderClient>(),
            provider.GetRequiredService<IApprovedBookingTermsReader>(),
            provider.GetRequiredService<IBookingOutboundQueue>(),
            provider.GetRequiredService<IBookingOwnerAlerts>(),
            provider.GetRequiredService<BookingOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<BookingExecutor>>()
        ));
        services.TryAddScoped<IBookingPaymentConnection>(provider =>
            provider.GetRequiredService<BookingExecutor>()
        );
        services.TryAddSingleton(provider => new BookingSettlement(
            provider.GetRequiredService<IBookingHoldStore>(),
            provider.GetRequiredService<IBookingOwnerAlerts>(),
            provider.GetRequiredService<TimeProvider>()
        ));
        services.TryAddSingleton(provider => new PaymentWebhookReceiver(
            provider.GetRequiredService<IPaymentWebhookVerifier>(),
            provider.GetRequiredService<IPaymentEventParser>(),
            provider.GetRequiredService<IBookingHoldStore>(),
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<BookingSettlement>(),
            provider.GetRequiredService<BookingOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<PaymentWebhookReceiver>>()
        ));
        services.TryAddSingleton(provider => new BookingReconciler(
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IBookingHoldStore>(),
            provider.GetRequiredService<IPaymentProviderClient>(),
            provider.GetRequiredService<BookingSettlement>(),
            provider.GetRequiredService<IBookingOutboundQueue>(),
            provider.GetRequiredService<IBookingOwnerAlerts>(),
            provider.GetRequiredService<BookingOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<BookingReconciler>>()
        ));
        services.AddHostedService<BookingStartupCheck>();
        services.AddHostedService<BookingSweepWorker>();
        return services;
    }
}
