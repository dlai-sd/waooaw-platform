// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R027 to WC217-R045 (test doubles for the Google family)
// Constitutional basis: C-023, C-059, C-063

using System.Text.Json;
using System.Web;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Google;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Tests.GoogleFamily;

internal sealed class GoogleTestClock(DateTimeOffset start) : TimeProvider
{
    public DateTimeOffset Now { get; private set; } = start;

    public override DateTimeOffset GetUtcNow() => Now;

    public void Advance(TimeSpan by) => Now += by;
}

internal sealed class GoogleTestVault : ISecretVault
{
    private int _version;

    public Dictionary<string, string> Secrets { get; } = [];
    public List<string> Written { get; } = [];

    public Task<string> SetSecretAsync(string secretName, string value, CancellationToken ct)
    {
        Secrets[secretName] = value;
        Written.Add(secretName);
        return Task.FromResult($"version{++_version:D8}");
    }

    public Task<string?> GetSecretAsync(string secretName, string? version, CancellationToken ct) =>
        Task.FromResult(Secrets.GetValueOrDefault(secretName));

    public Task DeleteSecretAsync(string secretName, CancellationToken ct)
    {
        Secrets.Remove(secretName);
        return Task.CompletedTask;
    }
}

internal sealed class GoogleTestResolver : IProviderCredentialResolver
{
    public Task<ResolvedProviderCredential?> ResolveAsync(
        string providerName,
        CancellationToken ct
    ) =>
        Task.FromResult<ResolvedProviderCredential?>(
            providerName == "google" ? new("google", "provider-google", "v1", "oauth") : null
        );
}

internal sealed class GoogleTestOAuth : IGoogleOAuthClient
{
    public const string RefreshToken = "refresh-token-sentinel-0123456789";

    public int ExchangeCalls { get; private set; }
    public int VerifyCalls { get; private set; }
    public GoogleOAuthFailure? VerifyFailure { get; set; }
    public IReadOnlyList<string> GrantedScopes { get; set; } =
    [GoogleScopeGroups.ScopeFor(GoogleScopeGroups.BusinessProfile)];
    public string? RefreshTokenToReturn { get; set; } = RefreshToken;

    public Task<GoogleGrant> ExchangeCodeAsync(
        string clientId,
        string clientSecret,
        string redirectUri,
        string code,
        CancellationToken ct
    )
    {
        ExchangeCalls++;
        return Task.FromResult(
            new GoogleGrant(RefreshTokenToReturn, GrantedScopes, "acct-1", "Rupali Bridal")
        );
    }

    public Task VerifyRefreshAsync(
        string clientId,
        string clientSecret,
        string refreshToken,
        CancellationToken ct
    )
    {
        VerifyCalls++;
        return VerifyFailure is { } failure
            ? throw new GoogleOAuthException(failure)
            : Task.CompletedTask;
    }

    public Task RevokeAsync(string refreshToken, CancellationToken ct) => Task.CompletedTask;
}

internal sealed class CapturingLogger<T> : ILogger<T>
{
    public List<string> Messages { get; } = [];

    public IDisposable? BeginScope<TState>(TState state)
        where TState : notnull => null;

    public bool IsEnabled(LogLevel logLevel) => true;

    public void Log<TState>(
        LogLevel logLevel,
        EventId eventId,
        TState state,
        Exception? exception,
        Func<TState, Exception?, string> formatter
    ) => Messages.Add(formatter(state, exception) + exception);
}

internal sealed class GoogleConnectionHarness
{
    public GoogleTestClock Clock { get; } =
        new(new DateTimeOffset(2026, 12, 11, 4, 0, 0, TimeSpan.Zero));
    public GoogleTestVault Vault { get; } = new();
    public GoogleTestOAuth OAuth { get; } = new();
    public InMemoryGoogleConnectionStore Store { get; } = new();
    public CapturingLogger<GoogleConnectionService> Log { get; } = new();
    public Guid Tenant { get; } = Guid.NewGuid();
    public Guid Actor { get; } = Guid.NewGuid();

    public GoogleConnectionService Build(
        bool custodyDecided = true,
        string businessProfileReview = GoogleReviewStatuses.NotSubmitted,
        string apiAccess = GoogleApiAccess.Approved
    )
    {
        Vault.Secrets["provider-google"] =
            "{\"clientId\":\"client-1\",\"clientSecret\":\"client-secret-1\"}";
        var options = new GoogleOptions(
            custodyDecided,
            "https://waooaw.example/callback/google",
            GoogleScopeGroups.All.ToDictionary(
                group => group,
                group =>
                    group == GoogleScopeGroups.BusinessProfile
                        ? businessProfileReview
                        : GoogleReviewStatuses.NotSubmitted
            ),
            apiAccess,
            true,
            true,
            6,
            TimeSpan.FromMinutes(30),
            TimeSpan.FromSeconds(30)
        );
        return new GoogleConnectionService(
            Store,
            Vault,
            new GoogleTestResolver(),
            OAuth,
            options,
            Clock,
            Log
        );
    }

    /// <summary>Runs the owner's two steps: start on Google's own screen, then the callback with the state it returned.</summary>
    public async Task<GoogleConnectionFacts> ConnectAsync(
        GoogleConnectionService service,
        string group = GoogleScopeGroups.BusinessProfile
    )
    {
        var start = await service.StartAsync(Tenant, Actor, group, default);
        var state = HttpUtility.ParseQueryString(new Uri(start.AuthorizationUrl).Query)["state"]!;
        return await service.CompleteAsync(
            Tenant,
            Actor,
            new ProviderConnectionCallbackRequest("auth-code-1", state),
            default
        );
    }
}

internal sealed class FakeIntentStore : IPublicationIntentStore
{
    private readonly Dictionary<(Guid, string), PublicationIntent> _rows = [];

    public IReadOnlyCollection<PublicationIntent> All => _rows.Values;

    /// <summary>Simulates a stop handler moving the only intent to another state while a call is in flight.</summary>
    public void ForceState(string state)
    {
        var (key, intent) = _rows.Single();
        _rows[key] = intent with { State = state };
    }

    public Task<(PublicationIntent Intent, bool Created)> BeginAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        string idempotencyKey,
        string requestDigest,
        CancellationToken ct
    )
    {
        if (_rows.TryGetValue((tenantId, idempotencyKey), out var existing))
            return existing.RequestDigest == requestDigest
                ? Task.FromResult((existing, false))
                : throw new IdempotencyConflictException();
        var now = DateTimeOffset.UnixEpoch;
        var intent = new PublicationIntent(
            Guid.NewGuid(),
            tenantId,
            relationshipId,
            family,
            operation,
            idempotencyKey,
            requestDigest,
            PublicationStates.Requested,
            null,
            null,
            null,
            null,
            null,
            now,
            now
        );
        _rows[(tenantId, idempotencyKey)] = intent;
        return Task.FromResult((intent, true));
    }

    public Task SaveAsync(PublicationIntent intent, CancellationToken ct)
    {
        _rows[(intent.TenantId, intent.IdempotencyKey)] = intent;
        return Task.CompletedTask;
    }

    public Task<PublicationIntent?> FindAsync(
        Guid tenantId,
        string idempotencyKey,
        CancellationToken ct
    ) => Task.FromResult(_rows.GetValueOrDefault((tenantId, idempotencyKey)));

    public Task<IReadOnlyList<PublicationIntent>> ListReconcilingAsync(
        string family,
        CancellationToken ct
    ) =>
        Task.FromResult<IReadOnlyList<PublicationIntent>>([
            .. _rows.Values.Where(i =>
                i.Family == family && i.State == PublicationStates.Reconciling
            ),
        ]);
}

internal sealed class FakeGuard(List<string> events) : ISandboxGuard
{
    public HashSet<string> Allowed { get; } = ["locations/1"];
    public bool Throws { get; set; }
    public List<(string Family, string Kind, string Ref)> Calls { get; } = [];

    public Task<SandboxVerdict> CheckAsync(
        string family,
        string targetKind,
        string targetRef,
        CancellationToken ct
    )
    {
        events.Add("guard");
        Calls.Add((family, targetKind, targetRef));
        if (Throws)
            throw new InvalidOperationException("setting unreadable");
        return Task.FromResult(
            Allowed.Contains(targetRef)
                ? new SandboxVerdict(true, null)
                : new SandboxVerdict(false, PublicationCodes.SandboxOnly)
        );
    }
}

internal sealed class FakeProfileConnection : IGoogleProfileConnection
{
    public GoogleConnectionFacts? Facts { get; set; } = GbpTestData.ReadyFacts();
    public int RepairCalls { get; private set; }

    public Task<GoogleConnectionFacts?> GetFactsAsync(Guid tenantId, CancellationToken ct) =>
        Task.FromResult(Facts);

    public Task MarkNeedsRepairAsync(Guid tenantId, Guid connectionId, CancellationToken ct)
    {
        RepairCalls++;
        return Task.CompletedTask;
    }
}

internal sealed class FakeActs : IGbpOwnerActs
{
    public GbpOwnerActs Acts { get; set; } =
        new(
            true,
            true,
            new HashSet<string>
            {
                ExecutorOperations.GbpPostCreate,
                ExecutorOperations.GbpProfileUpdate,
                ExecutorOperations.GbpReviewReply,
            }
        );

    public Task<GbpOwnerActs> ReadAsync(ExecutorRequest request, CancellationToken ct) =>
        Task.FromResult(Acts);
}

internal sealed class FakeNotifier : IGbpOwnerNotifier
{
    public int Slipped { get; private set; }
    public int Replied { get; private set; }
    public int Repair { get; private set; }
    public List<GbpBeforeValueNotice> BeforeValueNotices { get; } = [];

    public Task NotifyRateSlippedAsync(Guid tenantId, Guid itemId, CancellationToken ct)
    {
        Slipped++;
        return Task.CompletedTask;
    }

    public Task NotifyBeforeValueChangedAsync(GbpBeforeValueNotice notice, CancellationToken ct)
    {
        BeforeValueNotices.Add(notice);
        return Task.CompletedTask;
    }

    public Task NotifyReviewAlreadyRepliedAsync(Guid tenantId, Guid itemId, CancellationToken ct)
    {
        Replied++;
        return Task.CompletedTask;
    }

    public Task NotifyNeedsRepairAsync(Guid tenantId, Guid itemId, CancellationToken ct)
    {
        Repair++;
        return Task.CompletedTask;
    }
}

internal sealed class FakeDelay : IGbpDelay
{
    public List<TimeSpan> Waits { get; } = [];

    public Task WaitAsync(TimeSpan delay, CancellationToken ct)
    {
        Waits.Add(delay);
        return Task.CompletedTask;
    }
}

/// <summary>Stands in for the seven-check chain: an optional forced refusal, then the Google family's checks 4 and 5 in order.</summary>
internal sealed class FakeChain(IFamilyPreflight family, List<string> events) : IExecutorPreflight
{
    public string? ForcedCode { get; set; }
    public int Runs { get; private set; }

    public async Task<PreflightResult> RunAsync(ExecutorRequest request, CancellationToken ct)
    {
        Runs++;
        events.Add("preflight");
        if (ForcedCode is not null)
            return PreflightResult.Refuse(ForcedCode);
        var four = await family.CheckConnectionAsync(request, ct);
        return !four.Passed ? four : await family.CheckTargetAsync(request, ct);
    }
}

internal sealed class FakeGoogleClient(List<string> events) : IGoogleBusinessClient
{
    public const string LiveSentinel = "SENTINEL-LIVE-VALUE-FROM-GOOGLE";
    public const string ReviewSentinel = "SENTINEL-REVIEW-TEXT-FROM-GOOGLE";

    private int _sequence;

    public List<string> Writes { get; } = [];
    public List<string> Reads { get; } = [];
    public Queue<GoogleClientFailure> WriteFailures { get; } = [];
    public bool ApplyDespiteFailure { get; set; }
    public bool ForbidWrites { get; set; }
    public bool ReadbackFails { get; set; }
    public Action? OnWrite { get; set; }
    public Dictionary<string, string> Posts { get; } = [];
    public string LiveFieldValue { get; set; } = "[\"mon-fri 9-5\"]";
    public Dictionary<string, (bool HasReply, string? ReplyDigest)> Reviews { get; } =
        new() { ["reviews/1"] = (false, null) };

    private void Write(string name, Action apply)
    {
        if (ForbidWrites)
            throw new InvalidOperationException("a write was attempted");
        events.Add("client");
        Writes.Add(name);
        OnWrite?.Invoke();
        if (WriteFailures.Count > 0)
        {
            var failure = WriteFailures.Dequeue();
            if (ApplyDespiteFailure)
                apply();
            throw new GoogleClientException(failure);
        }
        apply();
    }

    public Task<GbpWriteReceipt> CreatePostAsync(
        GoogleCallContext context,
        GbpPostContent content,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        var reference = $"posts/{++_sequence}";
        Write("create_post", () => Posts[reference] = GbpDigests.Sha256Hex(content.Text));
        return Task.FromResult(new GbpWriteReceipt($"corr-{_sequence}", reference));
    }

    public Task<GbpWriteReceipt> UpdateProfileFieldAsync(
        GoogleCallContext context,
        string field,
        JsonElement value,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        Write("update_field", () => LiveFieldValue = JsonSerializer.Serialize(value));
        return Task.FromResult(new GbpWriteReceipt($"corr-{++_sequence}", $"fields/{field}"));
    }

    public Task<GbpWriteReceipt> ReplyToReviewAsync(
        GoogleCallContext context,
        string reviewRef,
        string text,
        string language,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        Write("reply_review", () => Reviews[reviewRef] = (true, GbpDigests.Sha256Hex(text)));
        return Task.FromResult(new GbpWriteReceipt($"corr-{++_sequence}", $"replies/{reviewRef}"));
    }

    private void Read(string name)
    {
        Reads.Add(name);
        if (ReadbackFails && Writes.Count > 0)
            throw new GoogleClientException(GoogleClientFailure.Timeout);
    }

    public Task<GbpPostReadback> GetPostAsync(
        GoogleCallContext context,
        string postRef,
        CancellationToken ct
    )
    {
        Read("get_post");
        return Task.FromResult(
            Posts.TryGetValue(postRef, out var digest)
                ? new GbpPostReadback(true, digest, postRef)
                : new GbpPostReadback(false, null, null)
        );
    }

    public Task<GbpPostReadback> FindPostByContentAsync(
        GoogleCallContext context,
        string contentDigest,
        CancellationToken ct
    )
    {
        Read("find_post");
        var hit = Posts.FirstOrDefault(p => p.Value == contentDigest);
        return Task.FromResult(
            hit.Key is null
                ? new GbpPostReadback(false, null, null)
                : new GbpPostReadback(true, hit.Value, hit.Key)
        );
    }

    public Task<GbpFieldReadback> GetProfileFieldAsync(
        GoogleCallContext context,
        string field,
        CancellationToken ct
    )
    {
        Read("get_field");
        return Task.FromResult(
            new GbpFieldReadback(
                GbpDigests.ValueDigest(JsonDocument.Parse(LiveFieldValue).RootElement),
                $"{LiveSentinel} {LiveFieldValue}"
            )
        );
    }

    public Task<GbpReviewReadback> GetReviewAsync(
        GoogleCallContext context,
        string reviewRef,
        CancellationToken ct
    )
    {
        Read("get_review");
        return Task.FromResult(
            Reviews.TryGetValue(reviewRef, out var review)
                ? new GbpReviewReadback(true, review.HasReply, review.ReplyDigest)
                : new GbpReviewReadback(false, false, null)
        );
    }
}

internal static class GbpTestData
{
    public static readonly Guid Tenant = Guid.Parse("11111111-1111-1111-1111-111111111111");
    public static readonly Guid Relationship = Guid.Parse("22222222-2222-2222-2222-222222222222");
    public static readonly Guid Item = Guid.Parse("33333333-3333-3333-3333-333333333333");
    public static readonly Guid Actor = Guid.Parse("44444444-4444-4444-4444-444444444444");

    public static string BeforeDigest =>
        GbpDigests.ValueDigest(JsonDocument.Parse("[\"mon-fri 9-5\"]").RootElement);

    public static GoogleConnectionFacts ReadyFacts(
        IReadOnlyList<string>? groups = null,
        string apiAccess = GoogleApiAccess.Approved,
        string health = "OK",
        string review = GoogleReviewStatuses.Verified
    ) =>
        new(
            Guid.Parse("55555555-5555-5555-5555-555555555555"),
            GoogleConnectionFacts.ConnectorName,
            "CONNECTED",
            health,
            "acct-1",
            "Rupali Bridal",
            groups ?? [GoogleScopeGroups.BusinessProfile],
            new Dictionary<string, string> { [GoogleScopeGroups.BusinessProfile] = review },
            apiAccess,
            [new GoogleLocationRef("locations/1", 1, "digest-1")],
            null,
            null
        );

    public static ExecutorRequest Make(
        string operation,
        string renderingJson,
        string key = "key-1",
        string target = "locations/1",
        string? artifactDigest = null
    )
    {
        var rendering = JsonDocument.Parse(renderingJson).RootElement.Clone();
        var probe = new ExecutorRequest(
            Tenant,
            Relationship,
            Actor,
            Item,
            1,
            SandboxFamilies.GoogleProfile,
            operation,
            SandboxTargetKinds.GbpLocation,
            target,
            "pending",
            key,
            "canonical-pending",
            DateTimeOffset.UnixEpoch.AddDays(30),
            rendering
        );
        var computed = GbpRenderingParser.Parse(probe).Parsed?.ComputedArtifactDigest ?? "none";
        return probe with
        {
            ArtifactDigest = artifactDigest ?? computed,
            CanonicalRequestDigest = $"canonical-{computed}",
        };
    }

    public static ExecutorRequest Post(string text = "Open late on Friday", string key = "key-1") =>
        Make(
            ExecutorOperations.GbpPostCreate,
            JsonSerializer.Serialize(new { text, media = Array.Empty<object>() }),
            key
        );

    public static ExecutorRequest Update(
        string value = "[\"mon-sat 9-6\"]",
        string field = "hours",
        string key = "key-1"
    ) =>
        Make(
            ExecutorOperations.GbpProfileUpdate,
            $"{{\"field\":\"{field}\",\"value\":{value},\"beforeDigest\":\"{BeforeDigest}\"}}",
            key
        );

    public static ExecutorRequest Reply(
        string reviewRef = "reviews/1",
        string text = "Thank you for visiting",
        string key = "key-1"
    ) =>
        Make(
            ExecutorOperations.GbpReviewReply,
            JsonSerializer.Serialize(
                new
                {
                    reviewRef,
                    text,
                    language = "en",
                }
            ),
            key
        );
}

internal sealed class GbpHarness
{
    public List<string> Events { get; } = [];
    public GoogleTestClock Clock { get; } =
        new(new DateTimeOffset(2026, 12, 11, 4, 0, 0, TimeSpan.Zero));
    public FakeIntentStore Intents { get; } = new();
    public FakeGoogleClient Client { get; }
    public FakeGuard Guard { get; }
    public FakeProfileConnection Connection { get; } = new();
    public FakeActs Acts { get; } = new();
    public FakeNotifier Notifier { get; } = new();
    public FakeDelay Delay { get; } = new();
    public InMemoryGoogleDerivedStore Derived { get; } = new();
    public GbpFamilyPreflight Family { get; }
    public FakeChain Chain { get; }
    public GoogleOptions Options { get; }
    public GbpWritePacer Pacer { get; }
    public GbpExecutor Executor { get; }

    public GbpHarness(bool enabled = true, int editsPerMinute = 6, TimeSpan? reconcileWindow = null)
    {
        Client = new FakeGoogleClient(Events);
        Guard = new FakeGuard(Events);
        Family = new GbpFamilyPreflight(Connection, Acts, Guard);
        Chain = new FakeChain(Family, Events);
        Options = new GoogleOptions(
            true,
            null,
            new Dictionary<string, string>(),
            GoogleApiAccess.Approved,
            enabled,
            enabled,
            editsPerMinute,
            reconcileWindow ?? TimeSpan.FromMinutes(30),
            TimeSpan.FromSeconds(30)
        );
        Pacer = new GbpWritePacer(Clock, Options);
        Executor = new GbpExecutor(
            Chain,
            Intents,
            Guard,
            Connection,
            Client,
            Notifier,
            Derived,
            Pacer,
            Delay,
            Options,
            Clock,
            new CapturingLogger<GbpExecutor>()
        );
    }

    public Task<ExecutorReceipt> RunAsync(ExecutorRequest request, Guid? decision = null) =>
        Executor.ExecuteAsync(
            new GbpExecuteCommand(request, decision ?? Guid.NewGuid()),
            CancellationToken.None
        );
}
