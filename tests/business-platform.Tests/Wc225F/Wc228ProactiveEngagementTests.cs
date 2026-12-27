// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 2 (S2: proactive engagement: context route, preferences, in-app engagement alert and record)
// Constitutional basis: C-059, ADR-046

using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Options;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc228ProactiveEngagementTests(OwnerGatewayIdentityFixture fixture)
    : IClassFixture<OwnerGatewayIdentityFixture>,
        IDisposable
{
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);
    private static readonly DateTimeOffset Now = new(2026, 12, 10, 6, 30, 0, TimeSpan.Zero);
    private static readonly Guid Tenant = Wc225Kit.TenantA;
    private static readonly Guid Rel1 = Wc225Kit.Rel1;
    private static readonly Guid Rel2 = Wc225Kit.Rel2;

    private readonly X509Certificate2 _peer = X509Certificate2.CreateFromPem(
        File.ReadAllText(
            Path.Combine(
                fixture.CredentialsPath,
                "workloads",
                "professional-runtime",
                "tls-cert.pem"
            )
        )
    );

    private readonly InMemoryEmploymentRelationshipFactory _db = new(Guid.NewGuid().ToString("N"));
    private readonly InMemoryContextFactStore _facts = new();
    private readonly Wc225Clock _clock = new(Now);

    private IConfiguration Config(bool engagement = true, bool scheduler = true) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = fixture.CredentialsPath,
                    [EngagementSwitches.Enabled] = engagement ? "true" : null,
                    [SchedulerOptions.EnabledKey] = scheduler ? "true" : null,
                    [MemorySwitches.ContextRead] = "true",
                }
            )
            .Build();

    private AgentDeclaredAlertService Alerts(bool engagement = true)
    {
        var languages = new UnknownOwnerLanguageSource();
        var time = new Mock<TimeProvider>();
        time.Setup(value => value.GetUtcNow()).Returns(Now);
        return new AgentDeclaredAlertService(
            new AlertPolicyService(
                _db,
                Options.Create(new AlertDeliveryOptions()),
                new UnavailableProactiveAllowance(),
                new ClosedAlertWhatsAppSender(),
                time.Object
            ),
            new ApprovalDigestBuilder(Mock.Of<IApprovalDigestSource>(), languages),
            languages,
            _db,
            Options.Create(new AgentDeclaredAlertOptions()),
            time.Object,
            Config(engagement),
            new ContextFactWriter(_facts, _clock)
        );
    }

    private EngagementPreferenceService Preferences() =>
        new(new ContextFactWriter(_facts, _clock), _facts, _clock);

    private EngagementContextService ContextService(IConfiguration configuration)
    {
        var items = new InMemoryAgentOperationStore();
        var reader = new ContextReadService(
            _facts,
            new Wc213FakeObserved(),
            items,
            new FakeConnections(),
            new Wc225SilentDenials(),
            _clock
        );
        return new EngagementContextService(
            new ContextSnapshotBuilder(reader, configuration, _clock),
            Preferences(),
            new EngagementRecordReader(_db, _facts, _clock),
            new ImprovementLedgerService(
                new InMemoryLedgerStore(),
                new OperationGoalBaselineSource(items),
                new Wc225SilentDenials(),
                _clock
            ),
            configuration
        );
    }

    private static JsonElement Declaration(
        Guid? relationship = null,
        string key = "0123456789abcdef01234567",
        string state = "IN_PROGRESS",
        string body = "Your enquiries goal has a new result. Want to look at it together?",
        object? extra = null
    )
    {
        var node = JsonSerializer
            .SerializeToNode(
                new Dictionary<string, object?>
                {
                    ["schemaVersion"] = "1.0",
                    ["tenantId"] = Tenant,
                    ["relationshipId"] = relationship ?? Rel1,
                    ["source"] = "GOAL_ENGAGEMENT",
                    ["signal"] = "NUDGE",
                    ["severity"] = "INFO",
                    ["period"] = key,
                    ["goalRef"] = "fact_goal_one",
                    ["state"] = state,
                    ["nextKind"] = "PROPOSE_SKILL",
                    ["nextSkill"] = "SKILL_ONE",
                    ["evidenceValue"] = "9",
                    ["body"] = body,
                },
                Web
            )!
            .AsObject();
        if (extra is not null)
            foreach (var pair in JsonSerializer.SerializeToNode(extra, Web)!.AsObject())
                node[pair.Key] = pair.Value?.DeepClone();
        return JsonSerializer.SerializeToElement(node, Web);
    }

    private Task<DeclareAlertResult> DeclareAsync(
        JsonElement body,
        AgentDeclaredAlertService? service = null
    ) =>
        (service ?? Alerts()).DeclareGoalEngagementAsync(GoalEngagementParser.Parse(body), default);

    private async Task<List<CustomerAlert>> AlertRowsAsync(Guid? relationship = null)
    {
        await using var db = _db.CreateDbContext();
        return await db
            .CustomerAlerts.Where(alert => alert.RelationshipId == (relationship ?? Rel1))
            .ToListAsync();
    }

    // ---- the engagement alert --------------------------------------------------------------------------------------------------------

    [Fact]
    public async Task AGoalEngagementAlertIsInAppOnlyAndNeverChoosesWhatsAppOrAnotherChannel()
    {
        var result = await DeclareAsync(Declaration());

        Assert.Equal(["portal"], result.Channels);
        Assert.Equal(WhatsAppDecisions.ClassNotEligible, result.WhatsAppDecision);
        var alert = Assert.Single(await AlertRowsAsync());
        Assert.Equal(AlertSources.AgentDeclared, alert.Source);
        Assert.Equal("NUDGE", alert.Category);
        Assert.Equal("fact_goal_one", alert.DestinationSubjectId);
        Assert.Equal($"ge:{Rel1:N}:0123456789abcdef01234567", alert.DedupKey);
        await using var db = _db.CreateDbContext();
        Assert.All(
            db.AlertDeliveries,
            delivery => Assert.Equal(AlertChannels.Portal, delivery.Channel)
        );
    }

    [Fact]
    public async Task TheSameEngagementKeyRaisesOneAlertAndTheReplayIsDeduplicated()
    {
        var first = await DeclareAsync(Declaration());
        var replay = await DeclareAsync(Declaration());

        Assert.False(first.Deduplicated);
        Assert.True(replay.Deduplicated);
        Assert.Equal(first.AlertId, replay.AlertId);
        Assert.Single(await AlertRowsAsync());
        Assert.Single(
            await new EngagementRecordReader(_db, _facts, _clock).ReadAsync(Tenant, Rel1, default)
        );
    }

    [Fact]
    public async Task AMutedNudgeCategoryWritesNothing()
    {
        await using (var seed = _db.CreateDbContext())
        {
            seed.AlertCategoryMutes.Add(
                new AlertCategoryMute
                {
                    TenantId = Tenant,
                    Category = "NUDGE",
                    Muted = true,
                }
            );
            await seed.SaveChangesAsync();
        }

        var result = await DeclareAsync(Declaration());

        Assert.Null(result.AlertId);
        Assert.Empty(result.Channels);
        Assert.Equal(WhatsAppDecisions.Muted, result.WhatsAppDecision);
        Assert.Empty(await AlertRowsAsync());
    }

    [Fact]
    public async Task CancellingNudgesClosesTheUnreadEngagementAlertsOfThisRelationshipOnly()
    {
        await DeclareAsync(Declaration());
        await DeclareAsync(Declaration(Rel2, "fedcba9876543210fedcba98"));

        var closed = await Alerts().CancelNudgesAsync(Tenant, Rel1, default);

        Assert.Equal(1, closed);
        Assert.Equal("ACKNOWLEDGED", Assert.Single(await AlertRowsAsync()).ReadState);
        Assert.Equal("UNREAD", Assert.Single(await AlertRowsAsync(Rel2)).ReadState);
    }

    [Fact]
    public async Task WithTheSwitchOffNothingIsDeclared()
    {
        var error = await Assert.ThrowsAsync<AlertDeclarationException>(() =>
            DeclareAsync(Declaration(), Alerts(engagement: false))
        );

        Assert.Equal("not_enabled", error.Code);
        Assert.Empty(await AlertRowsAsync());
    }

    [Theory]
    [InlineData("channels", new[] { "whatsapp" })]
    [InlineData("class", "FLOOR")]
    [InlineData("unknown", "x")]
    public void ADeclarationThatNamesAChannelClassOrUnknownFieldIsRefused(string name, object value)
    {
        var body = Declaration(extra: new Dictionary<string, object> { [name] = value });

        Assert.Throws<AlertDeclarationException>(() => GoalEngagementParser.Parse(body));
    }

    // ---- the engagement record -------------------------------------------------------------------------------------------------------

    [Fact]
    public async Task TheRecordIsDerivedFromThisRelationshipsEngagementAlertsOnly()
    {
        await DeclareAsync(Declaration());
        await DeclareAsync(Declaration(Rel2, "fedcba9876543210fedcba98", "BLOCKED"));
        await using (var other = _db.CreateDbContext())
        {
            other.CustomerAlerts.Add(
                new CustomerAlert
                {
                    TenantId = Tenant,
                    RelationshipId = Rel1,
                    Source = AlertSources.AgentDeclared,
                    Category = "NUDGE",
                    DedupKey = "unrelated",
                }
            );
            await other.SaveChangesAsync();
        }
        var reader = new EngagementRecordReader(_db, _facts, _clock);

        var entry = Assert.Single(await reader.ReadAsync(Tenant, Rel1, default));

        Assert.Equal("0123456789abcdef01234567", entry.Key);
        Assert.Equal("fact_goal_one", entry.GoalId);
        Assert.Equal(Now, entry.At);
        Assert.Equal(
            ("IN_PROGRESS", "PROPOSE_SKILL", "SKILL_ONE", "9"),
            (entry.State, entry.NextKind, entry.NextSkill, entry.EvidenceValue)
        );
        Assert.Equal("BLOCKED", Assert.Single(await reader.ReadAsync(Tenant, Rel2, default)).State);
        Assert.Empty(await reader.ReadAsync(Wc225Kit.TenantB, Rel1, default));
    }

    [Fact]
    public async Task TheEngagementDetailIsNeverServedAsAFactToTheReasoner()
    {
        await DeclareAsync(Declaration());
        var reader = new ContextReadService(
            _facts,
            new Wc213FakeObserved(),
            new InMemoryAgentOperationStore(),
            new FakeConnections(),
            new Wc225SilentDenials(),
            _clock
        );

        var read = await reader.ReadAsync(
            new ContextScope(Tenant, Rel1),
            Rel1,
            [ContextKinds.Facts],
            default
        );

        Assert.Empty(read.Kinds[ContextKinds.Facts]);
    }

    // ---- the preferences -------------------------------------------------------------------------------------------------------------

    [Fact]
    public async Task WithNoPreferencesEngagementIsOffAndAnOwnerSetValueIsServedAndRetractable()
    {
        var preferences = Preferences();
        Assert.Equal(
            "{\"enabled\":false}",
            JsonSerializer.Serialize(
                await preferences.ReadAsync(Tenant, Rel1, default),
                EngagementPreferenceService.Web
            )
        );

        await preferences.SetAsync(
            Tenant,
            Rel1,
            JsonSerializer.SerializeToElement(
                new
                {
                    enabled = true,
                    minimumHours = 48,
                    maximumPerWeek = 2,
                    quietFrom = 21,
                    quietTo = 8,
                }
            ),
            default
        );

        var set = await preferences.ReadAsync(Tenant, Rel1, default);
        Assert.Equal(new EngagementPreferences(true, null, null, 48, 2, 21, 8), set);
        Assert.False((await preferences.ReadAsync(Tenant, Rel2, default)).Enabled);
        Assert.False((await preferences.ReadAsync(Wc225Kit.TenantB, Rel1, default)).Enabled);

        var memory = new OwnerMemoryService(new ContextFactWriter(_facts, _clock), _facts, _clock);
        await memory.RetractAsync(Tenant, Rel1, EngagementPreferenceService.Key, default);

        Assert.False((await preferences.ReadAsync(Tenant, Rel1, default)).Enabled);
    }

    [Theory]
    [InlineData("{\"enabled\":true,\"minimumHours\":0}")]
    [InlineData("{\"enabled\":true,\"minimumHours\":721}")]
    [InlineData("{\"enabled\":true,\"maximumPerWeek\":15}")]
    [InlineData("{\"enabled\":true,\"maximumPerWeek\":-1}")]
    [InlineData("{\"enabled\":true,\"quietFrom\":24,\"quietTo\":8}")]
    [InlineData("{\"enabled\":true,\"quietFrom\":21}")]
    [InlineData("{\"minimumHours\":24}")]
    [InlineData("{\"enabled\":\"yes\"}")]
    [InlineData("{\"enabled\":true,\"channel\":\"whatsapp\"}")]
    public async Task APreferenceOutOfBoundsOrUnknownIsRefusedAndStoresNothing(string json)
    {
        var error = await Assert.ThrowsAsync<ContextRequestException>(() =>
            Preferences().SetAsync(Tenant, Rel1, JsonDocument.Parse(json).RootElement, default)
        );

        Assert.Equal("engagement_preferences_invalid", error.Code);
        Assert.Empty(await _facts.ListAsync(Tenant, Rel1, Now, default));
    }

    [Fact]
    public async Task AnAgentCannotWriteThePreferenceKeyAndTheOwnerCorrectionPathCannotEitherDirectly()
    {
        var writer = new ContextFactWriter(_facts, _clock);
        var value = JsonSerializer.SerializeToElement(new { enabled = true });

        await Assert.ThrowsAsync<ContextRequestException>(() =>
            writer.RecordAsync(
                ContextWriter.Agent,
                new ContextScope(Tenant, Rel1),
                EngagementPreferenceService.Key,
                ContextProvenance.Said,
                value,
                "agent:x"
            )
        );
        await Preferences().SetAsync(Tenant, Rel1, value, default);
        var memory = new OwnerMemoryService(writer, _facts, _clock);
        var error = await Assert.ThrowsAsync<ContextRequestException>(() =>
            memory.CorrectAsync(
                Tenant,
                Rel1,
                EngagementPreferenceService.Key,
                "turn engagement on please",
                default
            )
        );
        Assert.Equal("owner_memory_key_invalid", error.Code);
        Assert.False(
            new IndustryKnowledgeRecorder(writer, _clock).Refusal(
                new IndustryKnowledgeClaim(
                    EngagementPreferenceService.Key,
                    "text text",
                    "quote",
                    "https://nrai.org/x",
                    new DateOnly(2026, 12, 1),
                    "TERMINOLOGY",
                    "LOWER",
                    1,
                    "SUPPORTED",
                    "PUBLIC_INDUSTRY",
                    []
                )
            )
                is null
        );
    }

    // ---- the route -------------------------------------------------------------------------------------------------------------------

    private EngagementContextController Controller(bool engagement = true, bool scheduler = true)
    {
        var configuration = Config(engagement, scheduler);
        return new EngagementContextController(
            new InferenceWorkloadValidator(configuration, TimeProvider.System),
            ContextService(configuration),
            configuration
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
    }

    private async Task<(int Status, string Body)> PostAsync(
        EngagementContextController controller,
        object body,
        bool signed = true,
        Guid? tenant = null,
        Guid? relationship = null,
        object? signedBody = null
    )
    {
        var element = JsonSerializer.SerializeToElement(body, Web);
        if (signed)
            Sign(
                controller.HttpContext,
                JsonSerializer.SerializeToElement(signedBody ?? body, Web),
                tenant ?? Tenant,
                relationship ?? Rel1
            );
        var result = Assert.IsAssignableFrom<ObjectResult>(
            await controller.ReadAsync(element, default)
        );
        return (result.StatusCode ?? 200, JsonSerializer.Serialize(result.Value, Web));
    }

    [Fact]
    public async Task WithTheEngagementOrSchedulerSwitchOffTheRouteDoesNotExist()
    {
        var off = await PostAsync(
            Controller(engagement: false),
            new { requestId = Guid.NewGuid() }
        );
        var noScheduler = await PostAsync(
            Controller(scheduler: false),
            new { requestId = Guid.NewGuid() }
        );

        Assert.Equal((404, "{\"code\":\"not_enabled\"}"), off);
        Assert.Equal((404, "{\"code\":\"not_enabled\"}"), noScheduler);
    }

    [Fact]
    public async Task AnUnsignedOrTamperedOrScopelessCallIsRejected()
    {
        var body = new { requestId = Guid.NewGuid() };

        var unsigned = await PostAsync(Controller(), body, signed: false);
        var tampered = await PostAsync(
            Controller(),
            body,
            signedBody: new { requestId = Guid.NewGuid() }
        );
        var scopeless = await PostAsync(
            Controller(),
            body,
            tenant: Guid.Empty,
            relationship: Guid.Empty
        );

        Assert.All([unsigned, tampered, scopeless], answer => Assert.Equal(403, answer.Status));
        Assert.Equal("{\"code\":\"SCHEDULER_AUTHORITY_DENIED\"}", unsigned.Body);
    }

    [Fact]
    public async Task TheBodyIsClosedToARequestIdSoATenantOrRelationshipInItIsNotARequest()
    {
        var extra = new { requestId = Guid.NewGuid(), relationshipId = Rel2 };

        var (status, body) = await PostAsync(Controller(), extra);

        Assert.Equal((400, "{\"code\":\"request_invalid\"}"), (status, body));
    }

    [Fact]
    public async Task ASignedCallReturnsThatRelationshipsSnapshotPreferencesRecordAndOutcomesOnly()
    {
        await DeclareAsync(Declaration());
        await DeclareAsync(Declaration(Rel2, "fedcba9876543210fedcba98", "BLOCKED"));

        var (status, body) = await PostAsync(Controller(), new { requestId = Guid.NewGuid() });

        Assert.Equal(200, status);
        using var document = JsonDocument.Parse(body);
        var root = document.RootElement;
        Assert.Equal(
            ["outcomes", "preferences", "record", "snapshot"],
            root.EnumerateObject().Select(property => property.Name).Order().ToArray()
        );
        Assert.Equal("{\"enabled\":false}", root.GetProperty("preferences").GetRawText());
        var record = Assert.Single(root.GetProperty("record").EnumerateArray());
        Assert.Equal("IN_PROGRESS", record.GetProperty("state").GetString());
        Assert.Equal("0123456789abcdef01234567", record.GetProperty("key").GetString());
        Assert.True(root.GetProperty("snapshot").TryGetProperty("kinds", out _));
        Assert.DoesNotContain("BLOCKED", body);
        Assert.DoesNotContain("fedcba9876543210fedcba98", body);
    }

    private void Sign(HttpContext http, JsonElement body, Guid tenant, Guid relationship)
    {
        using var manifest = JsonDocument.Parse(
            File.ReadAllText(Path.Combine(fixture.CredentialsPath, "manifest.json"))
        );
        var workloads = manifest.RootElement.GetProperty("workloads");
        var source = workloads.GetProperty("professional-runtime");
        var target = workloads.GetProperty("business-platform");
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        var envelope = new Dictionary<string, object>
        {
            ["issuer_uri"] = source.GetProperty("identity_uri").GetString()!,
            ["key_id"] = source.GetProperty("delegation_key_id").GetString()!,
            ["target_audience"] = target.GetProperty("audience").GetString()!,
            ["method"] = "POST",
            ["route"] = EngagementContextController.ContextRoute,
            ["operation"] = EngagementContextController.ContextOperation,
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = EngagementContextController.ContextPurpose,
            ["actor_source"] = SchedulerInternalController.ActorSource,
            ["request_digest"] = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            ),
            ["issued_at"] = now,
            ["not_before"] = now,
            ["expires_at"] = now + 60,
            ["tenant_id"] = tenant.ToString("D"),
            ["relationship_id"] = relationship.ToString("D"),
            ["actor_subject"] = "professional-runtime",
            ["effective_role"] = "PROFESSIONAL_RUNTIME",
            ["subject_reference"] = Guid.NewGuid().ToString("D"),
            ["command_id"] = Guid.NewGuid().ToString("D"),
            ["idempotency_key"] = Guid.NewGuid().ToString("D"),
            ["expected_versions"] = new Dictionary<string, string>(),
            ["envelope_id"] = Guid.NewGuid().ToString("D"),
        };
        using var signing = ECDsa.Create();
        signing.ImportFromPem(
            File.ReadAllText(
                Path.Combine(
                    fixture.CredentialsPath,
                    "workloads",
                    "professional-runtime",
                    "delegation-key.pem"
                )
            )
        );
        var payload = JsonSerializer.SerializeToUtf8Bytes(envelope);
        static string Encode(byte[] value) =>
            Convert.ToBase64String(value).TrimEnd('=').Replace('+', '-').Replace('/', '_');
        http.Request.Method = "POST";
        http.Request.Path = EngagementContextController.ContextRoute;
        http.Connection.ClientCertificate = _peer;
        http.Request.Headers.Authorization =
            "Bearer "
            + Encode(payload)
            + "."
            + Encode(
                signing.SignData(
                    payload,
                    HashAlgorithmName.SHA256,
                    DSASignatureFormat.Rfc3279DerSequence
                )
            );
    }

    public void Dispose() => _peer.Dispose();
}
