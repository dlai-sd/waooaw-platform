// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R001 to WC217-R026 (shared fakes and the rig of the publish pipeline tests)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;

namespace Waooaw.BusinessPlatform.Tests.Publication;

internal static class PublicationKit
{
    public static readonly Guid Tenant = Guid.Parse("11111111-1111-1111-1111-111111111111");
    public static readonly Guid Relationship = Guid.Parse("22222222-2222-2222-2222-222222222222");
    public static readonly Guid Item = Guid.Parse("33333333-3333-3333-3333-333333333333");
    public static readonly Guid Slot = Guid.Parse("44444444-4444-4444-4444-444444444444");
    public static readonly Guid Artifact = Guid.Parse("55555555-5555-5555-5555-555555555555");
    public static readonly Guid Connection = Guid.Parse("66666666-6666-6666-6666-666666666666");
    public static readonly Guid Decision = Guid.Parse("77777777-7777-7777-7777-777777777777");
    public const string Account = "17841400000000001";
    public static readonly string Digest = new('a', 64);
    public static readonly string AssetDigest = new('b', 64);
    public static readonly DateTimeOffset Now = new(2026, 12, 11, 9, 0, 0, TimeSpan.Zero);

    public static JsonElement ImageRendering(
        string caption = "Happy festival from the clinic.",
        string contentType = "image/jpeg"
    ) =>
        JsonSerializer.SerializeToElement(
            new
            {
                caption,
                mediaKind = "IMAGE",
                assets = new[]
                {
                    new
                    {
                        @ref = "asset-1",
                        digest = AssetDigest,
                        contentType,
                        bytes = 500_000,
                        width = 1080,
                        height = 1350,
                    },
                },
                isAiGenerated = true,
                platformId = "INSTAGRAM",
                slotDate = "2026-12-11",
            }
        );

    public static ExecutorRequest Request(
        string key = "slot-key-0001",
        string requestDigest = "request-digest-1",
        string operation = ExecutorOperations.InstagramPostContent,
        JsonElement? rendering = null,
        string family = SandboxFamilies.MetaPublish
    ) =>
        new(
            Tenant,
            Relationship,
            Guid.Empty,
            Item,
            1,
            family,
            operation,
            SandboxTargetKinds.Account,
            Account,
            Digest,
            key,
            requestDigest,
            Now.AddMinutes(10),
            rendering ?? ImageRendering()
        );

    public static PublicationContext Context => new(Slot, Artifact);
}

internal sealed class FakeApprovals : IPublicationApprovalReader
{
    public PublicationApprovalFacts Facts { get; set; } =
        new(true, 1, PublicationKit.Artifact, PublicationKit.Digest);

    public Task<PublicationApprovalFacts> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    ) => Task.FromResult(Facts);
}

/// <summary>Verifies like the guard: the 7-argument form carries the closed operation. The old 6-argument form must never be used by the pipeline.</summary>
internal sealed class FakeGuard(List<string> log) : IPublishEvidenceGuard
{
    public bool Enabled { get; set; } = true;
    public PublishGuardVerdict Verdict { get; set; } = new(true, null, PublicationKit.Decision);
    public List<string> Operations { get; } = [];

    public Task<PublishGuardVerdict> VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        long? decisionSpaceVersion,
        CancellationToken ct
    ) => Task.FromResult(new PublishGuardVerdict(false, "OLD_PATH_USED"));

    public Task<PublishGuardVerdict> VerifyAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int approvedVersionNo,
        long? decisionSpaceVersion,
        string operation,
        CancellationToken ct
    )
    {
        log.Add("guard");
        Operations.Add(operation);
        return Task.FromResult(Verdict);
    }
}

internal sealed class FakeMeta(List<string> log) : IMetaPublishConnection
{
    public string Readiness { get; set; } = MetaReadinessStates.Ready;
    public List<ExecutorClearance> Clearances { get; } = [];
    public List<string> Created { get; } = [];
    public List<string> Published { get; } = [];
    public List<string> StatusReads { get; } = [];
    public string? ConfigIssue { get; set; }
    public Dictionary<string, Queue<MetaContainerStatus>> Script { get; } = [];
    public int CreateCalls => Created.Count;
    public int PublishCalls => Published.Count;

    public Task<MetaPublishReadiness> GetReadinessAsync(
        Guid tenantId,
        string accountId,
        CancellationToken ct
    )
    {
        log.Add("connection");
        return Task.FromResult(
            new MetaPublishReadiness(
                Readiness,
                Readiness == MetaReadinessStates.Ready ? PublicationKit.Connection : null
            )
        );
    }

    public Task<string> CreateContainerAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        MetaContainerSpec spec,
        CancellationToken ct
    )
    {
        log.Add("provider.create");
        Clearances.Add(clearance);
        if (Take(ref _createFailure) is { } failure)
            return Task.FromException<string>(failure);
        Created.Add($"c{Created.Count + 1}");
        return Task.FromResult(Created[^1]);
    }

    public Task<MetaContainerStatus> GetContainerStatusAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        string containerId,
        CancellationToken ct
    )
    {
        log.Add("provider.status");
        Clearances.Add(clearance);
        StatusReads.Add(containerId);
        if (Take(ref _statusFailure) is { } failure)
            return Task.FromException<MetaContainerStatus>(failure);
        if (Script.TryGetValue(containerId, out var queue) && queue.Count > 0)
            return Task.FromResult(queue.Dequeue());
        return Task.FromResult(
            new MetaContainerStatus(
                Published.Contains(containerId)
                    ? MetaContainerStatusCodes.Published
                    : MetaContainerStatusCodes.Finished,
                null
            )
        );
    }

    public Task<string> PublishContainerAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        string containerId,
        CancellationToken ct
    )
    {
        log.Add("provider.publish");
        Clearances.Add(clearance);
        if (Take(ref _publishFailure) is { } failure)
            return Task.FromException<string>(failure);
        Published.Add(containerId);
        return Task.FromResult($"m{Published.Count}");
    }

    public Task<MetaPublishedMedia> ReadMediaAsync(
        ExecutorClearance clearance,
        Guid tenantId,
        Guid connectionId,
        string mediaId,
        CancellationToken ct
    )
    {
        log.Add("provider.media");
        Clearances.Add(clearance);
        return Task.FromResult(
            new MetaPublishedMedia(
                mediaId,
                "https://www.instagram.com/p/abc/",
                PublicationKit.Now,
                ConfigIssue
            )
        );
    }

    private Exception? _createFailure;
    private Exception? _statusFailure;
    private Exception? _publishFailure;

    // A one-shot failure is read once and cleared.
    private static Exception? Take(ref Exception? slot)
    {
        var value = slot;
        slot = null;
        return value;
    }

    public void FailCreateOnce(Exception failure) => _createFailure = failure;

    public void FailStatusOnce(Exception failure) => _statusFailure = failure;

    public void FailPublishOnce(Exception failure) => _publishFailure = failure;
}

internal sealed class FakeMedia : IMediaDeliveryUrlService
{
    public List<string> Settled { get; } = [];
    public int Issued { get; private set; }

    public Task<IssuedMediaUrl> IssueAsync(
        ExecutorRequest request,
        RenderingAsset asset,
        CancellationToken ct
    )
    {
        Issued++;
        return Task.FromResult(
            new IssuedMediaUrl(
                $"https://media.test/{Issued}",
                PublicationKit.Now.AddHours(24),
                asset.Digest
            )
        );
    }

    public ResolvedMediaAsset? Resolve(string token) => null;

    public void Settle(Guid tenantId, string idempotencyKey) => Settled.Add(idempotencyKey);
}

internal sealed class FakeStop(List<string> log) : IPublicationStopReader
{
    public PublicationStopState State { get; set; } = PublicationStopState.Clear;
    public bool Throws { get; set; }

    public Task<PublicationStopState> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        CancellationToken ct
    )
    {
        log.Add("stop");
        return Throws
            ? Task.FromException<PublicationStopState>(new InvalidOperationException("unreadable"))
            : Task.FromResult(State);
    }
}

internal sealed class FakeAuthority(List<string> log) : IPublishAuthorityReader
{
    public bool Granted { get; set; } = true;
    public int Reads { get; private set; }

    public Task<bool> IsGrantedAsync(Guid tenantId, Guid relationshipId, CancellationToken ct)
    {
        Reads++;
        log.Add("authority");
        return Task.FromResult(Granted);
    }
}

internal sealed class FakeScope(List<string> log) : IScopeTargetReader
{
    public PreflightResult Result { get; set; } = PreflightResult.Pass;

    public Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
    {
        log.Add("scope");
        return Task.FromResult(Result);
    }
}

internal sealed class FakePolicy(List<string> log) : IPublicationPolicyPort
{
    public PreflightResult Result { get; set; } = PreflightResult.Pass;
    public int Calls { get; private set; }

    public Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
    {
        Calls++;
        log.Add("policy");
        return Task.FromResult(Result);
    }
}

internal sealed class FakeCost(List<string> log) : ICostReservationPort
{
    public Task<PreflightResult> CheckAsync(ExecutorRequest request, CancellationToken ct)
    {
        log.Add("cost");
        return Task.FromResult(PreflightResult.Pass);
    }
}

internal sealed class FakeSettler : IPublicationItemSettler
{
    public List<PublicationSettlement> Settlements { get; } = [];

    public Task SettleAsync(PublicationSettlement settlement, CancellationToken ct)
    {
        Settlements.Add(settlement);
        return Task.CompletedTask;
    }
}

internal sealed class RecordingTimeline : IPublicationTimeline
{
    public List<PublicationTimelineEntry> Entries { get; } = [];

    public Task RecordAsync(PublicationTimelineEntry entry, CancellationToken ct)
    {
        Entries.Add(entry);
        return Task.CompletedTask;
    }
}

internal sealed class FakeMetaSandbox : IMetaSandboxSettings
{
    public bool SandboxOnly { get; set; } = true;
    public string[] AccountIds { get; set; } = [PublicationKit.Account];
    public bool Throws { get; set; }

    public Task<MetaSandboxSettings> ReadAsync(CancellationToken ct) =>
        Throws
            ? Task.FromException<MetaSandboxSettings>(new InvalidOperationException("unreadable"))
            : Task.FromResult(new MetaSandboxSettings(SandboxOnly, AccountIds));
}

internal sealed class LoggingSandbox(ISandboxGuard inner, List<string> log) : ISandboxGuard
{
    public Task<SandboxVerdict> CheckAsync(
        string family,
        string targetKind,
        string targetRef,
        CancellationToken ct
    )
    {
        log.Add("sandbox");
        return inner.CheckAsync(family, targetKind, targetRef, ct);
    }
}

/// <summary>The whole pipeline over fakes: the real chain, the real intent store (in memory), the real service and the real reconciler.</summary>
internal sealed class PublicationRig
{
    public List<string> Log { get; } = [];
    public FixedClock Clock { get; } = new(PublicationKit.Now);
    public IPublicationIntentStore Store { get; }
    public FakeApprovals Approvals { get; } = new();
    public FakeGuard Guard { get; }
    public FakePolicy Policy { get; }
    public FakeCost Cost { get; }
    public FakeMeta Meta { get; }
    public FakeMetaSandbox SandboxSettings { get; } = new();
    public FakeScope Scope { get; }
    public FakeAuthority Authority { get; }
    public FakeStop Stop { get; }
    public FakeMedia Media { get; } = new();
    public FakeSettler Settler { get; } = new();
    public RecordingTimeline Timeline { get; } = new();
    public PreflightChain Chain { get; }
    public PublicationReconciler Reconciler { get; }
    public PublicationService Service { get; }
    public PublicationTiming Timing { get; } =
        PublicationTiming.Default with
        {
            Delay = (_, _) => Task.CompletedTask,
        };

    public PublicationRig(
        bool enabled = true,
        ICapabilityRuleSource? rules = null,
        IPublicationIntentStore? store = null
    )
    {
        Store = store ?? new InMemoryPublicationIntentStore(Clock);
        Guard = new FakeGuard(Log);
        Policy = new FakePolicy(Log);
        Cost = new FakeCost(Log);
        Meta = new FakeMeta(Log);
        Scope = new FakeScope(Log);
        Authority = new FakeAuthority(Log);
        Stop = new FakeStop(Log);
        var sandbox = new LoggingSandbox(
            new SandboxGuard(SandboxSettings, new NoAllowLists(), new ClosedSandboxLift()),
            Log
        );
        var families = new FamilyPreflights([new MetaPublishFamilyPreflight(Meta, sandbox, Scope)]);
        Chain = new PreflightChain([
            new ApprovalEvidenceCheck(Approvals, Guard),
            new PolicyVerdictCheck(Policy),
            new CostReservationCheck(Cost),
            new ConnectionReadinessCheck(families),
            new TargetAndAuthorityCheck(families, Authority),
            new StopCheck(Stop),
            new IdempotencyCheck(Store),
        ]);
        Reconciler = new PublicationReconciler(
            Store,
            Meta,
            Stop,
            Settler,
            Timeline,
            Media,
            Clock,
            Timing
        );
        Service = new PublicationService(
            Store,
            Chain,
            Meta,
            Media,
            rules ?? new SeedCapabilityRuleSource(),
            Approvals,
            Reconciler,
            Timeline,
            new PublicationOptions(enabled),
            Clock,
            Timing
        );
    }

    public Task<PublicationOutcome> PublishAsync(ExecutorRequest? request = null) =>
        Service.PublishAsync(
            request ?? PublicationKit.Request(),
            PublicationKit.Context,
            CancellationToken.None
        );

    public async Task<PublicationIntent> IntentAsync(string key = "slot-key-0001") =>
        (await Store.FindAsync(PublicationKit.Tenant, key, CancellationToken.None))!;
}

internal sealed class NoAllowLists : ISandboxAllowLists
{
    public IReadOnlyList<string>? For(string family) => [];
}

/// <summary>A clock the publication tests move by hand; declared here so it wins over the other test clocks by namespace.</summary>
internal sealed class FixedClock(DateTimeOffset now) : TimeProvider
{
    public DateTimeOffset Value { get; set; } = now;

    public override DateTimeOffset GetUtcNow() => Value;
}
