// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §7, §14 (WC217-R001, WC217-R011, WC217-R013, WC217-R023, WC217-R024)
// Constitutional basis: C-023, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.RealWork;

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>When the Agent Operation store cannot be resolved the Meta allow-list cannot be read, which the guard treats as "on".</summary>
public sealed class UnreadableMetaSandboxSettings : IMetaSandboxSettings
{
    public Task<MetaSandboxSettings> ReadAsync(CancellationToken ct) =>
        Task.FromException<MetaSandboxSettings>(
            new InvalidOperationException("sandbox_unreadable")
        );
}

/// <summary>When no policy service is registered nothing can vouch for the digest, so the check refuses.</summary>
public sealed class UnconfiguredPolicyPort : IPublicationPolicyPort
{
    public Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct) =>
        Task.FromResult(PreflightResult.Refuse(PublicationCodes.PolicyBlocked));
}

/// <summary>
/// The publish pipeline of WC-217: the sandbox guard, the seven pre-flight checks, the intent store, the Meta family, the publication
/// service, the reconciliation worker and the media delivery URLs. Every behaviour is behind <c>Publication:Enabled</c> (default off);
/// every default fails closed. Executor families register their own <see cref="IFamilyPreflight"/> in their own files.
/// </summary>
public static class Wc217ARegistration
{
    public static IServiceCollection AddWc217Publication(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";

        services.TryAddSingleton(PublicationOptions.From(configuration));
        services.TryAddSingleton(MediaDeliveryOptions.From(configuration));
        services.TryAddSingleton(PublicationTiming.Default);
        services.TryAddSingleton<IPublicationIntentStore>(
            provider => new PostgresPublicationIntentStore(
                connection,
                provider.GetService<TimeProvider>()
            )
        );
        services.TryAddSingleton<ICapabilityRuleSource, SeedCapabilityRuleSource>();
        services.TryAddSingleton<IApprovedAssetSource, UnconfiguredApprovedAssetSource>();
        services.TryAddSingleton<IMediaDeliveryUrlService>(provider => new MediaDeliveryUrlService(
            provider.GetRequiredService<IApprovedAssetSource>(),
            provider.GetRequiredService<MediaDeliveryOptions>(),
            provider.GetService<TimeProvider>() ?? TimeProvider.System,
            provider.GetRequiredService<PublicationTiming>(),
            provider.GetService<ILogger<MediaDeliveryUrlService>>()
        ));

        // One SandboxGuard for every family: on by default, an absent or unreadable setting means on, a lift is read per family.
        services.TryAddSingleton<ISandboxAllowLists>(_ => new ConfigurationSandboxAllowLists(
            configuration
        ));
        services.TryAddSingleton<ISandboxLiftPrerequisites, ClosedSandboxLift>();
        services.TryAddSingleton<IMetaSandboxSettings>(provider =>
            provider.GetService<IAgentOperationStore>() is { } store
                ? new AgentOperationMetaSandboxSettings(store)
                : new UnreadableMetaSandboxSettings()
        );
        services.TryAddSingleton<ISandboxGuard>(provider => new SandboxGuard(
            provider.GetRequiredService<IMetaSandboxSettings>(),
            provider.GetRequiredService<ISandboxAllowLists>(),
            provider.GetRequiredService<ISandboxLiftPrerequisites>()
        ));

        // The Meta family over one custody component.
        services.TryAddSingleton<IMetaPublishConnection>(
            provider => new ProviderCustodyMetaPublishConnection(
                provider.GetRequiredService<ICustomerConnectionInterface>(),
                provider.GetRequiredService<SocialCallLedger>(),
                provider.GetRequiredService<ISecretVault>(),
                provider.GetRequiredService<SocialPlatformRegistry>(),
                provider.GetService<TimeProvider>() ?? TimeProvider.System,
                provider.GetService<ConnectionEventOptions>(),
                provider.GetService<ILogger<ProviderCustodyMetaPublishConnection>>()
            )
        );
        services.TryAddEnumerable(
            ServiceDescriptor.Scoped<IFamilyPreflight, MetaPublishFamilyPreflight>()
        );

        // The ports behind the seven checks.
        services.TryAddScoped<IPublicationApprovalReader>(provider => new OperationApprovalReader(
            provider.GetRequiredService<IAgentOperationStore>(),
            provider.GetRequiredService<IApprovedArtifactLinks>()
        ));
        services.TryAddScoped<IPublicationPolicyPort>(provider =>
            provider.GetService<IPolicyCheckService>() is { } policy
                ? new PolicyRecheckPort(
                    policy,
                    provider.GetRequiredService<IPublicationApprovalReader>(),
                    provider.GetService<TimeProvider>() ?? TimeProvider.System
                )
                : new UnconfiguredPolicyPort()
        );
        services.TryAddScoped<ICostReservationPort, NoCostReservation>();
        services.TryAddScoped<IPublishAuthorityReader>(
            provider => new OperationPublishAuthorityReader(
                provider.GetRequiredService<IAgentOperationStore>(),
                provider.GetService<TimeProvider>() ?? TimeProvider.System
            )
        );
        services.TryAddScoped<IScopeTargetReader>(provider => new ApprovalScopeTargetReader(
            provider.GetRequiredService<ApprovalArtifactService>()
        ));
        services.TryAddScoped<IPublicationStopReader>(provider =>
            provider.GetService<KillSwitchService>() is { } killSwitch
            && provider.GetService<ConversationStopFence>() is { } fence
                ? new KillSwitchStopReader(killSwitch, fence)
                : new UnreadableStopReader()
        );
        services.TryAddScoped<IPublicationItemSettler>(provider => new OperationItemSettler(
            provider.GetRequiredService<IAgentOperationStore>(),
            provider.GetService<TimeProvider>() ?? TimeProvider.System
        ));
        services.TryAddScoped<IPublicationTimeline>(provider =>
            provider.GetService<RealWorkTimelineService>() is { } timeline
                ? new RealWorkPublicationTimeline(
                    timeline,
                    provider.GetService<ILogger<RealWorkPublicationTimeline>>()
                )
                : new NoPublicationTimeline()
        );

        // The seven checks in their order; the chain refuses to build without all seven.
        services.TryAddEnumerable(
            ServiceDescriptor.Scoped<IPreflightCheck, ApprovalEvidenceCheck>()
        );
        services.TryAddEnumerable(ServiceDescriptor.Scoped<IPreflightCheck, PolicyVerdictCheck>());
        services.TryAddEnumerable(
            ServiceDescriptor.Scoped<IPreflightCheck, CostReservationCheck>()
        );
        services.TryAddEnumerable(
            ServiceDescriptor.Scoped<IPreflightCheck, ConnectionReadinessCheck>()
        );
        services.TryAddEnumerable(
            ServiceDescriptor.Scoped<IPreflightCheck, TargetAndAuthorityCheck>()
        );
        services.TryAddEnumerable(ServiceDescriptor.Scoped<IPreflightCheck, StopCheck>());
        services.TryAddEnumerable(ServiceDescriptor.Scoped<IPreflightCheck, IdempotencyCheck>());
        services.TryAddScoped(provider => new FamilyPreflights(
            provider.GetServices<IFamilyPreflight>()
        ));
        services.TryAddScoped(provider => new PreflightChain(
            provider.GetServices<IPreflightCheck>()
        ));
        services.TryAddScoped<IClearingPreflight>(provider =>
            provider.GetRequiredService<PreflightChain>()
        );
        services.TryAddScoped<IExecutorPreflight>(provider =>
            provider.GetRequiredService<PreflightChain>()
        );

        services.TryAddScoped(provider => new PublicationReconciler(
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IMetaPublishConnection>(),
            provider.GetRequiredService<IPublicationStopReader>(),
            provider.GetRequiredService<IPublicationItemSettler>(),
            provider.GetRequiredService<IPublicationTimeline>(),
            provider.GetRequiredService<IMediaDeliveryUrlService>(),
            provider.GetService<TimeProvider>() ?? TimeProvider.System,
            provider.GetRequiredService<PublicationTiming>(),
            provider.GetService<ILogger<PublicationReconciler>>()
        ));
        services.TryAddScoped(provider => new PublicationService(
            provider.GetRequiredService<IPublicationIntentStore>(),
            provider.GetRequiredService<IClearingPreflight>(),
            provider.GetRequiredService<IMetaPublishConnection>(),
            provider.GetRequiredService<IMediaDeliveryUrlService>(),
            provider.GetRequiredService<ICapabilityRuleSource>(),
            provider.GetRequiredService<IPublicationApprovalReader>(),
            provider.GetRequiredService<PublicationReconciler>(),
            provider.GetRequiredService<IPublicationTimeline>(),
            provider.GetRequiredService<PublicationOptions>(),
            provider.GetService<TimeProvider>() ?? TimeProvider.System,
            provider.GetRequiredService<PublicationTiming>(),
            provider.GetService<ILogger<PublicationService>>(),
            provider.GetService<Waooaw.BusinessPlatform.Services.Ledger.IApplicationExecutionRecorder>()
        ));
        services.TryAddScoped<IPublicationService>(provider =>
            provider.GetRequiredService<PublicationService>()
        );
        services.AddHostedService<ReconciliationWorker>();
        return services;
    }
}
