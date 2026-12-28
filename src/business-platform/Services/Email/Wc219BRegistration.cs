// Implements: architecture/reference/components/dma-executors-pack.md §4.2, §2.2 (registration of the email executor; default-off, fail-closed defaults) (WC219-R023 to WC219-R036)
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Email;

/// <summary>
/// The email executor of WC-219 (package B). It reads the shared pre-flight, the sandbox guard and the intent store from the publish
/// pipeline's registration (<c>AddWc217Publication</c>), so that registration must be added too. Every switch is off by default
/// (<c>EmailExecutor:Enabled</c>); every port defaults to a fail-closed implementation, so with nothing connected the provider client
/// refuses, no sender is authenticated, no contact has an email identity, no Thread Catalog unit exists and nothing is sent. The sandbox
/// allow-list is <c>Sandbox:AllowEmail</c> (read by the shared guard; empty means nobody is allowed).
/// </summary>
public static class Wc219BRegistration
{
    private sealed class PortsDecorated;

    public static IServiceCollection AddWc219Email(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton(TimeProvider.System);
        services.TryAddSingleton(EmailOptions.From(configuration));
        services.TryAddSingleton<IEmailProviderClient, UnconfiguredEmailProviderClient>();
        services.TryAddSingleton<IEmailProviderReader>(provider =>
            provider.GetRequiredService<IEmailProviderClient>()
        );
        services.TryAddSingleton<IEmailRecipientDirectory, UnconfiguredEmailRecipientDirectory>();
        services.TryAddSingleton<IEmailSenderVerifier>(provider => new ProviderEmailSenderVerifier(
            provider.GetRequiredService<IEmailProviderReader>()
        ));
        services.TryAddSingleton<IEmailThreadCatalogUnits, UnregisteredEmailThreadCatalogUnits>();
        services.TryAddSingleton<IEmailSpendReservations, UnconfiguredEmailSpendReservations>();
        services.TryAddSingleton<IEmailConsentLedgerWriter, UnconfiguredEmailConsentLedgerWriter>();
        services.TryAddSingleton<IEmailLinkSigner>(_ => new ConfiguredEmailLinkSigner(
            configuration
        ));
        services.TryAddSingleton<IEmailEventVerifier>(_ => new ConfiguredEmailEventVerifier(
            configuration
        ));
        services.TryAddSingleton(provider => new EmailUnsubscribeTokens(
            provider.GetRequiredService<IEmailLinkSigner>()
        ));
        services.TryAddSingleton(provider => new EmailUnsubscribeLinks(
            provider.GetRequiredService<EmailOptions>(),
            provider.GetRequiredService<EmailUnsubscribeTokens>()
        ));
        services.TryAddScoped<IEmailApprovalReader>(provider =>
            provider.GetService<IApprovedArtifactLinks>() is { } links
            && provider.GetService<RealWorkDecisionService>() is { } decisions
                ? new RealWorkEmailApprovalReader(links, decisions)
                : new UnconfiguredEmailApprovalReader()
        );
        services.TryAddScoped<IEmailOfferTerms>(provider =>
            provider.GetService<IApprovedOfferStore>() is { } offers
                ? new ApprovedOfferEmailTerms(offers)
                : new UnavailableEmailOfferTerms()
        );
        services.TryAddScoped<EmailRecheckNotes>();

        services.TryAddEnumerable(
            ServiceDescriptor.Scoped<IFamilyPreflight, EmailFamilyPreflight>()
        );
        DecoratePorts(services);

        services.TryAddScoped(provider => new EmailExecutor(
            provider.GetRequiredService<IExecutorPreflight>(),
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<ISandboxGuard>(),
            provider.GetRequiredService<IEmailProviderClient>(),
            provider.GetRequiredService<IEmailRecipientDirectory>(),
            provider.GetRequiredService<IEmailApprovalReader>(),
            provider.GetRequiredService<IEmailThreadCatalogUnits>(),
            provider.GetRequiredService<IEmailSpendReservations>(),
            provider.GetRequiredService<IEmailOfferTerms>(),
            provider.GetRequiredService<EmailUnsubscribeLinks>(),
            provider.GetRequiredService<EmailRecheckNotes>(),
            provider.GetRequiredService<EmailOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<EmailExecutor>>(),
            provider.GetService<Waooaw.BusinessPlatform.Services.Ledger.IApplicationExecutionRecorder>()
        ));
        services.TryAddScoped(provider => new EmailReconciler(
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IEmailProviderReader>(),
            provider.GetRequiredService<EmailOptions>(),
            provider.GetRequiredService<TimeProvider>()
        ));
        services.TryAddScoped(provider => new EmailUnsubscribeReceiver(
            provider.GetRequiredService<EmailUnsubscribeTokens>(),
            provider.GetRequiredService<IEmailConsentLedgerWriter>(),
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<EmailUnsubscribeReceiver>>()
        ));
        services.TryAddScoped(provider => new EmailEventReceiver(
            provider.GetRequiredService<IEmailEventVerifier>(),
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IEmailConsentLedgerWriter>(),
            provider.GetRequiredService<EmailOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<EmailEventReceiver>>()
        ));
        services.AddHostedService<EmailSweepWorker>();
        return services;
    }

    // Checks 2 and 3 of the shared pre-flight are family-blind: the email family goes to its own port, every other family to the port that
    // was registered before.
    private static void DecoratePorts(IServiceCollection services)
    {
        if (services.Any(descriptor => descriptor.ServiceType == typeof(PortsDecorated)))
            return;
        services.AddSingleton<PortsDecorated>();
        var cost = Take<ICostReservationPort>(services);
        var policy = Take<IPublicationPolicyPort>(services);
        services.AddScoped<ICostReservationPort>(provider => new EmailCostReservationPort(
            Inner<ICostReservationPort>(provider, cost, () => new NoCostReservation()),
            provider.GetRequiredService<IEmailSpendReservations>()
        ));
        services.AddScoped<IPublicationPolicyPort>(provider => new EmailPolicyPort(
            Inner<IPublicationPolicyPort>(
                provider,
                policy,
                () =>
                    provider.GetService<IPolicyCheckService>() is { } checks
                        ? new PolicyRecheckPort(
                            checks,
                            provider.GetRequiredService<IPublicationApprovalReader>(),
                            provider.GetRequiredService<TimeProvider>()
                        )
                        : new UnconfiguredPolicyPort()
            ),
            provider.GetService<IConsentReader>() ?? new UnavailableConsentReader(),
            provider.GetService<IContactThreadReader>() ?? new UnavailableContactThreadReader(),
            provider.GetRequiredService<IPublicationApprovalReader>(),
            provider.GetRequiredService<EmailRecheckNotes>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<IPolicyCheckService>()
        ));
    }

    private static ServiceDescriptor? Take<TService>(IServiceCollection services)
    {
        var previous = services.LastOrDefault(descriptor =>
            descriptor.ServiceType == typeof(TService)
        );
        if (previous is not null)
            services.Remove(previous);
        return previous;
    }

    private static TService Inner<TService>(
        IServiceProvider provider,
        ServiceDescriptor? previous,
        Func<TService> fallback
    )
        where TService : class =>
        previous switch
        {
            null => fallback(),
            { ImplementationInstance: TService instance } => instance,
            { ImplementationFactory: { } factory } => (TService)factory(provider),
            { ImplementationType: { } type } => (TService)
                ActivatorUtilities.CreateInstance(provider, type),
            _ => fallback(),
        };
}
