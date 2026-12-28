// Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R001, WC217-R012, WC217-R017, WC217-R018, WC217-R024
// Constitutional basis: C-001, C-005, C-023, C-059, C-062, C-063

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;
using Moq;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Xunit;
using PolicyVerdictKind = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests.Publication;

/// <summary>The real ports behind the seven pre-flight checks, each over small fakes of what it reads.</summary>
public sealed class PublicationAdaptersTests
{
    private static readonly Guid T = PublicationKit.Tenant;
    private static readonly Guid R = PublicationKit.Relationship;

    private sealed class Links(ApprovedArtifactLink? link) : IApprovedArtifactLinks
    {
        public Task<ApprovedArtifactLink?> FindAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid itemId,
            int approvedVersionNo,
            CancellationToken ct
        ) => Task.FromResult(link);
    }

    private static OperationItem Item(
        string state,
        string author,
        int version,
        int approved,
        Guid? id = null,
        object? payload = null
    ) =>
        new(
            T,
            R,
            id ?? PublicationKit.Slot,
            "SLOT",
            null,
            null,
            null,
            "Post",
            "Body",
            new DateOnly(2026, 12, 11),
            null,
            state,
            author,
            version,
            approved,
            "CUSTOMER",
            null,
            null,
            null,
            "INSTAGRAM",
            null,
            JsonSerializer.SerializeToElement(payload ?? new { contentVersion = 1 }),
            PublicationKit.Now,
            PublicationKit.Now,
            "customer"
        );

    private sealed class Approvals(bool enabled, ScopeTargetVerdict verdict)
        : ApprovalArtifactService(
            null!,
            null!,
            null!,
            null!,
            null!,
            TimeProvider.System,
            new ApprovalArtifactOptions(enabled)
        )
    {
        public string? Platform { get; private set; }
        public DateOnly? Day { get; private set; }

        public override Task<ScopeTargetVerdict> CheckScopeTargetAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid itemId,
            int approvedVersionNo,
            string platformId,
            string accountId,
            DateOnly day,
            CancellationToken ct
        )
        {
            Platform = platformId;
            Day = day;
            return Task.FromResult(verdict);
        }
    }

    [Fact]
    public async Task TheApprovalReaderReportsTheApprovedVersionAndTheLinkedArtifact()
    {
        var store = new InMemoryAgentOperationStore();
        var contentId = Guid.NewGuid();
        await store.InsertAsync(
            Item("PROPOSED", OperationVocabulary.AuthorStates.ApprovedVersion, 1, 1, contentId),
            default
        );
        var reader = new OperationApprovalReader(
            store,
            new Links(
                new ApprovedArtifactLink(
                    PublicationKit.Artifact,
                    PublicationKit.Digest,
                    "SOCIAL_POST"
                )
            )
        );

        var approved = await reader.ReadAsync(T, R, contentId, 1, default);
        var wrongVersion = await reader.ReadAsync(T, R, contentId, 2, default);
        var unknown = await reader.ReadAsync(T, R, Guid.NewGuid(), 1, default);

        Assert.Equal(
            new PublicationApprovalFacts(true, 1, PublicationKit.Artifact, PublicationKit.Digest),
            approved
        );
        Assert.False(wrongVersion.IsApproved);
        Assert.Equal(new PublicationApprovalFacts(false, 0, null, null), unknown);
    }

    [Fact]
    public async Task TheApprovalReaderTreatsAnItemEditedAfterApprovalAsNotApproved()
    {
        var store = new InMemoryAgentOperationStore();
        var contentId = Guid.NewGuid();
        await store.InsertAsync(
            Item("PROPOSED", OperationVocabulary.AuthorStates.CustomerEdited, 2, 1, contentId),
            default
        );

        var facts = await new OperationApprovalReader(store, new Links(null)).ReadAsync(
            T,
            R,
            contentId,
            1,
            default
        );

        Assert.False(facts.IsApproved);
        Assert.Null(facts.ArtifactId);
    }

    [Fact]
    public async Task ThePolicyPortRechecksTheDigestAtDispatchAndOnlyAllowPasses()
    {
        var policy = new Mock<IPolicyCheckService>();
        policy.SetupGet(value => value.Enabled).Returns(true);
        PolicyCheckRequest? seen = null;
        var verdict = PolicyVerdictKind.Allow;
        policy
            .Setup(value =>
                value.RecheckAsync(It.IsAny<PolicyCheckRequest>(), It.IsAny<CancellationToken>())
            )
            .Returns(
                (PolicyCheckRequest request, CancellationToken _) =>
                {
                    seen = request;
                    return Task.FromResult(
                        new PolicyCheckResult(
                            verdict,
                            "rules-1",
                            request.ArtifactDigest,
                            [],
                            [],
                            [],
                            null,
                            null
                        )
                    );
                }
            );
        var facts = new FakeApprovals();
        var port = new PolicyRecheckPort(policy.Object, facts, new FixedClock(PublicationKit.Now));

        var allowed = await port.CheckAsync(PublicationKit.Request(), default);
        verdict = PolicyVerdictKind.HoldForOwner;
        var held = await port.CheckAsync(PublicationKit.Request(), default);
        facts.Facts = new PublicationApprovalFacts(false, 0, null, null);
        var unlinked = await port.CheckAsync(PublicationKit.Request(), default);

        Assert.True(allowed.Passed);
        Assert.Equal(PublicationCodes.PolicyBlocked, held.Code);
        Assert.Equal(PublicationCodes.NotApproved, unlinked.Code);
        Assert.Equal("instagram", seen!.Channel);
        Assert.Equal(ExecutorOperations.InstagramPostContent, seen.Operation);
        Assert.Equal("Happy festival from the clinic.", seen.Text);
    }

    [Fact]
    public async Task WithThePolicyServiceOffTheEngineAnswersAloneAndTheFailClosedPortRefuses()
    {
        var policy = new Mock<IPolicyCheckService>();
        policy.SetupGet(value => value.Enabled).Returns(false);

        var off = await new PolicyRecheckPort(
            policy.Object,
            new FakeApprovals(),
            TimeProvider.System
        ).CheckAsync(PublicationKit.Request(), default);
        var unconfigured = await new UnconfiguredPolicyPort().CheckAsync(
            PublicationKit.Request(),
            default
        );

        Assert.True(off.Passed);
        Assert.Equal(PublicationCodes.PolicyBlocked, unconfigured.Code);
        policy.Verify(
            value =>
                value.RecheckAsync(It.IsAny<PolicyCheckRequest>(), It.IsAny<CancellationToken>()),
            Times.Never
        );
    }

    [Fact]
    public async Task OnlyTheSpendingOperationsNeedACostReservationAndTheDefaultRefusesThemUntilTheAdvertisingPortIsRegistered()
    {
        foreach (var operation in ExecutorOperations.EffectClassOf.Keys)
        {
            var spends = ExecutorOperations.EffectClassOf[operation] == EffectClasses.Spend;

            var result = await new NoCostReservation().CheckAsync(
                PublicationKit.Request(operation: operation),
                default
            );

            Assert.Equal(!spends, result.Passed);
        }
    }

    [Fact]
    public async Task PublishAuthorityIsReadFromTheStoreEachTime()
    {
        var store = new InMemoryAgentOperationStore();
        var reader = new OperationPublishAuthorityReader(store, new FixedClock(PublicationKit.Now));

        var before = await reader.IsGrantedAsync(T, R, default);
        var state = await store.GetStateAsync(T, R, PublicationKit.Now, default);
        await store.SaveStateAsync(state with { PublishAuthority = true }, default);
        var after = await reader.IsGrantedAsync(T, R, default);

        Assert.False(before);
        Assert.True(after);
    }

    [Fact]
    public async Task TheScopeTargetReaderPassesOnlyAnUnchangedTargetAndReadsThePlatformAndDayFromTheRendering()
    {
        var unchanged = new Approvals(true, new ScopeTargetVerdict(true, null));
        var changed = new Approvals(true, new ScopeTargetVerdict(false, "SCOPE_TARGET_CHANGED"));
        var oddReason = new Approvals(true, new ScopeTargetVerdict(false, "not a code!"));

        var pass = await new ApprovalScopeTargetReader(unchanged).CheckAsync(
            PublicationKit.Request(),
            default
        );
        var refused = await new ApprovalScopeTargetReader(changed).CheckAsync(
            PublicationKit.Request(),
            default
        );
        var odd = await new ApprovalScopeTargetReader(oddReason).CheckAsync(
            PublicationKit.Request(),
            default
        );

        Assert.True(pass.Passed);
        Assert.Equal(
            ("INSTAGRAM", new DateOnly(2026, 12, 11)),
            (unchanged.Platform, unchanged.Day!.Value)
        );
        Assert.Equal("SCOPE_TARGET_CHANGED", refused.Code);
        Assert.Equal(PublicationCodes.ScopeTargetChanged, odd.Code);
    }

    [Fact]
    public async Task TheScopeTargetReaderRefusesWhenApprovalsAreOffOrTheRenderingHasNoPlatformOrDay()
    {
        var off = await new ApprovalScopeTargetReader(
            new Approvals(false, new ScopeTargetVerdict(true, null))
        ).CheckAsync(PublicationKit.Request(), default);
        var noDay = JsonSerializer.SerializeToElement(
            new { caption = "x", platformId = "INSTAGRAM" }
        );
        var noPlatform = JsonSerializer.SerializeToElement(
            new { caption = "x", slotDate = "2026-12-11" }
        );
        var reader = new ApprovalScopeTargetReader(
            new Approvals(true, new ScopeTargetVerdict(true, null))
        );

        Assert.Equal(MetaPublishCodes.EvidenceVerificationRequired, off.Code);
        Assert.Equal(
            PublicationCodes.ScopeTargetChanged,
            (await reader.CheckAsync(PublicationKit.Request(rendering: noDay), default)).Code
        );
        Assert.Equal(
            PublicationCodes.ScopeTargetChanged,
            (await reader.CheckAsync(PublicationKit.Request(rendering: noPlatform), default)).Code
        );
    }

    private sealed class Switches(bool held, bool throws) : IKillSwitchStore
    {
        public List<string> Asked { get; } = [];

        public Task AppendAsync(KillSwitchChange change, CancellationToken ct) =>
            Task.CompletedTask;

        public Task<bool> IsHeldAsync(string skillId, Guid relationshipId, CancellationToken ct)
        {
            Asked.Add(skillId);
            return throws
                ? Task.FromException<bool>(new InvalidOperationException("db down"))
                : Task.FromResult(held);
        }
    }

    private sealed class Factory(Func<ConversationStoreDbContext> create)
        : IDbContextFactory<ConversationStoreDbContext>
    {
        public ConversationStoreDbContext CreateDbContext() => create();
    }

    private static ConversationStopFence Fence(Func<ConversationStoreDbContext> create) =>
        new(new Factory(create), Options.Create(new Wc120ConversationOptions()));

    private static KillSwitchService Service(Switches store) =>
        new(store, new Mock<IKillSwitchEvidence>().Object, TimeProvider.System);

    [Fact]
    public async Task TheStopReaderAsksThePerOperationAndPerFamilySwitchesAndTheEmergencyStop()
    {
        var store = new Switches(false, false);
        var reader = new KillSwitchStopReader(
            Service(store),
            Fence(() =>
                new ConversationStoreDbContext(
                    new DbContextOptionsBuilder<ConversationStoreDbContext>()
                        .UseInMemoryDatabase($"stop-{Guid.NewGuid()}")
                        .Options
                )
            )
        );

        var clear = await reader.ReadAsync(
            T,
            R,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            default
        );

        Assert.Equal(PublicationStopState.Clear, clear);
        Assert.Equal(["INSTAGRAM_POST_CONTENT", "PUBLICATION_META_PUBLISH"], store.Asked);
    }

    private sealed class RelationshipFactory(string name, EmploymentRelationshipState? state)
        : IDbContextFactory<EmploymentRelationshipDbContext>
    {
        public EmploymentRelationshipDbContext CreateDbContext()
        {
            var db = new EmploymentRelationshipDbContext(
                new DbContextOptionsBuilder<EmploymentRelationshipDbContext>()
                    .UseInMemoryDatabase(name)
                    .Options
            );
            if (state is not null && !db.EmploymentRelationships.Any())
            {
                db.EmploymentRelationships.Add(
                    new EmploymentRelationship
                    {
                        TenantId = T,
                        RelationshipId = R,
                        AgentInstanceId = Guid.NewGuid(),
                        ProfessionalType = "DMA",
                        ProfessionalVersion = "1.0.0",
                        EvaluationIntentId = Guid.NewGuid(),
                        InitiatingParticipantId = Guid.NewGuid(),
                        State = state.Value,
                    }
                );
                db.SaveChanges();
            }
            return db;
        }
    }

    [Theory]
    [InlineData(EmploymentRelationshipState.Active, false)]
    [InlineData(EmploymentRelationshipState.Paused, true)]
    [InlineData(EmploymentRelationshipState.Terminated, true)]
    [InlineData(EmploymentRelationshipState.StoppedEmergency, true)]
    public async Task APausedOrEndedRelationshipStopsPublicationAtDispatchSoScheduledPostsDoNotGoOut(
        EmploymentRelationshipState state,
        bool stopped
    )
    {
        var reader = new KillSwitchStopReader(
            Service(new Switches(false, false)),
            Fence(() =>
                new ConversationStoreDbContext(
                    new DbContextOptionsBuilder<ConversationStoreDbContext>()
                        .UseInMemoryDatabase($"stop-{Guid.NewGuid()}")
                        .Options
                )
            ),
            new RelationshipFactory($"rel-{Guid.NewGuid()}", state)
        );

        var result = await reader.ReadAsync(
            T,
            R,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            default
        );

        Assert.Equal(stopped, result.EmergencyStop);
    }

    [Fact]
    public async Task AHeldSwitchIsReportedAndAnUnreadableSwitchOrStopFenceFailsClosed()
    {
        var held = new KillSwitchStopReader(
            Service(new Switches(true, false)),
            Fence(() => throw new InvalidOperationException("db down"))
        );
        var unknown = new KillSwitchStopReader(
            Service(new Switches(false, true)),
            Fence(() => throw new InvalidOperationException("db down"))
        );

        var heldState = await held.ReadAsync(
            T,
            R,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            default
        );
        var unknownState = await unknown.ReadAsync(
            T,
            R,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            default
        );
        var unreadable = await new UnreadableStopReader().ReadAsync(
            T,
            R,
            SandboxFamilies.MetaPublish,
            ExecutorOperations.InstagramPostContent,
            default
        );

        Assert.Equal(new PublicationStopState(true, false, true), heldState);
        Assert.Equal(new PublicationStopState(false, true, true), unknownState);
        Assert.Equal(new PublicationStopState(false, true, false), unreadable);
    }

    [Fact]
    public async Task TheSettlerPublishesOrFailsAScheduledSlotOnceAndLeavesAnyOtherSlotAlone()
    {
        var store = new InMemoryAgentOperationStore();
        var clock = new FixedClock(PublicationKit.Now);
        var settler = new OperationItemSettler(store, clock);
        var scheduled = Guid.NewGuid();
        var failing = Guid.NewGuid();
        var done = Guid.NewGuid();
        await store.InsertAsync(Item("SCHEDULED", "CUSTOMER_OWNED", 1, 0, scheduled), default);
        await store.InsertAsync(Item("SCHEDULED", "CUSTOMER_OWNED", 1, 0, failing), default);
        await store.InsertAsync(Item("PUBLISHED", "CUSTOMER_OWNED", 1, 0, done), default);
        Task Settle(Guid slot, string state) =>
            settler.SettleAsync(
                new PublicationSettlement(
                    T,
                    R,
                    slot,
                    state,
                    "m1",
                    PublicationKit.Now,
                    new string('a', 64)
                ),
                default
            );

        await Settle(scheduled, PublicationItemStates.Published);
        await Settle(scheduled, PublicationItemStates.PublishFailed);
        await Settle(failing, PublicationItemStates.PublishFailed);
        await Settle(done, PublicationItemStates.PublishFailed);
        await Settle(Guid.NewGuid(), PublicationItemStates.Published);
        await Settle(failing, PublicationItemStates.Scheduled);

        var published = (await store.GetAsync(T, R, scheduled, default))!;
        Assert.Equal("PUBLISHED", published.State);
        Assert.Equal("m1", published.Payload.GetProperty("providerPostId").GetString());
        Assert.Equal(1, published.Payload.GetProperty("contentVersion").GetInt32());
        Assert.Equal(OperationItemSettler.Actor, published.UpdatedBy);
        Assert.Equal("PUBLISH_FAILED", (await store.GetAsync(T, R, failing, default))!.State);
        Assert.Equal("PUBLISHED", (await store.GetAsync(T, R, done, default))!.State);
        var counters = await store.CountersAsync(
            new DateOnly(2026, 12, 1),
            new DateOnly(2026, 12, 31),
            default
        );
        Assert.Equal(
            [OperationMetrics.PublishFailed, OperationMetrics.Published],
            counters.Select(counter => counter.Metric).Order()
        );
    }

    private static (RealWorkPublicationTimeline Timeline, RealWorkTimelineService Real) Timeline()
    {
        var ledger = new InMemoryRealWorkLedger();
        var decisions = new RealWorkDecisionService(
            ledger,
            new RealWorkArtifactService(ledger, TimeProvider.System),
            Mock.Of<IRelationshipConstitutionalGateway>(),
            TimeProvider.System
        );
        var real = new RealWorkTimelineService(ledger, decisions, TimeProvider.System);
        return (new RealWorkPublicationTimeline(real), real);
    }

    private static PublicationTimelineEntry Entry(string state, string? code = null) =>
        new(
            Guid.NewGuid(),
            T,
            R,
            PublicationKit.Item,
            PublicationKit.Artifact,
            PublicationKit.Digest,
            state,
            code,
            "m1",
            PublicationKit.Now
        );

    [Fact]
    public async Task TheReceiptReachesTheOwnersTimelineForFailureAndStopAndIsSkippedForABlockedPost()
    {
        var (timeline, real) = Timeline();

        await timeline.RecordAsync(
            Entry(PublicationStates.Failed, MetaPublishCodes.ContentRejected),
            default
        );
        await timeline.RecordAsync(Entry(PublicationStates.Failed), default);
        await timeline.RecordAsync(
            Entry(PublicationStates.Stopped, PublicationCodes.Stopped),
            default
        );
        await timeline.RecordAsync(
            Entry(PublicationStates.Blocked, PublicationCodes.SandboxOnly),
            default
        );

        var events = real.Read(T, R).Events;
        Assert.Equal(3, events.Count);
        Assert.Contains(
            events,
            value => value.State == "FAILED" && value.ReasonCode == "PROVIDER_REJECTED"
        );
        Assert.Contains(
            events,
            value => value.State == "FAILED" && value.ReasonCode == "UNKNOWN_OUTCOME"
        );
        Assert.Contains(
            events,
            value => value.State == "HALTED" && value.ReasonCode == "EMERGENCY_STOP"
        );
    }

    [Fact]
    public async Task ATimelineWriteThatTheLedgerRefusesNeverChangesThePublicationResult()
    {
        var (timeline, real) = Timeline();

        await timeline.RecordAsync(Entry(PublicationStates.Published), default);
        await timeline.RecordAsync(Entry(PublicationStates.Reconciling, "x"), default);
        await new NoPublicationTimeline().RecordAsync(Entry(PublicationStates.Published), default);

        Assert.Empty(real.Read(T, R).Events);
    }

    [Fact]
    public async Task TheFailClosedDefaultsRefuseAndTheMissingAssetStoreKnowsNoAsset()
    {
        Assert.Null(
            await new UnconfiguredApprovedAssetSource().DescribeAsync(T, R, "asset-1", default)
        );
        await Assert.ThrowsAsync<InvalidOperationException>(() =>
            new UnreadableMetaSandboxSettings().ReadAsync(default)
        );
        Assert.False(
            (
                await new SandboxGuard(
                    new UnreadableMetaSandboxSettings(),
                    new NoAllowLists(),
                    new ClosedSandboxLift()
                ).CheckAsync(SandboxFamilies.MetaPublish, SandboxTargetKinds.Account, "a", default)
            ).Allowed
        );
        Assert.False(
            await new ClosedSandboxLift().AllMetAsync(SandboxFamilies.MetaPublish, default)
        );
    }

    [Fact]
    public async Task TheRegistrationComposesTheWholePipelineAndAnUnapprovedPostIsRefusedThroughIt()
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { ["Publication:Enabled"] = "true" }
            )
            .Build();
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddSingleton(TimeProvider.System);
        services.AddSingleton<IAgentOperationStore, InMemoryAgentOperationStore>();
        services.AddSingleton<IApprovedArtifactLinks>(new Links(null));
        services.AddSingleton<ICustomerConnectionInterface>(new FakeConnections());
        services.AddSingleton(
            new SocialCallLedger(
                Mock.Of<IDbContextFactory<CustomerConnectionsDbContext>>(),
                TimeProvider.System
            )
        );
        services.AddSingleton(Mock.Of<ISecretVault>());
        services.AddSingleton(new SocialPlatformRegistry([]));
        services.AddScoped(_ => new FakeGuard([]) as IPublishEvidenceGuard);
        services.AddScoped(_ => Mock.Of<IPolicyCheckService>());
        services.AddScoped<ApprovalArtifactService>(_ => new Approvals(
            true,
            new ScopeTargetVerdict(true, null)
        ));
        services.AddSingleton(Service(new Switches(false, false)));
        services.AddScoped(_ => Fence(() => throw new InvalidOperationException("db down")));
        services.AddWc217Publication(configuration);
        await using var provider = services.BuildServiceProvider(
            new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = false }
        );
        await using var scope = provider.CreateAsyncScope();

        var publication = scope.ServiceProvider.GetRequiredService<IPublicationService>();
        var chain = scope.ServiceProvider.GetRequiredService<IExecutorPreflight>();
        var outcome = await publication.PublishInstagramAsync(
            new PublicationCommand(
                T,
                R,
                Guid.Empty,
                PublicationKit.Item,
                PublicationKit.Slot,
                1,
                "INSTAGRAM",
                new DateOnly(2026, 12, 11),
                "page-1",
                "Hello",
                default
            ),
            default
        );
        var refused = await chain.RunAsync(PublicationKit.Request(), default);

        Assert.True(publication.Enabled);
        Assert.Equal(PublicationCodes.NotApproved, outcome.Receipt.Code);
        Assert.False(refused.Passed);
        Assert.Contains(
            provider.GetServices<IHostedService>(),
            service => service is ReconciliationWorker
        );
        Assert.IsType<ClosedSandboxLift>(provider.GetRequiredService<ISandboxLiftPrerequisites>());
    }
}
