// Implements: architecture/reference/components/dma-executors-pack.md §6 (WC-218 package I: the real approved terms, payment-account readiness, outbound queue and owner alerts of the booking and payment executor)
// Constitutional basis: C-001, C-023, C-041, C-048, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Booking;

public static class Wc218IBookingRegistration
{
    /// <summary>
    /// Replaces the fail-closed defaults of <c>AddWc217Booking</c> with the real ones. <c>Replace</c> makes these win whichever registration
    /// runs first. Nothing here switches anything on: the executor stays behind <c>BookingExecutor:Enabled</c>, the owner alerts behind the
    /// declare switch, the release behind <c>Policy:Enabled</c>, and a source that is missing still refuses (no terms, no connected
    /// account, nothing queued). A captured payment still never confirms a booking: only the owner's confirm does.
    /// </summary>
    public static IServiceCollection AddWc218Booking(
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
        services.TryAddSingleton<IApprovedArtifactLinks, UnlinkedApprovedArtifactLinks>();
        services.TryAddSingleton<IApprovedOfferStore>(_ => new PostgresApprovedOfferStore(
            connection
        ));
        services.TryAddSingleton<IOwnerAlertDeclarer, ScopedOwnerAlertDeclarer>();
        services.TryAddSingleton<IBookingNoticeStore>(_ => new PostgresBookingNoticeStore(
            connection
        ));
        services.Replace(
            ServiceDescriptor.Singleton<IApprovedBookingTermsReader>(
                provider => new ApprovedOfferBookingTermsReader(
                    provider.GetRequiredService<IApprovedArtifactLinks>(),
                    provider.GetRequiredService<RealWorkArtifactService>(),
                    provider.GetRequiredService<IApprovedOfferStore>()
                )
            )
        );
        services.Replace(
            ServiceDescriptor.Singleton<IPaymentAccountReadiness>(
                provider => new ConnectedPaymentAccountReadiness(
                    provider.GetRequiredService<ICustomerConnectionInterface>(),
                    configuration
                )
            )
        );
        services.Replace(
            ServiceDescriptor.Singleton<IBookingOwnerAlerts>(
                provider => new DeclaredBookingOwnerAlerts(
                    provider.GetRequiredService<IOwnerAlertDeclarer>()
                )
            )
        );
        services.TryAddSingleton(provider => new DurableBookingOutboundQueue(
            provider.GetRequiredService<IBookingNoticeStore>(),
            provider.GetService<IPolicyCheckService>(),
            provider.GetRequiredService<BookingOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<DurableBookingOutboundQueue>>()
        ));
        services.Replace(
            ServiceDescriptor.Singleton<IBookingOutboundQueue>(provider =>
                provider.GetRequiredService<DurableBookingOutboundQueue>()
            )
        );
        services.TryAddSingleton<IBookingNoticeRelease>(provider =>
            provider.GetRequiredService<DurableBookingOutboundQueue>()
        );
        return services;
    }
}
