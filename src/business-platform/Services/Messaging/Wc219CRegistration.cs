// Implements: architecture/reference/components/dma-executors-pack.md §7 (WC219-R037 to WC219-R050)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-068, ADR-069

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.Messaging;

/// <summary>
/// The replies and WhatsApp executor of WC-219 (package C). It reads the shared pre-flight, the sandbox guard and the intent store from the
/// publish pipeline's registration (<c>AddWc217Publication</c>), which must be added first because checks 2 and 3 are decorated here.
/// Every switch is off by default (<c>MessagingExecutor:Enabled</c>); every port defaults to a fail-closed implementation, so with nothing
/// connected both clients are mode <c>NONE</c>, no approval, no inbox fact, no template and no Thread Catalog unit exist, and nothing is
/// sent. The consent and thread readers default to the policy group's unavailable readers: the inbox registration must replace them.
/// </summary>
public static class Wc219CRegistration
{
    private sealed class CostDecorated;

    private sealed class PolicyDecorated;

    public static IServiceCollection AddWc219Messaging(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        services.TryAddSingleton(TimeProvider.System);
        services.TryAddSingleton(provider =>
            MessagingOptions.From(
                configuration,
                provider.GetService<IHostEnvironment>()?.EnvironmentName
            )
        );
        services.TryAddSingleton<IMetaMessagingClient, UnconfiguredMetaMessagingClient>();
        services.TryAddSingleton<IWhatsAppBusinessClient, UnconfiguredWhatsAppBusinessClient>();
        services.TryAddSingleton<IMessagingApprovalReader, UnconfiguredMessagingApprovalReader>();
        services.TryAddSingleton<IMessagingTargetReader, UnavailableMessagingTargetReader>();
        services.TryAddSingleton<
            IMessagingTemplateRegistry,
            UnconfiguredMessagingTemplateRegistry
        >();
        services.TryAddSingleton<
            IMessagingConnectionReadiness,
            UnconfiguredMessagingConnectionReadiness
        >();
        services.TryAddSingleton<
            IMessagingUnitReservations,
            UnconfiguredMessagingUnitReservations
        >();
        services.TryAddSingleton<
            IMessagingThreadCatalogUnits,
            UnregisteredMessagingThreadCatalogUnits
        >();
        services.TryAddSingleton<IQueuedMessageCanceller, NoQueuedMessages>();
        services.TryAddSingleton<IConsentReader, UnavailableConsentReader>();
        services.TryAddSingleton<IContactThreadReader, UnavailableContactThreadReader>();
        services.TryAddSingleton<IEnvironmentNumberDirectory>(provider =>
            provider.GetService<IWhatsAppWebhookCredentials>() is { } binding
                ? new SenderBindingEnvironmentNumbers(binding)
                : new UnconfiguredEnvironmentNumberDirectory()
        );
        services.TryAddSingleton<IMessagingRuleSetSource>(provider =>
            provider.GetService<RuleSetRepository>() is { } rules
                ? new PolicyMessagingRuleSetSource(rules)
                : new UnavailableMessagingRuleSetSource()
        );

        // Check 2 and check 3 of the shared pre-flight are family-blind: the messaging family goes to its own dispatch rechecks and unit
        // reservation, every other family to the port that was registered before.
        if (services.All(descriptor => descriptor.ServiceType != typeof(PolicyDecorated)))
        {
            services.AddSingleton<PolicyDecorated>();
            var previous = services.LastOrDefault(descriptor =>
                descriptor.ServiceType == typeof(IPublicationPolicyPort)
            );
            if (previous is not null)
                services.Remove(previous);
            services.AddScoped<IPublicationPolicyPort>(provider => new MessagingPolicyPort(
                Inner<IPublicationPolicyPort>(
                    provider,
                    previous,
                    () => new UnconfiguredPolicyPort()
                ),
                provider.GetRequiredService<MessagingDispatchGate>(),
                provider.GetService<IPolicyCheckService>(),
                provider.GetRequiredService<IPublicationApprovalReader>()
            ));
        }
        if (services.All(descriptor => descriptor.ServiceType != typeof(CostDecorated)))
        {
            services.AddSingleton<CostDecorated>();
            var previous = services.LastOrDefault(descriptor =>
                descriptor.ServiceType == typeof(ICostReservationPort)
            );
            if (previous is not null)
                services.Remove(previous);
            services.AddScoped<ICostReservationPort>(provider => new MessagingCostReservationPort(
                Inner<ICostReservationPort>(provider, previous, () => new NoCostReservation()),
                provider.GetRequiredService<IMessagingUnitReservations>(),
                provider.GetRequiredService<IMessagingThreadCatalogUnits>(),
                provider.GetRequiredService<IMessagingTemplateRegistry>()
            ));
        }

        services.TryAddScoped(provider => new MessagingDispatchGate(
            provider.GetRequiredService<IConsentReader>(),
            provider.GetRequiredService<IContactThreadReader>(),
            provider.GetRequiredService<IMessagingTargetReader>(),
            provider.GetRequiredService<IMessagingRuleSetSource>(),
            provider.GetRequiredService<IMessagingTemplateRegistry>(),
            provider.GetRequiredService<TimeProvider>()
        ));
        services.TryAddEnumerable(
            ServiceDescriptor.Scoped<IFamilyPreflight, MessagingFamilyPreflight>()
        );
        services.TryAddScoped(provider => new MessagingExecutor(
            provider.GetRequiredService<IExecutorPreflight>(),
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IMetaMessagingClient>(),
            provider.GetRequiredService<IWhatsAppBusinessClient>(),
            provider.GetRequiredService<MessagingDispatchGate>(),
            provider.GetRequiredService<IMessagingTemplateRegistry>(),
            provider.GetRequiredService<IMessagingUnitReservations>(),
            provider.GetRequiredService<IQueuedMessageCanceller>(),
            provider.GetRequiredService<MessagingOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<MessagingExecutor>>(),
            provider.GetService<Waooaw.BusinessPlatform.Services.Ledger.IApplicationExecutionRecorder>()
        ));
        services.TryAddScoped<IMessagingConnection>(provider =>
            provider.GetRequiredService<MessagingExecutor>()
        );
        services.TryAddScoped(provider => new MessagingReconciler(
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IMetaMessagingClient>(),
            provider.GetRequiredService<IWhatsAppBusinessClient>(),
            provider.GetRequiredService<IMessagingUnitReservations>(),
            provider.GetRequiredService<MessagingOptions>(),
            provider.GetRequiredService<TimeProvider>(),
            provider.GetService<ILogger<MessagingReconciler>>()
        ));
        services.AddHostedService<MessagingSweepWorker>();
        return services;
    }

    private static T Inner<T>(IServiceProvider provider, ServiceDescriptor? previous, Func<T> none)
        where T : class =>
        previous switch
        {
            null => none(),
            { ImplementationInstance: T instance } => instance,
            { ImplementationFactory: { } factory } => (T)factory(provider),
            { ImplementationType: { } type } => (T)
                ActivatorUtilities.CreateInstance(provider, type),
            _ => none(),
        };
}
