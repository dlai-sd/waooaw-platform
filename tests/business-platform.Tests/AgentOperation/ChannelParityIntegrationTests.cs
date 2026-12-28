// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R002, R005, R006, R013, R014
// Constitutional basis: C-023, C-049, C-059, C-063

using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AcceptanceSynthetic;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Workbench;
using Waooaw.BusinessPlatform.Tests.AcceptanceSynthetic;
using Waooaw.BusinessPlatform.Tests.ConversationWhatsAppFitness;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.AgentOperation;

internal sealed class FakeCallerFactory(OperationCaller? caller) : IOperationCallerFactory
{
    public Task<OperationCaller?> CreateAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid participantId,
        CancellationToken ct
    ) => Task.FromResult(caller);
}

internal sealed class RecordingSender : IAlertWhatsAppSender
{
    public bool Available => true;
    public List<AlertSendRequest> Sent { get; } = [];

    public Task<bool> SendAsync(AlertSendRequest request, CancellationToken ct)
    {
        Sent.Add(request);
        return Task.FromResult(true);
    }
}

internal sealed class ConsumingAllowance : IProactiveAllowance
{
    public Task<AllowanceOutcome> ConsumeAsync(
        Guid tenantId,
        Guid? relationshipId,
        string idempotencyKey,
        CancellationToken ct
    ) => Task.FromResult(AllowanceOutcome.Consumed);
}

internal sealed class FakePlanSource(OperationPlanSnapshot? snapshot, bool fail = false)
    : IPlanSnapshotSource
{
    public Task<OperationPlanSnapshot> GetAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken ct
    ) =>
        fail
            ? throw new InvalidOperationException("plan unreadable")
            : Task.FromResult(snapshot ?? OperationPlanSnapshot.Unavailable);
}

public sealed class ChannelParityIntegrationTests
{
    private static readonly DateTimeOffset Morning = new(2026, 11, 25, 6, 30, 0, TimeSpan.Zero);

    private static IConfiguration Environment(string name) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { ["IdentityEnvironment:Environment"] = name }
            )
            .Build();

    private sealed class SeederRig
    {
        public Harness Harness { get; } = new(profileGate: true);
        public FakeSyntheticAcceptanceRegistry Registry { get; } = new();
        public ConversationFitnessDbFactory Conversations { get; } =
            new(Guid.NewGuid().ToString("N"));
        public AcceptanceOperationSeeder Seeder { get; }
        public const string Run = "run-2026-12-03-001";

        public SeederRig(string environment = "demo", bool noRelationship = false)
        {
            Registry.TenantRuns[Harness.Tenant] = Run;
            var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
            if (!noRelationship)
            {
                using var db = factory.CreateDbContext();
                db.EmploymentRelationships.Add(
                    new EmploymentRelationship
                    {
                        TenantId = Harness.Tenant,
                        RelationshipId = Harness.Relationship,
                        AgentInstanceId = Guid.NewGuid(),
                        ProfessionalType = "DMA",
                        ProfessionalVersion = "1.0.0",
                        EvaluationIntentId = Guid.NewGuid(),
                        InitiatingParticipantId = Guid.NewGuid(),
                        State = EmploymentRelationshipState.Active,
                        StateVersion = 3,
                    }
                );
                db.SaveChanges();
            }
            Seeder = new AcceptanceOperationSeeder(
                Registry,
                new EmploymentRelationshipService(
                    factory,
                    new RecordingRelationshipConstitutionalGateway(),
                    NullLogger<EmploymentRelationshipService>.Instance
                ),
                Harness.Service,
                Conversations,
                Environment(environment)
            );
        }

        public SeedOperationRequest Request(
            IReadOnlyList<string>? labels,
            IReadOnlyList<SeedPlanItem>? items
        ) => new(Harness.Relationship, labels, items);
    }

    [Fact]
    public async Task SeedingConfirmsTheProfileAndStoresANumberedPlanWithASyntheticOrigin()
    {
        var rig = new SeederRig();

        var result = await rig.Seeder.SeedAsync(
            SeederRig.Run,
            rig.Request(
                ["Dental clinic"],
                [
                    new SeedPlanItem("s1", "CONTENT", null, "Festival post", "Happy festival."),
                    new SeedPlanItem("s2", "PLAN_NODE", null, "January plan", null),
                ]
            ),
            CancellationToken.None
        );

        // The seed fills every required field of the shared list, so the profile reaches READY from one title.
        Assert.Equal(
            ProfileFieldCatalog.Fields.Count(field => field.Required),
            result.LabelsConfirmed
        );
        Assert.Equal(2, result.ItemsStored);
        Assert.Equal([1, 2], result.Items.Select(item => item.Number));
        var content = (
            await rig.Harness.Service.ListAsync(
                rig.Harness.Caller,
                "CONTENT",
                CancellationToken.None
            )
        ).Single();
        Assert.Equal($"SYNTHETIC:{SeederRig.Run}", content.SourceRef);
    }

    [Fact]
    public async Task SeedingAPlanBeforeTheProfileIsConfirmedIsRefusedAndNothingIsStored()
    {
        var rig = new SeederRig();

        var failure = await Assert.ThrowsAsync<AcceptanceSeedException>(() =>
            rig.Seeder.SeedAsync(
                SeederRig.Run,
                rig.Request(null, [new SeedPlanItem("s1", "CONTENT", null, "Festival post", null)]),
                CancellationToken.None
            )
        );

        Assert.Equal(409, failure.Status);
        Assert.StartsWith("ACCEPTANCE_SEED_REFUSED_", failure.Code);
        Assert.Empty(
            await rig.Harness.Service.ListAsync(
                rig.Harness.Caller,
                "CONTENT",
                CancellationToken.None
            )
        );
    }

    [Fact]
    public async Task SeedingBeforeTheProfileIsConfirmedCanBeAskedToReportTheGateInsteadOfAnError()
    {
        var rig = new SeederRig();

        var result = await rig.Seeder.SeedAsync(
            SeederRig.Run,
            rig.Request(null, [new SeedPlanItem("s1", "CONTENT", null, "Festival post", null)]) with
            {
                ExpectProfileGate = true,
            },
            CancellationToken.None
        );

        Assert.Equal(0, result.ItemsStored);
        Assert.Empty(
            await rig.Harness.Service.ListAsync(
                rig.Harness.Caller,
                "CONTENT",
                CancellationToken.None
            )
        );
    }

    [Theory]
    [InlineData("uat", 404, "ACCEPTANCE_OPERATION_SEED_DISABLED")]
    [InlineData("prod", 404, "ACCEPTANCE_OPERATION_SEED_DISABLED")]
    public async Task SeedingAndReadingAreAbsentOutsideLocalAndDemo(
        string environment,
        int status,
        string code
    )
    {
        var rig = new SeederRig(environment);

        var seed = await Assert.ThrowsAsync<AcceptanceSeedException>(() =>
            rig.Seeder.SeedAsync(SeederRig.Run, rig.Request(["x"], null), CancellationToken.None)
        );
        var read = await Assert.ThrowsAsync<AcceptanceSeedException>(() =>
            rig.Seeder.ReadOutboundAsync(SeederRig.Run, Harness.Tenant, 5, CancellationToken.None)
        );

        Assert.Equal((status, code), (seed.Status, seed.Code));
        Assert.Equal((status, code), (read.Status, read.Code));
    }

    [Fact]
    public async Task ARealCustomerTenantOrAnotherRunsTenantIsNeverSeededOrRead()
    {
        var rig = new SeederRig();
        rig.Registry.TenantRuns.Clear();

        var unlabelled = await Assert.ThrowsAsync<AcceptanceSeedException>(() =>
            rig.Seeder.SeedAsync(SeederRig.Run, rig.Request(["x"], null), CancellationToken.None)
        );
        rig.Registry.TenantRuns[Harness.Tenant] = "run-2026-12-03-999";
        var elsewhere = await Assert.ThrowsAsync<AcceptanceSeedException>(() =>
            rig.Seeder.ReadOutboundAsync(SeederRig.Run, Harness.Tenant, 5, CancellationToken.None)
        );

        Assert.Equal(403, unlabelled.Status);
        Assert.Equal(403, elsewhere.Status);
    }

    [Fact]
    public async Task SeedingRefusesAnUnknownRelationshipTooManyItemsAndAnUnknownKind()
    {
        var unknown = new SeederRig(noRelationship: true);
        var rig = new SeederRig();
        var tooMany = Enumerable
            .Range(1, AcceptanceOperationSeeder.MaximumItems + 1)
            .Select(index => new SeedPlanItem($"k{index}", "CONTENT", null, $"Post {index}", null))
            .ToArray();

        var noRole = await Assert.ThrowsAsync<AcceptanceSeedException>(() =>
            unknown.Seeder.SeedAsync(
                SeederRig.Run,
                unknown.Request(["x"], null),
                CancellationToken.None
            )
        );
        var many = await Assert.ThrowsAsync<AcceptanceSeedException>(() =>
            rig.Seeder.SeedAsync(SeederRig.Run, rig.Request(["x"], tooMany), CancellationToken.None)
        );
        var kind = await Assert.ThrowsAsync<AcceptanceSeedException>(() =>
            rig.Seeder.SeedAsync(
                SeederRig.Run,
                rig.Request(["x"], [new SeedPlanItem("k", "GOAL", null, "A goal", null)]),
                CancellationToken.None
            )
        );

        Assert.Equal(403, noRole.Status);
        Assert.Equal(400, many.Status);
        Assert.Equal(400, kind.Status);
    }

    [Fact]
    public async Task SeedingRefusesAnAgentThatDeclaresNoOperation()
    {
        var rig = new SeederRig();
        rig.Harness.Relationships.Value = new OperationRelationship(
            "TEST_PROFESSIONAL",
            false,
            null
        );

        var failure = await Assert.ThrowsAsync<AcceptanceSeedException>(() =>
            rig.Seeder.SeedAsync(SeederRig.Run, rig.Request(["x"], null), CancellationToken.None)
        );

        Assert.Equal(409, failure.Status);
    }

    [Fact]
    public async Task OnlyTheRecordedWhatsAppRepliesAreReadOldestFirstAndABadBodyReadsAsEmpty()
    {
        var rig = new SeederRig();
        await using (var db = rig.Conversations.CreateDbContext())
        {
            ConversationMessage Row(long sequence, string actor, string channel, string content) =>
                new()
                {
                    Environment = "test",
                    TenantId = Harness.Tenant,
                    ConversationId = Guid.NewGuid(),
                    RelationshipId = Harness.Relationship,
                    Sequence = sequence,
                    Actor = actor,
                    Channel = channel,
                    ContentJson = content,
                };
            db.Messages.AddRange(
                Row(3, "SYSTEM", "WHATSAPP", "[{\"text\":\"second reply\"}]"),
                Row(2, "PROFESSIONAL", "WHATSAPP", "[{\"text\":\"first reply\"},{\"kind\":\"x\"}]"),
                Row(4, "CUSTOMER", "WHATSAPP", "[{\"text\":\"customer words\"}]"),
                Row(5, "SYSTEM", "WEB", "[{\"text\":\"portal only\"}]"),
                Row(6, "SYSTEM", "WHATSAPP", "not json"),
                Row(
                    7,
                    "SYSTEM",
                    "WHATSAPP",
                    "[{\"SchemaVersion\":\"1.0\",\"Text\":\"stored reply\"}]"
                )
            );
            await db.SaveChangesAsync();
        }

        var all = await rig.Seeder.ReadOutboundAsync(
            SeederRig.Run,
            Harness.Tenant,
            20,
            CancellationToken.None
        );
        var newest = await rig.Seeder.ReadOutboundAsync(
            SeederRig.Run,
            Harness.Tenant,
            1,
            CancellationToken.None
        );

        Assert.Equal(
            ["first reply", "second reply", "", "stored reply"],
            all.Select(message => message.Text)
        );
        Assert.Equal([2L, 3L, 6L, 7L], all.Select(message => message.Sequence));
        Assert.Equal([7L], newest.Select(message => message.Sequence));
    }

    [Fact]
    public async Task ThePlanSnapshotSourceReadsThroughTheCallerFactoryAndNeverThrowsForAMissingRole()
    {
        var rig = new SeederRig();
        await rig.Harness.ReadyAsync();
        await rig.Harness.ProposeOneAsync(Harness.Content("a"));
        var services = new ServiceCollection()
            .AddSingleton<IOperationCallerFactory>(new FakeCallerFactory(rig.Harness.Caller))
            .AddSingleton(rig.Harness.Service)
            .BuildServiceProvider();
        var empty = new ServiceCollection()
            .AddSingleton<IOperationCallerFactory>(new FakeCallerFactory(null))
            .BuildServiceProvider();
        var on = Options.Create(new WorkbenchOptions { Enabled = true });

        var snapshot = await new OperationPlanSnapshotSource(services, on).GetAsync(
            Harness.Tenant,
            rig.Harness.Caller.ParticipantId,
            Harness.Relationship,
            CancellationToken.None
        );
        var noRole = await new OperationPlanSnapshotSource(empty, on).GetAsync(
            Harness.Tenant,
            Guid.NewGuid(),
            Harness.Relationship,
            CancellationToken.None
        );
        var off = await new OperationPlanSnapshotSource(
            services,
            Options.Create(new WorkbenchOptions { Enabled = false })
        ).GetAsync(
            Harness.Tenant,
            rig.Harness.Caller.ParticipantId,
            Harness.Relationship,
            CancellationToken.None
        );

        Assert.True(snapshot.Available);
        Assert.Equal(1, snapshot.WaitingCount);
        Assert.False(noRole.Available);
        Assert.False(off.Available);
    }

    private sealed class AlertRig
    {
        public InMemoryEmploymentRelationshipFactory Factory { get; } =
            new(Guid.NewGuid().ToString("N"));
        public FixedClock Clock { get; } = new(Morning);
        public RecordingSender Sender { get; } = new();
        public PolicyOperationAlertSink Sink { get; }
        public static readonly Guid Tenant = Guid.Parse("33333333-3333-3333-3333-333333333333");
        public static readonly Guid Relationship = Guid.Parse(
            "44444444-4444-4444-4444-444444444444"
        );

        public AlertRig(bool gateOpen, bool withFactory = true)
        {
            var policy = new AlertPolicyService(
                Factory,
                Options.Create(new AlertDeliveryOptions { ProactiveWhatsAppEnabled = gateOpen }),
                new ConsumingAllowance(),
                Sender,
                Clock
            );
            Sink = new PolicyOperationAlertSink(policy, withFactory ? Factory : null, Clock);
        }

        public async Task ContactAsync(DateTimeOffset lastInbound, bool optedOut = false)
        {
            await using var db = Factory.CreateDbContext();
            db.WhatsAppJourneyContacts.Add(
                new WhatsAppJourneyContact
                {
                    TenantId = Tenant,
                    PhoneHmac = Guid.NewGuid().ToString("N"),
                    OptedInAt = lastInbound.AddDays(-5),
                    OptedOutAt = optedOut ? lastInbound : null,
                    LastInboundAt = lastInbound,
                }
            );
            await db.SaveChangesAsync();
        }

        public Task RaiseAsync() =>
            Sink.RaiseAsync(
                Tenant,
                Relationship,
                AgentOperationService.PlanAwaitingApprovalSignal,
                "HIGH",
                "2026-11-25",
                "Your plan has items waiting for your approval.",
                CancellationToken.None,
                "RELATIONSHIP",
                "OPERATIONS"
            );

        public async Task<string?> DecisionAsync()
        {
            await using var db = Factory.CreateDbContext();
            return (await db.CustomerAlerts.SingleAsync()).WhatsAppDecision;
        }
    }

    [Fact]
    public async Task WithoutAWhatsAppContactTheAlertStaysInThePortalForWantOfConsent()
    {
        var rig = new AlertRig(gateOpen: true);

        await rig.RaiseAsync();

        Assert.Equal(WhatsAppDecisions.NoConsent, await rig.DecisionAsync());
        Assert.Empty(rig.Sender.Sent);
    }

    [Fact]
    public async Task AReceivedStopKeepsTheAlertInThePortal()
    {
        var rig = new AlertRig(gateOpen: true);
        await rig.ContactAsync(Morning.AddHours(-1), optedOut: true);

        await rig.RaiseAsync();

        Assert.Equal(WhatsAppDecisions.StopReceived, await rig.DecisionAsync());
    }

    [Fact]
    public async Task WithConsentButTheProactiveGateClosedTheDecisionNamesTheGate()
    {
        var rig = new AlertRig(gateOpen: false);
        await rig.ContactAsync(Morning.AddHours(-1));

        await rig.RaiseAsync();

        Assert.Equal(WhatsAppDecisions.GateClosed, await rig.DecisionAsync());
    }

    [Theory]
    [InlineData(-1, false)]
    [InlineData(-72, true)]
    public async Task AnOpenGateSendsAndTellsTheSenderWhetherTheServiceWindowIsClosed(
        int hoursSinceInbound,
        bool needsTemplate
    )
    {
        var rig = new AlertRig(gateOpen: true);
        await rig.ContactAsync(Morning.AddHours(hoursSinceInbound));

        await rig.RaiseAsync();

        Assert.Equal(WhatsAppDecisions.Send, await rig.DecisionAsync());
        Assert.Equal(needsTemplate, rig.Sender.Sent.Single().RequiresTemplate);
    }

    [Fact]
    public async Task ASinkWithoutAContactStoreAlwaysKeepsTheAlertInThePortal()
    {
        var rig = new AlertRig(gateOpen: true, withFactory: false);

        await rig.RaiseAsync();

        Assert.Equal(WhatsAppDecisions.NoConsent, await rig.DecisionAsync());
    }

    private sealed class ConversationRig
    {
        public static readonly Guid Tenant = Guid.Parse("55555555-5555-5555-5555-555555555555");
        public static readonly Guid Relationship = Guid.Parse(
            "66666666-6666-6666-6666-666666666666"
        );
        public static readonly Guid Participant = Guid.Parse(
            "77777777-7777-7777-7777-777777777777"
        );
        public InMemoryEmploymentRelationshipFactory Relationships { get; } =
            new(Guid.NewGuid().ToString("N"));
        public ConversationFitnessDbFactory Conversations { get; } =
            new(Guid.NewGuid().ToString("N"));
        public ConversationalEmploymentService Employment { get; } = new();
        public FixedClock Clock { get; } = new(Morning);
        public ConversationContextProfileService Profile { get; private set; } = null!;
        public ConversationOperationNotice Notice { get; private set; } = null!;

        public async Task StartAsync(IPlanSnapshotSource? plan, bool withParticipant = true)
        {
            await using (var db = Relationships.CreateDbContext())
            {
                db.EmploymentRelationships.Add(
                    new EmploymentRelationship
                    {
                        TenantId = Tenant,
                        RelationshipId = Relationship,
                        AgentInstanceId = Guid.NewGuid(),
                        ProfessionalType = "DMA",
                        ProfessionalVersion = "1.0.0",
                        EvaluationIntentId = Guid.NewGuid(),
                        InitiatingParticipantId = Participant,
                        State = EmploymentRelationshipState.Active,
                        StateVersion = 3,
                    }
                );
                if (withParticipant)
                    db.RelationshipParticipants.Add(
                        new RelationshipParticipant
                        {
                            TenantId = Tenant,
                            RelationshipId = Relationship,
                            ParticipantId = Participant,
                            Role = RelationshipParticipantRole.Employer,
                            BoundEvidenceId = Guid.NewGuid(),
                        }
                    );
                await db.SaveChangesAsync();
            }
            Employment.RegisterWorkspace(
                Wc120FitnessContext.Workspace(Tenant, Relationship, "workspace-1")
            );
            var options = Options.Create(
                new Wc120ConversationOptions
                {
                    Enabled = true,
                    Environment = "test",
                    PolicyVersion = "policy-1",
                    InstitutionalPolicyVersion = "constitution-1",
                    InteractionPolicyVersion = "interaction-1",
                    ChannelRenderingPolicyVersion = "rendering-1",
                }
            );
            Profile = new ConversationContextProfileService(
                Conversations,
                Relationships,
                Employment,
                options,
                plan
            );
            Notice = new ConversationOperationNotice(
                Relationships,
                new ConversationOutboundContributionService(
                    Conversations,
                    Profile,
                    new ConversationStopFence(Conversations, options),
                    options
                ),
                Clock,
                NullLogger<ConversationOperationNotice>.Instance
            );
        }

        public async Task<List<ConversationMessage>> MessagesAsync()
        {
            await using var db = Conversations.CreateDbContext();
            return await db.Messages.AsNoTracking().ToListAsync();
        }
    }

    [Fact]
    public async Task ANoticeIsPostedIntoTheSharedConversationOnceForAKeyAndCarriesThePlanSourceVersion()
    {
        var rig = new ConversationRig();
        var snapshot = OperationPlanRules.Build([], profileReady: false, stopped: false);
        await rig.StartAsync(new FakePlanSource(snapshot));

        await rig.Notice.PostOnceAsync(
            ConversationRig.Tenant,
            ConversationRig.Relationship,
            "I am waiting for your business profile.",
            "profile-gate:2026-11-25",
            CancellationToken.None
        );
        await rig.Notice.PostOnceAsync(
            ConversationRig.Tenant,
            ConversationRig.Relationship,
            "I am waiting for your business profile.",
            "profile-gate:2026-11-25",
            CancellationToken.None
        );
        await rig.Notice.PostOnceAsync(
            ConversationRig.Tenant,
            ConversationRig.Relationship,
            "I am waiting for your business profile.",
            "profile-gate:2026-11-26",
            CancellationToken.None
        );

        var messages = await rig.MessagesAsync();
        Assert.Equal(2, messages.Count);
        Assert.All(messages, message => Assert.Equal("WEB", message.Channel));
        Assert.All(messages, message => Assert.Equal("NOT_REQUIRED", message.DeliveryState));
        Assert.All(
            messages,
            message => Assert.Contains("OPERATION_PLAN", message.InteractionContextJson)
        );
    }

    [Fact]
    public async Task APlatformNoticeIsPlatformAuthoredFixedWordsPostedOncePerKeyAndTracedToItsCatalogueRow()
    {
        var rig = new ConversationRig();
        await rig.StartAsync(null);
        var notices = new Waooaw.BusinessPlatform.Services.PlatformNotices.PlatformNoticeService(
            rig.Notice,
            NullLogger<Waooaw.BusinessPlatform.Services.PlatformNotices.PlatformNoticeService>.Instance
        );
        const string kind = Waooaw
            .BusinessPlatform
            .Services
            .PlatformNotices
            .PlatformNoticeKinds
            .AllowanceExhausted;

        Assert.True(
            await notices.PostOnceAsync(
                ConversationRig.Tenant,
                ConversationRig.Relationship,
                kind,
                "2026-12-28",
                CancellationToken.None
            )
        );
        Assert.True(
            await notices.PostOnceAsync(
                ConversationRig.Tenant,
                ConversationRig.Relationship,
                kind,
                "2026-12-28",
                CancellationToken.None
            )
        );
        Assert.True(
            await notices.PostOnceAsync(
                ConversationRig.Tenant,
                ConversationRig.Relationship,
                kind,
                "2026-12-29",
                CancellationToken.None
            )
        );
        Assert.False(
            await notices.PostOnceAsync(
                ConversationRig.Tenant,
                ConversationRig.Relationship,
                "NOT_A_NOTICE",
                "2026-12-28",
                CancellationToken.None
            )
        );

        var messages = await rig.MessagesAsync();
        Assert.Equal(2, messages.Count);
        Assert.All(messages, message => Assert.Equal("SYSTEM", message.Actor));
        Assert.All(messages, message => Assert.Equal("DISCLOSE_LIMITATION", message.DialogueAct));
        var expected =
            Waooaw.BusinessPlatform.Services.PlatformNotices.PlatformNoticeCatalogue.Find(kind)!;
        Assert.All(messages, message => Assert.Contains(expected.Text[..40], message.ContentJson));
        Assert.DoesNotContain(
            messages,
            message => message.ContentJson.Contains("unit", StringComparison.OrdinalIgnoreCase)
        );
    }

    [Fact]
    public async Task ANoticeNeverBreaksTheCallerWhenNobodyCanReceiveIt()
    {
        var rig = new ConversationRig();
        await rig.StartAsync(null, withParticipant: false);

        await rig.Notice.PostOnceAsync(
            ConversationRig.Tenant,
            ConversationRig.Relationship,
            "text",
            "key",
            CancellationToken.None
        );
        await rig.Notice.PostOnceAsync(
            ConversationRig.Tenant,
            Guid.NewGuid(),
            "text",
            "key-2",
            CancellationToken.None
        );

        Assert.Empty(await rig.MessagesAsync());
    }

    [Fact]
    public async Task TheContextProfileCarriesOneBoundedPlanItemAndSurvivesAnUnreadablePlan()
    {
        var withPlan = new ConversationRig();
        var snapshot = OperationPlanRules.Build([], profileReady: true, stopped: false);
        await withPlan.StartAsync(new FakePlanSource(snapshot));
        var broken = new ConversationRig();
        await broken.StartAsync(new FakePlanSource(null, fail: true));
        var absent = new ConversationRig();
        await absent.StartAsync(new FakePlanSource(null));

        var profile = await withPlan.Profile.GetProfileAsync(
            ConversationRig.Tenant,
            ConversationRig.Participant,
            ConversationRig.Relationship,
            CancellationToken.None
        );
        var fallback = await broken.Profile.GetProfileAsync(
            ConversationRig.Tenant,
            ConversationRig.Participant,
            ConversationRig.Relationship,
            CancellationToken.None
        );
        var none = await absent.Profile.GetProfileAsync(
            ConversationRig.Tenant,
            ConversationRig.Participant,
            ConversationRig.Relationship,
            CancellationToken.None
        );

        var item = Assert.Single(
            profile.Items,
            value => value.FactType == "OPERATION_PLAN_SNAPSHOT"
        );
        Assert.Equal("CURRENT", item.Status);
        Assert.Equal(snapshot.Version, item.SourceVersion);
        Assert.True(item.Value.GetProperty("profileReady").GetBoolean());
        Assert.DoesNotContain(fallback.Items, value => value.FactType == "OPERATION_PLAN_SNAPSHOT");
        Assert.DoesNotContain(none.Items, value => value.FactType == "OPERATION_PLAN_SNAPSHOT");
    }

    [Fact]
    public void AnEvidenceActorRoundTripsThroughTheJsonShapeTheWebReads()
    {
        var item = JsonSerializer.SerializeToElement(
            new ItemView(
                Guid.NewGuid(),
                "CONTENT",
                null,
                null,
                null,
                "t",
                null,
                null,
                null,
                "APPROVED",
                "APPROVED_VERSION",
                2,
                2,
                true,
                false,
                "AGENT",
                null,
                null,
                null,
                null,
                null,
                JsonSerializer.SerializeToElement(new { }),
                Morning,
                "WHATSAPP"
            ),
            new JsonSerializerOptions(JsonSerializerDefaults.Web)
        );

        Assert.Equal("WHATSAPP", item.GetProperty("updatedChannel").GetString());
    }
}
