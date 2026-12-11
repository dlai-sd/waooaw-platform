// Implements: architecture/reference/components/dma-executors-pack.md §5.11 (shared test support for WC218-R037 to WC218-R055)
// Constitutional basis: C-023, C-043, C-056, C-059, C-063

using Waooaw.BusinessPlatform.Services.Ads;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Ads;

internal sealed class AdsClock(DateTimeOffset now) : TimeProvider
{
    private DateTimeOffset _now = now;

    public override DateTimeOffset GetUtcNow() => _now;

    public void Advance(TimeSpan by) => _now += by;
}

internal sealed class FakeAdsClient(List<string> log) : IMetaAdsClient
{
    private int _next;

    public string Mode { get; set; } = "TEST";
    public AdAccountReadiness Readiness { get; set; } = new(true, true, true, 5000, true, true);
    public BoostEligibility Eligibility { get; set; } = new(true, null);
    public Exception? CreateFails { get; set; }
    public bool CreateLandsBeforeFailing { get; set; }
    public Exception? ActivateFails { get; set; }
    public Exception? PauseFails { get; set; }
    public Exception? UpdateFails { get; set; }
    public bool ReadsFail { get; set; }
    public string CreateReturnsState { get; set; } = AdsProviderStates.Paused;
    public long? UpdateReturnsCap { get; set; }
    public Action<AdsPauseAuthority>? OnPause { get; set; }
    public List<string> Calls { get; } = [];
    public List<ExecutorClearance> Clearances { get; } = [];
    public List<AdsPauseAuthority> PauseAuthorities { get; } = [];
    public List<AdsCreateCall> CreateCalls { get; } = [];
    public Dictionary<string, AdsProviderCampaign> Campaigns { get; } = [];
    public Dictionary<string, string> ByRequest { get; } = [];

    public int Creates => Calls.Count(call => call == "create");

    public int Pauses => Calls.Count(call => call == "pause");

    public void SetSpend(string providerRef, long spent, long enquiries = 0) =>
        Campaigns[providerRef] = Campaigns[providerRef] with
        {
            SpentMinor = spent,
            Enquiries = enquiries,
        };

    public void SetState(string providerRef, string state) =>
        Campaigns[providerRef] = Campaigns[providerRef] with { ProviderState = state };

    private void Record(string call)
    {
        Calls.Add(call);
        lock (log)
            log.Add($"client:{call}");
    }

    public Task<AdAccountReadiness> GetAccountReadinessAsync(
        Guid tenantId,
        Guid relationshipId,
        string adAccountRef,
        CancellationToken ct
    )
    {
        Record("readiness");
        return ReadsFail
            ? Task.FromException<AdAccountReadiness>(new InvalidOperationException("down"))
            : Task.FromResult(Readiness);
    }

    public Task<BoostEligibility> ReadEligibilityAsync(
        string adAccountRef,
        string objectKind,
        string objectRef,
        CancellationToken ct
    )
    {
        Record("eligibility");
        return ReadsFail
            ? Task.FromException<BoostEligibility>(new InvalidOperationException("down"))
            : Task.FromResult(Eligibility);
    }

    public Task<AdsProviderCampaign> CreateBoostAsync(
        ExecutorClearance clearance,
        AdsCreateCall call,
        CancellationToken ct
    )
    {
        Record("create");
        Clearances.Add(clearance);
        CreateCalls.Add(call);
        var providerRef = $"camp_{++_next}";
        if (CreateFails is null || CreateLandsBeforeFailing)
        {
            Campaigns[providerRef] = new AdsProviderCampaign(
                providerRef,
                CreateReturnsState,
                0,
                0,
                call.Terms.TotalCapMinor
            );
            ByRequest[call.RequestRef] = providerRef;
        }
        return CreateFails is { } failure
            ? Task.FromException<AdsProviderCampaign>(failure)
            : Task.FromResult(Campaigns[providerRef]);
    }

    public Task<AdsProviderCampaign> ActivateBoostAsync(
        ExecutorClearance clearance,
        AdsCampaignCall call,
        CancellationToken ct
    )
    {
        Record("activate");
        Clearances.Add(clearance);
        if (ActivateFails is { } failure)
            return Task.FromException<AdsProviderCampaign>(failure);
        SetState(call.ProviderCampaignRef, AdsProviderStates.Active);
        return Task.FromResult(Campaigns[call.ProviderCampaignRef]);
    }

    public Task<AdsProviderCampaign> UpdateBudgetAsync(
        ExecutorClearance clearance,
        AdsBudgetCall call,
        CancellationToken ct
    )
    {
        Record("update");
        Clearances.Add(clearance);
        if (UpdateFails is { } failure)
            return Task.FromException<AdsProviderCampaign>(failure);
        Campaigns[call.ProviderCampaignRef] = Campaigns[call.ProviderCampaignRef] with
        {
            TotalCapMinor = UpdateReturnsCap ?? call.Terms.TotalCapMinor,
        };
        return Task.FromResult(Campaigns[call.ProviderCampaignRef]);
    }

    public Task<AdsProviderCampaign> PauseBoostAsync(
        AdsPauseAuthority authority,
        AdsCampaignCall call,
        CancellationToken ct
    )
    {
        Record("pause");
        PauseAuthorities.Add(authority);
        OnPause?.Invoke(authority);
        if (PauseFails is { } failure)
            return Task.FromException<AdsProviderCampaign>(failure);
        SetState(call.ProviderCampaignRef, AdsProviderStates.Paused);
        return Task.FromResult(Campaigns[call.ProviderCampaignRef]);
    }

    public Task<AdsProviderCampaign?> GetCampaignAsync(
        string adAccountRef,
        string providerCampaignRef,
        CancellationToken ct
    )
    {
        Record("get");
        return ReadsFail
            ? Task.FromException<AdsProviderCampaign?>(new InvalidOperationException("down"))
            : Task.FromResult(Campaigns.GetValueOrDefault(providerCampaignRef));
    }

    public Task<AdsProviderCampaign?> FindCampaignByRequestAsync(
        string adAccountRef,
        string requestRef,
        CancellationToken ct
    )
    {
        Record("find");
        return Task.FromResult(
            ByRequest.TryGetValue(requestRef, out var providerRef) ? Campaigns[providerRef] : null
        );
    }
}

internal sealed class FakeBoostApprovals : IBoostApprovalReader
{
    public BoostApproval? Approval { get; set; }
    public Dictionary<int, BoostApproval> ByVersion { get; } = [];
    public bool Throws { get; set; }

    public Task<BoostApproval?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    ) =>
        Throws
            ? Task.FromException<BoostApproval?>(new InvalidOperationException("down"))
            : Task.FromResult(ByVersion.GetValueOrDefault(itemVersion) ?? Approval);
}

internal sealed class FakeBindings : IAdAccountBindingReader
{
    public AdAccountBinding? Binding { get; set; } =
        new(AdsKit.Account, AdsAccountModels.WaooawManaged);
    public bool Throws { get; set; }

    public Task<AdAccountBinding?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) =>
        Throws
            ? Task.FromException<AdAccountBinding?>(new InvalidOperationException("down"))
            : Task.FromResult(Binding);
}

internal sealed class FakeEntitlements : IAdAccountEntitlements
{
    public long? Cap { get; set; } = 5000;

    public Task<long?> SpendCapMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult(Cap);
}

internal sealed class FakeGrants : IAdGrantBalance
{
    public long Remaining { get; set; } = 10_000;
    public bool DrawFails { get; set; }
    public List<(Guid DrawId, long Amount)> Draws { get; } = [];

    public Task<long> RemainingMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset asOf,
        CancellationToken ct
    ) => Task.FromResult(Remaining);

    public Task<long> DrawMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid drawId,
        long amountMinor,
        string campaignRef,
        Guid? evidenceId,
        DateTimeOffset asOf,
        CancellationToken ct
    )
    {
        if (DrawFails)
            return Task.FromException<long>(new InvalidOperationException("grant_exhausted"));
        Draws.Add((drawId, amountMinor));
        Remaining -= amountMinor;
        return Task.FromResult(amountMinor);
    }
}

internal sealed class FakeCeiling : IAdMonthlyCeilingReader
{
    public long? Ceiling { get; set; } = 10_000;

    public Task<long?> CeilingMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        DateTimeOffset asOf,
        CancellationToken ct
    ) => Task.FromResult(Ceiling);
}

internal sealed class FakeUnits : IAdThreadCatalogUnits
{
    public bool Registered { get; set; } = true;

    public Task<bool> IsRegisteredAsync(string unit, CancellationToken ct) =>
        Task.FromResult(Registered && unit == AdsUnits.IncludedSpend);
}

internal sealed class FakeLedgerReader : IAdSpendLedgerReader
{
    public Func<Guid, long>? Recorded { get; set; }
    public bool Throws { get; set; }

    public Task<long> RecordedSpendMinorAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid campaignId,
        CancellationToken ct
    ) =>
        Throws
            ? Task.FromException<long>(new InvalidOperationException("down"))
            : Task.FromResult(Recorded?.Invoke(campaignId) ?? 0);
}

internal sealed class FakeAdsAlerts : IAdsAlerts
{
    public List<AdsAlert> Sent { get; } = [];

    public Task AlertAsync(AdsAlert alert, CancellationToken ct)
    {
        Sent.Add(alert);
        return Task.CompletedTask;
    }

    public bool Has(string audience, string code) =>
        Sent.Any(alert => alert.Audience == audience && alert.Code == code);
}

internal sealed class FakeCe : ICeAvailability
{
    public bool Available { get; set; } = true;

    public Task<bool> IsAvailableAsync(CancellationToken ct) => Task.FromResult(Available);
}

internal sealed class FakeEvidence : ISpendHaltEvidence
{
    public List<(SafeDirectionRow Row, TimeSpan Delay)> Submitted { get; } = [];
    public HashSet<Guid> Fails { get; } = [];

    public Task SubmitAsync(SafeDirectionRow row, TimeSpan delay, CancellationToken ct)
    {
        if (Fails.Contains(row.JournalId))
            return Task.FromException(new InvalidOperationException("ce_down"));
        Submitted.Add((row, delay));
        return Task.CompletedTask;
    }
}

internal sealed class FakeSends : IQueuedSendCanceller
{
    public int Cancels { get; private set; }

    public Task<int> CancelAsync(Guid tenantId, Guid relationshipId, CancellationToken ct)
    {
        Cancels++;
        return Task.FromResult(1);
    }
}

internal sealed class AdsAllowLists(params string[] accounts) : ISandboxAllowLists
{
    public IReadOnlyList<string>? For(string family) =>
        family == SandboxFamilies.Ads ? accounts : [];
}

internal static class AdsKit
{
    public const string Account = "act_1001";
    public const string Key = "ads-create-1";

    public static BoostTerms Terms(
        string account = Account,
        string objectRef = "ig_media_1",
        string creative = "creative-digest-1",
        string targeting = "targeting-digest-1",
        long cap = 1000,
        long daily = 100,
        int days = 10,
        string domain = "general",
        int minAge = 18,
        long? threshold = null,
        string funding = AdsFunding.AdSpend,
        string special = BoostTerms.NoSpecialCategory,
        DateTimeOffset? starts = null
    )
    {
        var start = starts ?? PublicationKit.Now.AddHours(1);
        return new BoostTerms(
            account,
            BoostTerms.InstagramMedia,
            objectRef,
            creative,
            targeting,
            minAge,
            domain,
            "INR",
            cap,
            daily,
            start,
            start.AddDays(days),
            threshold,
            funding,
            special
        );
    }

    public static BoostApproval Approval(
        BoostTerms terms,
        Guid? predecessor = null,
        bool standingRule = false,
        bool systemActor = false,
        bool ownerActs = true,
        TimeSpan? validFor = null
    ) =>
        new(
            PublicationKit.Digest,
            terms,
            predecessor,
            PublicationKit.Now + (validFor ?? TimeSpan.FromHours(24)),
            ownerActs,
            standingRule,
            systemActor
        );

    public static ExecutorRequest Request(
        string operation,
        BoostTerms? terms,
        string key = Key,
        Guid? campaignId = null,
        string? reason = null,
        int version = 1,
        string? target = null,
        string family = SandboxFamilies.Ads,
        string? digest = null
    ) =>
        new(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            Guid.Empty,
            PublicationKit.Item,
            version,
            family,
            operation,
            SandboxTargetKinds.AdAccount,
            target ?? terms?.AdAccountRef ?? Account,
            PublicationKit.Digest,
            key,
            digest ?? $"digest-{operation}-{key}",
            PublicationKit.Now.AddMinutes(10),
            AdsRendering.Render(terms, campaignId, reason)
        );
}

/// <summary>The whole advertising executor over fakes: the real chain with the real family part, the real reservation, executor, monitor, reconciler and safe-direction path.</summary>
internal sealed class AdsRig
{
    public List<string> Log { get; } = [];
    public AdsClock Clock { get; } = new(PublicationKit.Now);
    public InMemoryPublicationIntentStore Intents { get; }
    public InMemoryBoostCampaignStore Campaigns { get; } = new();
    public InMemorySafeDirectionJournal Journal { get; } = new();
    public FakeAdsClient Client { get; }
    public FakeBoostApprovals Boost { get; } = new();
    public FakeBindings Bindings { get; } = new();
    public FakeEntitlements Entitlements { get; } = new();
    public FakeGrants Grants { get; } = new();
    public FakeCeiling Ceiling { get; } = new();
    public FakeUnits Units { get; } = new();
    public FakeLedgerReader Ledger { get; } = new();
    public FakeAdsAlerts Alerts { get; } = new();
    public FakeCe Ce { get; } = new();
    public FakeEvidence Evidence { get; } = new();
    public FakeSends Sends { get; } = new();
    public FakeApprovals Approvals { get; } = new();
    public FakeGuard Guard { get; }
    public FakePolicy Policy { get; }
    public FakeStop Stop { get; }
    public FakeAuthority Authority { get; }
    public AdsOptions Options { get; }
    public AdSpendReservations Reservations { get; }
    public PreflightChain Chain { get; }
    public SafeDirectionPause Safe { get; }
    public BoostExecutor Executor { get; }
    public SpendMonitor Monitor { get; }
    public AdsReconciler Reconciler { get; }

    public AdsRig(AdsOptions? options = null)
    {
        Options =
            options
            ?? new AdsOptions(
                true,
                "development",
                "TEST",
                false,
                false,
                0,
                TimeSpan.FromMinutes(5),
                TimeSpan.FromMinutes(1)
            );
        Intents = new InMemoryPublicationIntentStore(Clock);
        Client = new FakeAdsClient(Log);
        Guard = new FakeGuard(Log);
        Policy = new FakePolicy(Log);
        Stop = new FakeStop(Log);
        Authority = new FakeAuthority(Log);
        Boost.Approval = AdsKit.Approval(AdsKit.Terms());
        Reservations = new AdSpendReservations(Campaigns, Grants, Ceiling, Units, Clock);
        var sandbox = new LoggingSandbox(
            new SandboxGuard(
                new FakeMetaSandbox(),
                new AdsAllowLists(AdsKit.Account),
                new ClosedSandboxLift()
            ),
            Log
        );
        var families = new FamilyPreflights([
            new AdsFamilyPreflight(
                sandbox,
                Bindings,
                Entitlements,
                Boost,
                Client,
                Campaigns,
                Options
            ),
        ]);
        Chain = new PreflightChain([
            new ApprovalEvidenceCheck(Approvals, Guard),
            new PolicyVerdictCheck(Policy),
            new CostReservationCheck(
                new AdsCostReservationPort(new FakeCost(Log), Reservations, Boost)
            ),
            new ConnectionReadinessCheck(families),
            new TargetAndAuthorityCheck(families, Authority),
            new StopCheck(Stop),
            new IdempotencyCheck(Intents),
        ]);
        Safe = new SafeDirectionPause(
            Options,
            Journal,
            Campaigns,
            Client,
            Stop,
            Ce,
            Evidence,
            Sends,
            Alerts,
            Clock
        );
        Executor = new BoostExecutor(
            Chain,
            Intents,
            Campaigns,
            Client,
            Boost,
            new SeedAdsRuleSetSource(),
            Reservations,
            Safe,
            Alerts,
            Options,
            Clock
        );
        Monitor = new SpendMonitor(
            Campaigns,
            Client,
            Grants,
            Ledger,
            Stop,
            Boost,
            Bindings,
            Executor,
            Safe,
            Ce,
            Alerts,
            Options,
            Clock
        );
        Reconciler = new AdsReconciler(Intents, Campaigns, Client, Alerts, Clock);
    }

    public Task<AdsExecutorResult> CreateAsync(BoostTerms? terms = null, string key = AdsKit.Key) =>
        Executor.CreateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostCreate, terms ?? AdsKit.Terms(), key),
            default
        );

    public Task<AdsExecutorResult> ActivateAsync(Guid campaignId, string key = "ads-activate-1") =>
        Executor.ActivateBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostActivate, null, key, campaignId),
            default
        );

    public Task<AdsExecutorResult> PauseAsync(
        Guid campaignId,
        string reason = AdsPauseReasons.Owner,
        string key = "ads-pause-1"
    ) =>
        Executor.PauseBoostAsync(
            AdsKit.Request(ExecutorOperations.AdsBoostPause, null, key, campaignId, reason),
            default
        );

    /// <summary>Creates a paused boost and activates it; returns its campaign id.</summary>
    public async Task<Guid> RunningAsync(BoostTerms? terms = null)
    {
        var created = await CreateAsync(terms);
        Assert.True(created.Succeeded, created.Receipt.Code);
        var activated = await ActivateAsync(created.CampaignId!.Value);
        Assert.True(activated.Succeeded, activated.Receipt.Code);
        return created.CampaignId!.Value;
    }

    public async Task<BoostCampaign> CampaignAsync(Guid id) =>
        (
            await Campaigns.GetAsync(
                PublicationKit.Tenant,
                PublicationKit.Relationship,
                id,
                default
            )
        )!;
}
