// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §7, §12 (WC219 package A: the Contact Book, the lead case and the real readers of pack I)
// Constitutional basis: C-023, C-048, C-059, C-062, C-063, FD-22, ADR-068

using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Policy;

namespace Waooaw.BusinessPlatform.Services.Inbox;

public static class Wc219ARegistration
{
    /// <summary>
    /// Registers the Contact Book services and replaces the fail-closed consent and thread readers of pack I with the real ones; <c>Replace</c>
    /// makes them win whichever registration runs first. Nothing is switched on: every route, reader and receiver answers as if it were not
    /// there while <c>SkillEngine:InboxEnabled</c> (<c>dma_inbox_enabled</c>) is off, and a channel other than the fake one is not connected.
    /// </summary>
    public static IServiceCollection AddWc219Inbox(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.TryAddSingleton(TimeProvider.System);
        services.TryAddSingleton<IInboxStore>(_ => new PostgresInboxStore(connection));
        services.TryAddSingleton<IOwnerAlertDeclarer, ScopedOwnerAlertDeclarer>();
        services.TryAddSingleton<IMarketingQueueCanceller, NoQueuedMarketing>();
        services.TryAddSingleton<IInboxOwnerNotifier, DeclaredInboxOwnerNotifier>();
        services.TryAddSingleton<IInboxOwnerAccess>(provider =>
            provider.GetService<Microsoft.EntityFrameworkCore.IDbContextFactory<Infrastructure.EmploymentRelationshipDbContext>>()
                is { } factory
                ? new EmploymentInboxOwnerAccess(factory)
                : new UnavailableInboxOwnerAccess()
        );
        services.TryAddEnumerable(ServiceDescriptor.Singleton<IInboxChannelSender, FakeChannel>());
        services.TryAddSingleton<IdentityHasher>();
        services.TryAddSingleton<InboxEventPublisher>();
        services.TryAddSingleton<ConsentLedger>();
        services.TryAddSingleton<AudienceSegmentService>();
        services.TryAddSingleton<LeadCaseService>();
        services.TryAddSingleton<ThreadService>();
        services.TryAddSingleton<ContactAggregate>();
        services.TryAddSingleton<MergeProposalService>();
        services.TryAddSingleton<InboxService>();
        services.TryAddSingleton<ChannelWebhookReceiver>();
        services.TryAddSingleton<InboxProposalService>();
        services.TryAddSingleton<IInboxWorkloadAuthority, InboxWorkloadAuthority>();
        services.Replace(ServiceDescriptor.Singleton<IConsentReader, ConsentReader>());
        services.Replace(ServiceDescriptor.Singleton<IContactThreadReader, ContactThreadReader>());
        return services;
    }
}
