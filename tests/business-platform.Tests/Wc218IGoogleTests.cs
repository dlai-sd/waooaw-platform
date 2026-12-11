// Implements: architecture/reference/components/dma-executors-pack.md §3.4, §3.6 and dma-group-n-owner-notifications-build-pack.md §5 N1 (WC-218 package I: the real owner acts, opt-in and owner notices of the Business Profile executor)
// Constitutional basis: C-001, C-023, C-041, C-049, C-059, C-063

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Moq;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Google;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc218IGoogleTests
{
    private static readonly Guid Tenant = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly Guid Relationship = Guid.Parse("22222222-2222-4222-8222-222222222222");
    private static readonly Guid Actor = Guid.Parse("33333333-3333-4333-8333-333333333333");
    private static readonly Guid Item = Guid.Parse("44444444-4444-4444-8444-444444444444");
    private const string Location = "locations/1";

    private sealed class Clock : TimeProvider
    {
        public override DateTimeOffset GetUtcNow() => new(2026, 12, 11, 9, 0, 0, TimeSpan.Zero);
    }

    private sealed class Evidence : IRelationshipConstitutionalGateway
    {
        public List<string> Actions { get; } = [];
        public bool Refuse { get; set; }
        public Guid Returns { get; set; } = Guid.NewGuid();

        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            CancellationToken cancellationToken
        ) =>
            Refuse
                ? Task.FromException<Guid>(new ConstitutionalActionDeniedException("DENIED"))
                : Task.FromResult(Record(actionType));

        private Guid Record(string actionType)
        {
            Actions.Add(actionType);
            return Returns == Guid.Empty ? Guid.Empty : Guid.NewGuid();
        }
    }

    private sealed class Versions : IDecisionSpaceVersions
    {
        public long? Current(Guid tenantId, Guid relationshipId) => 3;
    }

    private sealed class ThrowingLedger : IRealWorkLedger
    {
        public RealWorkRecord Append(
            Guid tenantId,
            Guid relationshipId,
            string kind,
            string idempotencyKey,
            JsonElement payload,
            DateTimeOffset now
        ) => throw new InvalidOperationException("down");

        public IReadOnlyList<RealWorkRecord> List(
            Guid tenantId,
            Guid relationshipId,
            string? kind = null
        ) => throw new InvalidOperationException("down");
    }

    /// <summary>The real approval records of the platform, in memory: the ledger, the artifacts, the decisions and the links.</summary>
    private sealed class Rig
    {
        public InMemoryRealWorkLedger Ledger { get; } = new();
        public Evidence Gateway { get; } = new();
        public InMemoryApprovedArtifactLinkStore Links { get; } = new();
        public RealWorkArtifactService Artifacts { get; }
        public RealWorkDecisionService Decisions { get; }
        public LedgerActionPermissionReader Permissions { get; }
        public ServiceProvider Provider { get; }

        public Rig()
        {
            var clock = new Clock();
            Artifacts = new RealWorkArtifactService(Ledger, clock);
            Decisions = new RealWorkDecisionService(
                Ledger,
                Artifacts,
                Gateway,
                clock,
                new Versions(),
                null,
                new ApprovalExpiryPolicy(
                    false,
                    new ApprovalWindows(new ConfigurationBuilder().Build())
                )
            );
            Permissions = new LedgerActionPermissionReader(Ledger);
            Provider = new ServiceCollection().AddScoped(_ => Decisions).BuildServiceProvider();
        }

        public LedgerGbpOwnerActs Reader(IActionPermissionReader? permissions = null) =>
            new(
                Provider.GetRequiredService<IServiceScopeFactory>(),
                new ApprovedArtifactLinks(Links),
                permissions ?? Permissions,
                NullLogger<LedgerGbpOwnerActs>.Instance
            );

        public async Task<ArtifactView> ApprovedAsync(bool confirm, string location = Location)
        {
            var artifact = Artifacts.Propose(
                Tenant,
                Relationship,
                new ArtifactProposal(
                    "CONTENT",
                    JsonSerializer.SerializeToElement(new { text = "Hours changed" }),
                    "A post"
                )
            );
            await Decisions.ApproveAsync(
                Tenant,
                Relationship,
                Actor,
                "pt",
                artifact.ArtifactId,
                artifact.Digest,
                Guid.NewGuid(),
                3,
                default
            );
            if (confirm)
                await Decisions.ConfirmScopeAsync(
                    Tenant,
                    Relationship,
                    Actor,
                    "pt",
                    artifact.ArtifactId,
                    artifact.Digest,
                    Guid.NewGuid(),
                    3,
                    new ScopeBinding("GOOGLE", location, new(2026, 12, 11), new(2026, 12, 11)),
                    default
                );
            await Links.RecordAsync(
                new ApprovedArtifactLinkRow(
                    Tenant,
                    Relationship,
                    Item,
                    1,
                    artifact.ArtifactId,
                    artifact.Digest,
                    "CONTENT",
                    Guid.NewGuid(),
                    Actor,
                    DateTimeOffset.UtcNow
                ),
                default
            );
            return artifact;
        }
    }

    private static ExecutorRequest Request(
        string digest,
        string operation = ExecutorOperations.GbpPostCreate
    ) =>
        new(
            Tenant,
            Relationship,
            Actor,
            Item,
            1,
            SandboxFamilies.GoogleProfile,
            operation,
            SandboxTargetKinds.GbpLocation,
            Location,
            digest,
            "key-1",
            "request-digest",
            DateTimeOffset.UtcNow.AddMinutes(5),
            JsonSerializer.SerializeToElement(new { text = "Hours changed" })
        );

    private static ExecutorPermissionService Permission(Rig rig) =>
        new(rig.Ledger, rig.Gateway, new Clock());

    // ───────────────────────── the opt-in ─────────────────────────

    [Fact]
    public async Task TheOptInIsTheLastGrantOrRevoke()
    {
        var rig = new Rig();
        var operation = ExecutorOperations.GbpReviewReply;
        Assert.False(
            await rig.Permissions.IsGrantedAsync(Tenant, Relationship, operation, default)
        );

        await Permission(rig).GrantAsync(Tenant, Relationship, "pt", Actor, operation, 3, default);
        Assert.True(await rig.Permissions.IsGrantedAsync(Tenant, Relationship, operation, default));
        Assert.False(
            await rig.Permissions.IsGrantedAsync(
                Tenant,
                Relationship,
                ExecutorOperations.GbpPostCreate,
                default
            )
        );

        await Permission(rig).RevokeAsync(Tenant, Relationship, "pt", Actor, operation, 3, default);
        Assert.False(
            await rig.Permissions.IsGrantedAsync(Tenant, Relationship, operation, default)
        );

        await Permission(rig).GrantAsync(Tenant, Relationship, "pt", Actor, operation, 3, default);
        Assert.True(await rig.Permissions.IsGrantedAsync(Tenant, Relationship, operation, default));
        Assert.Equal(
            [
                ExecutorPermissionKinds.Grant,
                ExecutorPermissionKinds.Revoke,
                ExecutorPermissionKinds.Grant,
            ],
            rig.Gateway.Actions
        );
        Assert.False(
            await rig.Permissions.IsGrantedAsync(Tenant, Guid.NewGuid(), operation, default)
        );
    }

    [Fact]
    public async Task NothingIsRecordedWithoutEvidenceOrForAnOperationOutsideTheAdmittedSet()
    {
        var rig = new Rig();
        rig.Gateway.Refuse = true;
        await Assert.ThrowsAsync<ConstitutionalActionDeniedException>(() =>
            Permission(rig)
                .GrantAsync(
                    Tenant,
                    Relationship,
                    "pt",
                    Actor,
                    ExecutorOperations.GbpPostCreate,
                    3,
                    default
                )
        );
        rig.Gateway.Refuse = false;
        rig.Gateway.Returns = Guid.Empty;
        await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            Permission(rig)
                .GrantAsync(
                    Tenant,
                    Relationship,
                    "pt",
                    Actor,
                    ExecutorOperations.GbpPostCreate,
                    3,
                    default
                )
        );
        rig.Gateway.Returns = Guid.NewGuid();
        await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            Permission(rig)
                .GrantAsync(
                    Tenant,
                    Relationship,
                    "pt",
                    Actor,
                    "instagram.delete_content",
                    3,
                    default
                )
        );
        await Assert.ThrowsAsync<RealWorkConflictException>(() =>
            Permission(rig)
                .RevokeAsync(
                    Tenant,
                    Relationship,
                    "pt",
                    Guid.Empty,
                    ExecutorOperations.GbpPostCreate,
                    3,
                    default
                )
        );

        Assert.False(
            await rig.Permissions.IsGrantedAsync(
                Tenant,
                Relationship,
                ExecutorOperations.GbpPostCreate,
                default
            )
        );
        Assert.False(
            await rig.Permissions.IsGrantedAsync(
                Tenant,
                Relationship,
                "instagram.delete_content",
                default
            )
        );
    }

    [Fact]
    public async Task AnUnreadableLedgerIsUnavailableNeverGranted()
    {
        var reader = new LedgerActionPermissionReader(new ThrowingLedger());

        Assert.Null(
            await reader.IsGrantedAsync(
                Tenant,
                Relationship,
                ExecutorOperations.GbpPostCreate,
                default
            )
        );
    }

    // ───────────────────────── the two owner acts ─────────────────────────

    [Fact]
    public async Task BothActsOnTheExactDigestAndTheOptInsAreRead()
    {
        var rig = new Rig();
        var artifact = await rig.ApprovedAsync(confirm: true);
        await Permission(rig)
            .GrantAsync(
                Tenant,
                Relationship,
                "pt",
                Actor,
                ExecutorOperations.GbpReviewReply,
                3,
                default
            );

        var acts = await rig.Reader().ReadAsync(Request(artifact.Digest), default);

        Assert.True(acts.ApprovalRecorded);
        Assert.True(acts.ScopeConfirmed);
        Assert.Equal([ExecutorOperations.GbpReviewReply], acts.OptedInOperations);
    }

    [Fact]
    public async Task ApprovalWithoutTheScopeConfirmationOrForAnotherLocationConfirmsNothing()
    {
        var unconfirmed = new Rig();
        var artifact = await unconfirmed.ApprovedAsync(confirm: false);
        var elsewhere = new Rig();
        var other = await elsewhere.ApprovedAsync(confirm: true, location: "locations/2");

        var first = await unconfirmed.Reader().ReadAsync(Request(artifact.Digest), default);
        var second = await elsewhere.Reader().ReadAsync(Request(other.Digest), default);

        Assert.True(first.ApprovalRecorded);
        Assert.False(first.ScopeConfirmed);
        Assert.True(second.ApprovalRecorded);
        Assert.False(second.ScopeConfirmed);
    }

    [Fact]
    public async Task ADigestThatIsNotTheApprovedOneOrNoLinkOrAnUnreadableSourceIsNoAct()
    {
        var rig = new Rig();
        var artifact = await rig.ApprovedAsync(confirm: true);

        var wrongDigest = await rig.Reader().ReadAsync(Request(new string('b', 64)), default);
        var noLink = await new Rig().Reader().ReadAsync(Request(artifact.Digest), default);
        var unreadable = await new LedgerGbpOwnerActs(
            new ServiceCollection()
                .BuildServiceProvider()
                .GetRequiredService<IServiceScopeFactory>(),
            new ApprovedArtifactLinks(rig.Links),
            rig.Permissions
        ).ReadAsync(Request(artifact.Digest), default);

        foreach (var acts in new[] { wrongDigest, noLink, unreadable })
        {
            Assert.False(acts.ApprovalRecorded);
            Assert.False(acts.ScopeConfirmed);
            Assert.Empty(acts.OptedInOperations);
        }
    }

    // ───────────────────────── the owner notices ─────────────────────────

    private sealed class Declared : IOwnerAlertDeclarer
    {
        public List<(
            Guid Tenant,
            Guid Relationship,
            string Signal,
            string Period,
            string? Subject
        )> Calls { get; } = [];

        public Task DeclareAsync(
            Guid tenantId,
            Guid relationshipId,
            string signal,
            string period,
            string? subjectId,
            string? title,
            CancellationToken ct
        )
        {
            Calls.Add((tenantId, relationshipId, signal, period, subjectId));
            return Task.CompletedTask;
        }
    }

    [Fact]
    public async Task EachNoticeIsDeclaredOncePerCauseAndItemThroughTheOwnerAlertPath()
    {
        var declared = new Declared();
        IGbpOwnerNotifier notifier = new DeclaredGbpOwnerNotifier(declared);

        await notifier.NotifyRateSlippedAsync(Tenant, Relationship, Item, default);
        await notifier.NotifyReviewAlreadyRepliedAsync(Tenant, Relationship, Item, default);
        await notifier.NotifyNeedsRepairAsync(Tenant, Relationship, Item, default);
        await notifier.NotifyBeforeValueChangedAsync(
            new GbpBeforeValueNotice(Tenant, Item, "a", "b", "live", Relationship),
            default
        );

        Assert.Equal(
            [
                (AlertSignals.ExecutionSlipped, $"gbp.rate_slipped:{Item:N}"),
                (AlertSignals.ExecutionSlipped, $"gbp.review_replied:{Item:N}"),
                (AlertSignals.ConnectionAction, $"gbp.needs_repair:{Item:N}"),
                (AlertSignals.ExecutionSlipped, $"gbp.before_changed:{Item:N}"),
            ],
            declared.Calls.Select(call => (call.Signal, call.Period))
        );
        Assert.All(
            declared.Calls,
            call => Assert.Equal((Tenant, Relationship), (call.Tenant, call.Relationship))
        );
    }

    [Fact]
    public async Task ANoticeWithoutARelationshipReachesNoOwner()
    {
        var declared = new Declared();
        var notifier = new DeclaredGbpOwnerNotifier(
            declared,
            NullLogger<DeclaredGbpOwnerNotifier>.Instance
        );

        await notifier.NotifyRateSlippedAsync(Tenant, Item, default);
        await notifier.NotifyReviewAlreadyRepliedAsync(Tenant, Item, default);
        await notifier.NotifyNeedsRepairAsync(Tenant, Item, default);
        await notifier.NotifyBeforeValueChangedAsync(
            new GbpBeforeValueNotice(Tenant, Item, "a", "b", "live"),
            default
        );

        Assert.Empty(declared.Calls);
    }

    private static (
        ScopedOwnerAlertDeclarer Declarer,
        InMemoryEmploymentRelationshipFactory Factory
    ) AlertPath(bool enabled)
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var clock = new Mock<TimeProvider>();
        clock
            .Setup(value => value.GetUtcNow())
            .Returns(new DateTimeOffset(2026, 12, 11, 6, 30, 0, TimeSpan.Zero));
        var policy = new AlertPolicyService(
            factory,
            Options.Create(new AlertDeliveryOptions()),
            new UnavailableProactiveAllowance(),
            new ClosedAlertWhatsAppSender(),
            clock.Object
        );
        var languages = new Mock<IOwnerLanguageSource>();
        languages
            .Setup(value =>
                value.GetAsync(It.IsAny<Guid>(), It.IsAny<Guid?>(), It.IsAny<CancellationToken>())
            )
            .ReturnsAsync((string?)null);
        var service = new AgentDeclaredAlertService(
            policy,
            new ApprovalDigestBuilder(Mock.Of<IApprovalDigestSource>(), languages.Object),
            languages.Object,
            factory,
            Options.Create(new AgentDeclaredAlertOptions { Enabled = enabled }),
            clock.Object
        );
        var scopes = new ServiceCollection().AddScoped(_ => service).BuildServiceProvider();
        return (
            new ScopedOwnerAlertDeclarer(
                scopes.GetRequiredService<IServiceScopeFactory>(),
                NullLogger<ScopedOwnerAlertDeclarer>.Instance
            ),
            factory
        );
    }

    [Fact]
    public async Task TheDeclarerRaisesOneAlertAndAFoldsARepeat()
    {
        var (declarer, factory) = AlertPath(enabled: true);

        await declarer.DeclareAsync(
            Tenant,
            Relationship,
            AlertSignals.ExecutionSlipped,
            "gbp.rate_slipped:x",
            null,
            "Google Business Profile",
            default
        );
        await declarer.DeclareAsync(
            Tenant,
            Relationship,
            AlertSignals.ExecutionSlipped,
            "gbp.rate_slipped:x",
            null,
            "Google Business Profile",
            default
        );

        await using var db = factory.CreateDbContext();
        Assert.Single(db.CustomerAlerts);
    }

    [Fact]
    public async Task TheDeclarerNeverStopsTheExecutorWhenTheDeclareSwitchIsOffTheSignalIsUnknownOrTheServiceIsMissing()
    {
        var (off, factory) = AlertPath(enabled: false);
        await off.DeclareAsync(
            Tenant,
            Relationship,
            AlertSignals.ExecutionSlipped,
            "p",
            null,
            null,
            default
        );
        await off.DeclareAsync(Tenant, Relationship, "NOT_A_SIGNAL", "p", null, null, default);
        var missing = new ScopedOwnerAlertDeclarer(
            new ServiceCollection()
                .BuildServiceProvider()
                .GetRequiredService<IServiceScopeFactory>()
        );
        await missing.DeclareAsync(
            Tenant,
            Relationship,
            AlertSignals.ExecutionSlipped,
            "p",
            null,
            null,
            default
        );

        await using var db = factory.CreateDbContext();
        Assert.Empty(db.CustomerAlerts);
    }

    // ───────────────────────── the registration ─────────────────────────

    [Fact]
    public void TheRegistrationReplacesTheFailClosedDefaultsWhicheverOrderItRunsIn()
    {
        var configuration = new ConfigurationBuilder().Build();
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddSingleton<IRealWorkLedger>(new InMemoryRealWorkLedger());
        services.AddSingleton<IApprovedArtifactLinks>(
            new ApprovedArtifactLinks(new InMemoryApprovedArtifactLinkStore())
        );
        services.AddWc218Google(configuration);
        services.AddWc217B(configuration);
        services.AddWc218Google(configuration);
        using var provider = services.BuildServiceProvider();

        Assert.IsType<LedgerGbpOwnerActs>(provider.GetRequiredService<IGbpOwnerActs>());
        Assert.IsType<DeclaredGbpOwnerNotifier>(provider.GetRequiredService<IGbpOwnerNotifier>());
        Assert.IsType<LedgerActionPermissionReader>(
            provider.GetRequiredService<IActionPermissionReader>()
        );
    }

    [Fact]
    public void WithNoLedgerTheOptInStaysUnavailable()
    {
        var services = new ServiceCollection();
        services.AddWc218Google(new ConfigurationBuilder().Build());
        using var provider = services.BuildServiceProvider();

        Assert.IsType<UnavailableActionPermissionReader>(
            provider.GetRequiredService<IActionPermissionReader>()
        );
    }
}
