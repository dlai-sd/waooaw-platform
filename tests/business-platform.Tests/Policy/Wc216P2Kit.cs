// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §10 (shared test support for WC216-R001 to WC216-R027)
// Constitutional basis: C-049, C-059, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Policy;

namespace Waooaw.BusinessPlatform.Tests.Policy;

internal static class Wc216P2Kit
{
    public const string RuleSetName = "platform.policy";

    public static readonly Guid Tenant = Guid.Parse("11111111-1111-1111-1111-111111111111");
    public static readonly Guid OtherTenant = Guid.Parse("22222222-2222-2222-2222-222222222222");
    public static readonly Guid Relationship = Guid.Parse("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
    public static readonly Guid OtherRelationship = Guid.Parse(
        "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    );
    public static readonly Guid Artifact = Guid.Parse("cccccccc-cccc-cccc-cccc-cccccccccccc");
    public static readonly string Digest = new('a', 64);
    public static readonly DateTimeOffset Now = new(2026, 12, 11, 8, 30, 0, TimeSpan.Zero);

    public static string DigestOf(char fill) => new(fill, 64);

    public static PolicyCheckRequest Request(
        string text = "Hello",
        string? digest = null,
        Guid? artifact = null,
        string requestId = "req-1",
        DateTimeOffset? when = null,
        Guid? tenant = null,
        Guid? relationship = null
    ) =>
        new(
            tenant ?? Tenant,
            relationship ?? Relationship,
            artifact ?? Artifact,
            digest ?? Digest,
            requestId,
            "MESSAGE_REPLY",
            "whatsapp",
            "c_meera",
            "en-IN",
            text,
            "beauty_artist",
            "reply",
            null,
            when ?? Now,
            JsonSerializer.SerializeToElement(new { language = "en-IN", text })
        );

    public static StoredRuleSet Published(
        string version,
        string? counsel = "NOT_REVIEWED",
        object? body = null,
        DateTimeOffset? at = null
    ) =>
        new(
            Guid.NewGuid(),
            RuleSetName,
            version,
            RuleSetStatuses.Published,
            counsel,
            JsonSerializer.SerializeToElement(body ?? new { }),
            "founder",
            at ?? Now,
            new string('b', 64),
            Now
        );

    public sealed class FixedTime(DateTimeOffset now) : TimeProvider
    {
        public DateTimeOffset Value { get; set; } = now;

        public override DateTimeOffset GetUtcNow() => Value;
    }

    public sealed class FakeCheck(
        string id,
        bool dynamic,
        Func<PolicyCheckRequest, PolicyRuleSet, CheckOutcome> run
    ) : IPolicyCheck
    {
        public int Calls { get; private set; }

        public PolicyRuleSet? LastRuleSet { get; private set; }

        public string Id => id;

        public bool Dynamic => dynamic;

        public Task<CheckOutcome> CheckAsync(
            PolicyCheckRequest request,
            PolicyRuleSet ruleSet,
            CancellationToken ct
        )
        {
            Calls++;
            LastRuleSet = ruleSet;
            return Task.FromResult(run(request, ruleSet));
        }

        public static FakeCheck Returning(string id, PolicyVerdict verdict, bool dynamic = false) =>
            new(
                id,
                dynamic,
                (_, _) =>
                    verdict == PolicyVerdict.Allow
                        ? CheckOutcome.Pass(id)
                        : CheckOutcome.Fail(id, verdict, "rule-" + id)
            );
    }

    public sealed class ThrowingCheck(string id, bool dynamic = false) : IPolicyCheck
    {
        public string Id => id;

        public bool Dynamic => dynamic;

        public Task<CheckOutcome> CheckAsync(
            PolicyCheckRequest request,
            PolicyRuleSet ruleSet,
            CancellationToken ct
        ) => throw new InvalidOperationException("source of truth unreachable");
    }

    public sealed class FaultyVerdictStore(InMemoryPolicyVerdictStore inner) : IPolicyVerdictStore
    {
        public bool FailAppend { get; set; }

        public bool FailRead { get; set; }

        public Task<StoredPolicyVerdict> AppendAsync(
            StoredPolicyVerdict candidate,
            CancellationToken ct
        ) =>
            FailAppend
                ? throw new InvalidOperationException("store down")
                : inner.AppendAsync(candidate, ct);

        public Task<StoredPolicyVerdict?> LatestAsync(
            Guid tenantId,
            Guid relationshipId,
            string artifactDigest,
            CancellationToken ct
        ) =>
            FailRead
                ? throw new InvalidOperationException("store down")
                : inner.LatestAsync(tenantId, relationshipId, artifactDigest, ct);

        public StoredPolicyVerdict? Latest(
            Guid tenantId,
            Guid relationshipId,
            string artifactDigest
        ) =>
            FailRead
                ? throw new InvalidOperationException("store down")
                : inner.Latest(tenantId, relationshipId, artifactDigest);

        public Task<IReadOnlyList<StoredPolicyVerdict>> ForArtifactAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid artifactId,
            CancellationToken ct
        ) =>
            FailRead
                ? throw new InvalidOperationException("store down")
                : inner.ForArtifactAsync(tenantId, relationshipId, artifactId, ct);
    }

    public sealed class Rig
    {
        public Rig(
            IReadOnlyList<IPolicyCheck> checks,
            IClaimsClassifier? classifier = null,
            bool publish = true,
            string counsel = "NOT_REVIEWED"
        )
        {
            Faulty = new FaultyVerdictStore(Memory);
            Repository = new RuleSetRepository(RuleSets, Options, Time);
            if (publish)
                RuleSets.Seed(Published("v1", counsel));
            Service = new PolicyCheckService(checks, Repository, Faulty, Options, classifier);
        }

        public InMemoryRuleSetStore RuleSets { get; } = new();

        public InMemoryPolicyVerdictStore Memory { get; } = new();

        public FaultyVerdictStore Faulty { get; }

        public FixedTime Time { get; } = new(Now);

        public PolicyOptions Options { get; } = new(true, RuleSetName, TimeSpan.Zero);

        public RuleSetRepository Repository { get; }

        public PolicyCheckService Service { get; }
    }
}
