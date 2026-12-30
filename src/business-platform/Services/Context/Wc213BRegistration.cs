// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §7 (classes and files) and §12 (rollout: switches off by default)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R028, WC213-R034, WC213-R044
// Constitutional basis: C-023, C-059, C-062, C-063

using Waooaw.BusinessPlatform.Services.Ledger;

namespace Waooaw.BusinessPlatform.Services.Context;

public static class Wc213BRegistration
{
    /// <summary>
    /// Registers the context read, the improvement ledger, the proposal rules and the retention job. Nothing changes for a caller until
    /// SkillEngine:ContextReadEnabled or SkillEngine:ImprovementLedgerEnabled is true.
    /// </summary>
    public static IServiceCollection AddWc213B(
        this IServiceCollection services,
        IConfiguration configuration
    )
    {
        var connection =
            configuration.GetConnectionString("EmploymentRelationship")
            ?? configuration.GetConnectionString("DefaultConnection")
            ?? "Host=localhost;Database=waooaw_bp;Username=business_app;";
        services.AddSingleton<IContextFactStore>(_ => new PostgresContextFactStore(connection));
        services.AddSingleton<IObservationFactSource>(_ => new PostgresObservationFactSource(
            connection
        ));
        services.AddSingleton<ILedgerStore>(_ => new PostgresLedgerStore(
            connection,
            configuration.GetValue<bool>("SkillEngine:LessonPayloadStoreEnabled")
        ));
        services.AddSingleton<IScopeDenialLog, LoggerScopeDenialLog>();
        services.AddScoped<Waooaw.BusinessPlatform.Services.Ledger.LedgerEvidenceExport>(
            provider => new Waooaw.BusinessPlatform.Services.Ledger.LedgerEvidenceExport(
                provider.GetRequiredService<ILedgerStore>(),
                provider.GetRequiredService<IContextFactStore>(),
                TimeProvider.System
            )
        );
        services.AddSingleton<ContextFactWriter>();
        services.AddScoped<ContextReadService>();
        services.AddScoped<IContextSnapshotBuilder>(provider =>
            provider.GetRequiredService<ContextSnapshotBuilder>()
        );
        services.AddScoped<ContextSnapshotBuilder>();
        services.AddScoped<IConversationHistoryReader, ConversationHistoryReader>();
        services.AddScoped<IOwnerStatementRecorder, OwnerStatementRecorder>();
        services.AddScoped<IOwnerMemoryService, OwnerMemoryService>();
        services.AddScoped<EngagementPreferenceService>();
        services.AddScoped<Waooaw.BusinessPlatform.Services.Alerts.EngagementRecordReader>();
        services.AddScoped<EngagementContextService>();
        services.AddScoped<IndustryKnowledgeRecorder>();
        services.AddScoped<IIndustryKnowledgeRecorder>(provider =>
            provider.GetRequiredService<IndustryKnowledgeRecorder>()
        );
        services.AddSingleton<IKnowledgeWriteAudit, LoggingKnowledgeWriteAudit>();
        services.AddScoped<IndustryKnowledgeSubmissionService>();
        services.AddScoped<ISkillReadinessReader, SkillReadinessReader>();
        services.AddScoped<IPendingApprovalReader, PendingApprovalReader>();
        services.AddScoped<IMessageReferenceWriter, MessageReferenceWriter>();
        services.AddScoped<IHeldSkillsReader, HeldSkillsReader>();
        services.AddScoped<IHeldSkillCandidates, AdmittedSkillCandidates>();
        services.AddScoped<ISkillAuthorityReader, SkillAuthorityReader>();
        services.AddScoped<ProfessionalTrace.ProfessionalTurnTraceService>();
        services.AddSingleton<ReservationLifecycle.IReservationLifecycleStore>(
            _ => new ReservationLifecycle.PostgresReservationLifecycleStore(connection)
        );
        services.AddScoped<ReservationLifecycle.ReservationLifecycleService>();
        services.AddScoped<IGoalBaselineSource, OperationGoalBaselineSource>();
        services.AddScoped<ImprovementLedgerService>();
        services.AddScoped<IApplicationExecutionRecorder, LedgerApplicationExecutionRecorder>();
        services.AddScoped<ResultEventPublisher>();
        services.AddScoped<BenchmarkService>();
        services.AddScoped<IProposalGovernance, ConfiguredProposalGovernance>();
        services.AddSingleton<MemoryWorkloadAuthority>();
        services.AddSingleton(provider => new PostgresMemoryRetention(
            connection,
            provider.GetRequiredService<TimeProvider>()
        ));
        services.AddHostedService<MemoryRetentionHostedService>();
        // Corrections owed to the owner (WC231-R009): recorded as obligations, delivered through the owner alert declare path, retried until delivered. The worker
        // does nothing unless Ledger:CorrectionDelivery:Enabled is true.
        services.AddSingleton<ICorrectionObligationDirectory>(_ => new PostgresCorrectionDirectory(
            connection
        ));
        services.AddSingleton<ICorrectionNoticeSink, Alerts.ScopedCorrectionAlertSink>();
        services.AddScoped<CorrectionDisclosureService>();
        services.AddScoped<TrialPlanner.ITurnCitationRecorder, LedgerTurnCitationRecorder>();
        services.AddHostedService<Alerts.CorrectionDeliveryHostedService>();
        return services;
    }
}
