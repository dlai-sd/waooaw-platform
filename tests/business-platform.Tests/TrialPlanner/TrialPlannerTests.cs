// Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md section 6.4, 6.5, 6.7, 6.10, 6.11, 6.13 (WC220-R016, R020, R023, R025, R052, R054, R056)
// Constitutional basis: C-001, C-059, C-101

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.BusinessPlatform.Services.Observation;
using Waooaw.BusinessPlatform.Services.TrialPlanner;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class TrialPlannerSwitchTests
{
    [Theory]
    [InlineData("trial_planner_enabled", "TrialPlanner:Enabled")]
    [InlineData("trial_spend_enabled", "TrialSpend:Enabled")]
    [InlineData("trial_observation_enabled", "TrialObservation:Enabled")]
    public void EachSwitchIsOnTheFounderScreenOffByDefaultAndAppliesLive(
        string key,
        string configurationKey
    )
    {
        var definition = FounderSwitchCatalogue.Find(key);

        Assert.NotNull(definition);
        Assert.Equal(SwitchDefinition.BoolKind, definition.Kind);
        Assert.Equal("false", definition.DefaultValue);
        Assert.Equal("false", definition.OffValue);
        Assert.False(definition.Locked);
        Assert.True(definition.AppliesLive);
        Assert.Contains(configurationKey, definition.BpConfigKeys);
        Assert.Contains("pr", definition.Consumers);
        Assert.True(
            definition.Allows("true") && definition.Allows("false") && !definition.Allows("maybe")
        );
        Assert.True(FounderSwitchCatalogue.IsSafeValue(key, "false"));
        Assert.False(FounderSwitchCatalogue.IsSafeValue(key, "true"));
    }

    [Theory]
    [InlineData("TrialPlanner:Enabled")]
    [InlineData("TrialSpend:Enabled")]
    [InlineData("TrialObservation:Enabled")]
    public void ASwitchIsOnOnlyWhenItsValueIsExactlyTrue(string configurationKey)
    {
        Assert.False(TrialPlannerSwitches.On(null, configurationKey));
        Assert.False(TrialPlannerSwitches.On(Config(), configurationKey));
        Assert.False(TrialPlannerSwitches.On(Config((configurationKey, "yes")), configurationKey));
        Assert.False(
            TrialPlannerSwitches.On(Config((configurationKey, "false")), configurationKey)
        );
        Assert.False(TrialPlannerSwitches.On(Config((configurationKey, "1")), configurationKey));
        Assert.True(TrialPlannerSwitches.On(Config((configurationKey, "TRUE")), configurationKey));
        Assert.False(TrialPlannerSwitches.PlannerOn(Config()));
    }

    [Fact]
    public void TheTrialPlannerNeedsTheAiNativeTrialAndNoKeyIsSharedWithAnotherSwitch()
    {
        var planner = FounderSwitchCatalogue.Find(TrialPlannerSwitches.Planner)!;
        Assert.Contains(
            planner.Needs,
            need =>
                need.Hard
                && need.Kind == SwitchNeedKind.Switch
                && need.Target == "ai_native_trial_ui"
        );

        var ours = new[]
        {
            TrialPlannerSwitches.Planner,
            TrialPlannerSwitches.Spend,
            TrialPlannerSwitches.Observation,
        };
        var configurationKeys = ours.SelectMany(key =>
                FounderSwitchCatalogue.Find(key)!.BpConfigKeys
            )
            .ToArray();
        Assert.Equal(configurationKeys.Length, configurationKeys.Distinct().Count());
        foreach (var other in FounderSwitchCatalogue.All.Where(item => !ours.Contains(item.Key)))
            Assert.Empty(other.BpConfigKeys.Intersect(configurationKeys));
        Assert.Equal(
            FounderSwitchCatalogue.All.Count,
            FounderSwitchCatalogue.All.Select(item => item.Key).Distinct().Count()
        );
    }

    private static IConfiguration Config(params (string Key, string Value)[] values) =>
        new ConfigurationBuilder()
            .AddInMemoryCollection(
                values.ToDictionary(item => item.Key, item => (string?)item.Value)
            )
            .Build();
}

public sealed class TrialPlannerStateTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly Guid Other = Guid.NewGuid();
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    private sealed class KillSwitches : IKillSwitchStore
    {
        public HashSet<string> Held { get; } = [];
        public bool Unreadable { get; set; }

        public Task AppendAsync(KillSwitchChange change, CancellationToken ct) =>
            Task.CompletedTask;

        public Task<bool> IsHeldAsync(string skillId, Guid relationshipId, CancellationToken ct) =>
            Unreadable
                ? Task.FromException<bool>(new InvalidOperationException("unreadable"))
                : Task.FromResult(Held.Contains(skillId));
    }

    private static JsonElement Body(object? fields = null)
    {
        var body = new Dictionary<string, object?>
        {
            ["schemaVersion"] = "1.0",
            ["tenantId"] = Tenant,
            ["relationshipId"] = Relationship,
            ["op"] = TrialPlannerOps.FactGet,
            ["key"] = "ask_declined:ask_a",
        };
        if (fields is not null)
            foreach (
                var property in JsonSerializer.SerializeToElement(fields, Json).EnumerateObject()
            )
                body[property.Name] = property.Value;
        return JsonSerializer.SerializeToElement(body, Json);
    }

    private static JsonElement Record(string run, int step, string? size = null) =>
        JsonSerializer.SerializeToElement(
            new Dictionary<string, object?>
            {
                ["runId"] = run,
                ["stepIndex"] = step,
                ["action"] = "CELEBRATE",
                ["asked"] = new { textDigest = "sha256:ab" },
                ["delightMoment"] = size is null ? null : new { kind = "CELEBRATING", size },
            },
            Json
        );

    [Fact]
    public void AValidCallIsReadFromTheClosedShape()
    {
        var call = TrialPlannerParser.Parse(Body(new { op = "FACT_PUT", value = true }));

        Assert.Equal(
            (Tenant, Relationship, TrialPlannerOps.FactPut, "ask_declined:ask_a"),
            (call.TenantId, call.RelationshipId, call.Op, call.Key)
        );
        Assert.True(call.Value!.Value.GetBoolean());
    }

    public static TheoryData<string, object> RefusedCalls =>
        new()
        {
            { "an unknown property", new { extra = 1 } },
            { "a wrong schema version", new { schemaVersion = "2.0" } },
            { "an unknown operation", new { op = "DROP_TABLE" } },
            { "a key outside the closed shape", new { key = "Bad Key!" } },
            { "a put with no value", new { op = "FACT_PUT" } },
            {
                "a step out of range",
                new
                {
                    op = "TURN_GET",
                    runId = Guid.NewGuid(),
                    stepIndex = 12,
                }
            },
            { "a turn read with no run", new { op = "TURN_GET", stepIndex = 0 } },
            { "a count with no day", new { op = "LARGE_COUNT" } },
            { "a count with a bad day", new { op = "LARGE_COUNT", day = "18-12-2026" } },
            { "a kill switch read with no skills", new { op = "SKILL_HELD" } },
            {
                "a skill outside the closed shape",
                new { op = "SKILL_HELD", skills = new[] { "not a skill" } }
            },
            { "a value that is too large", new { op = "FACT_PUT", value = new string('x', 4000) } },
        };

    [Theory]
    [MemberData(nameof(RefusedCalls))]
    public void ACallOutsideTheClosedShapeIsRefused(string _, object fields)
    {
        var error = Assert.Throws<TrialPlannerException>(() =>
            TrialPlannerParser.Parse(Body(fields))
        );

        Assert.Equal(TrialPlannerParser.RequestInvalid, error.Code);
    }

    [Fact]
    public void ATurnRecordThatCarriesATextKeyAnywhereIsNeverStored()
    {
        var run = Guid.NewGuid().ToString("D");
        foreach (var key in new[] { "text", "message", "completion", "prompt", "Text" })
        {
            var nested = JsonSerializer.SerializeToElement(
                new Dictionary<string, object?>
                {
                    ["runId"] = run,
                    ["stepIndex"] = 0,
                    ["asked"] = new Dictionary<string, object?> { [key] = "x" },
                },
                Json
            );
            var error = Assert.Throws<TrialPlannerException>(() =>
                TrialPlannerParser.Parse(
                    Body(
                        new
                        {
                            op = "TURN_APPEND",
                            runId = run,
                            stepIndex = 0,
                            day = "2026-12-18",
                            record = nested,
                        }
                    )
                )
            );
            Assert.Equal(TrialPlannerParser.RecordHasText, error.Code);
        }
        Assert.NotNull(
            TrialPlannerParser.Parse(
                Body(
                    new
                    {
                        op = "TURN_APPEND",
                        runId = run,
                        stepIndex = 0,
                        day = "2026-12-18",
                        record = Record(run, 0),
                    }
                )
            )
        );
    }

    [Fact]
    public async Task FactsAreReplacedPerRelationshipAndNeverReadAcrossRelationships()
    {
        var store = new InMemoryTrialPlannerStore();
        var service = new TrialPlannerService(store, new KillSwitches());

        var missing = JsonSerializer.SerializeToElement(
            await service.RunAsync(TrialPlannerParser.Parse(Body()), default),
            Json
        );
        Assert.False(missing.GetProperty("found").GetBoolean());
        await service.RunAsync(
            TrialPlannerParser.Parse(Body(new { op = "FACT_PUT", value = new[] { "ask_a" } })),
            default
        );
        await service.RunAsync(
            TrialPlannerParser.Parse(
                Body(new { op = "FACT_PUT", value = new[] { "ask_a", "ask_b" } })
            ),
            default
        );

        var read = JsonSerializer.SerializeToElement(
            await service.RunAsync(TrialPlannerParser.Parse(Body()), default),
            Json
        );
        Assert.True(read.GetProperty("found").GetBoolean());
        Assert.Equal(2, read.GetProperty("value").GetArrayLength());
        var foreign = TrialPlannerParser.Parse(Body(new { relationshipId = Other }));
        Assert.False(
            JsonSerializer
                .SerializeToElement(await service.RunAsync(foreign, default), Json)
                .GetProperty("found")
                .GetBoolean()
        );
    }

    [Fact]
    public async Task ATurnIsWrittenOncePerRunAndStepAndLargeMomentsAreCountedPerDay()
    {
        var service = new TrialPlannerService(new InMemoryTrialPlannerStore(), new KillSwitches());
        var run = Guid.NewGuid().ToString("D");

        async Task<bool> Append(int step, string day, string? size) =>
            JsonSerializer
                .SerializeToElement(
                    await service.RunAsync(
                        TrialPlannerParser.Parse(
                            Body(
                                new
                                {
                                    op = "TURN_APPEND",
                                    runId = run,
                                    stepIndex = step,
                                    day,
                                    record = Record(run, step, size),
                                }
                            )
                        ),
                        default
                    ),
                    Json
                )
                .GetProperty("appended")
                .GetBoolean();

        Assert.True(await Append(0, "2026-12-18", "LARGE"));
        Assert.False(await Append(0, "2026-12-18", "LARGE"));
        Assert.True(await Append(1, "2026-12-18", "SMALL"));
        Assert.True(await Append(2, "2026-12-19", "LARGE"));

        async Task<int> Large(string day) =>
            JsonSerializer
                .SerializeToElement(
                    await service.RunAsync(
                        TrialPlannerParser.Parse(Body(new { op = "LARGE_COUNT", day })),
                        default
                    ),
                    Json
                )
                .GetProperty("count")
                .GetInt32();

        Assert.Equal(1, await Large("2026-12-18"));
        Assert.Equal(1, await Large("2026-12-19"));
        Assert.Equal(0, await Large("2026-12-20"));
        var turn = JsonSerializer.SerializeToElement(
            await service.RunAsync(
                TrialPlannerParser.Parse(
                    Body(
                        new
                        {
                            op = "TURN_GET",
                            runId = run,
                            stepIndex = 1,
                        }
                    )
                ),
                default
            ),
            Json
        );
        Assert.True(turn.GetProperty("found").GetBoolean());
        Assert.Equal("CELEBRATE", turn.GetProperty("record").GetProperty("action").GetString());
    }

    [Fact]
    public async Task TheKillSwitchAnswerIsExactAndAnUnreadableSwitchIsAnErrorNeverANotHeld()
    {
        var switches = new KillSwitches();
        var service = new TrialPlannerService(new InMemoryTrialPlannerStore(), switches);
        var call = TrialPlannerParser.Parse(
            Body(
                new
                {
                    op = "SKILL_HELD",
                    skills = new[] { "CUSTOMER_PROFILING", "COMPETITIVE_INTELLIGENCE" },
                }
            )
        );

        Assert.False(
            JsonSerializer
                .SerializeToElement(await service.RunAsync(call, default), Json)
                .GetProperty("held")
                .GetBoolean()
        );
        switches.Held.Add("COMPETITIVE_INTELLIGENCE");
        Assert.True(
            JsonSerializer
                .SerializeToElement(await service.RunAsync(call, default), Json)
                .GetProperty("held")
                .GetBoolean()
        );
        switches.Unreadable = true;
        await Assert.ThrowsAsync<InvalidOperationException>(() => service.RunAsync(call, default));
    }

    [Fact]
    public async Task R019_TheStopStateAnswersTheCurrentEffectiveStopLiveAndAnUnreadableStateIsAnErrorNeverANotStopped()
    {
        var reader = new Mock<IEffectiveStopReader>();
        var stopped = false;
        reader
            .Setup(value =>
                value.IsStoppedAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(() => stopped);
        var service = new TrialPlannerService(
            new InMemoryTrialPlannerStore(),
            new KillSwitches(),
            null,
            reader.Object
        );
        var call = TrialPlannerParser.Parse(Body(new { op = "STOP_STATE" }));

        Assert.False(
            JsonSerializer
                .SerializeToElement(await service.RunAsync(call, default), Json)
                .GetProperty("stopped")
                .GetBoolean()
        );
        stopped = true; // a stop or a release recorded after the turn began is read on the next call
        Assert.True(
            JsonSerializer
                .SerializeToElement(await service.RunAsync(call, default), Json)
                .GetProperty("stopped")
                .GetBoolean()
        );
        var unreadable = new TrialPlannerService(
            new InMemoryTrialPlannerStore(),
            new KillSwitches()
        );
        await Assert.ThrowsAsync<TrialPlannerException>(() => unreadable.RunAsync(call, default));
    }
}

public sealed class TrialNudgeCancelTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();

    private static (
        AgentDeclaredAlertService Service,
        InMemoryEmploymentRelationshipFactory Factory
    ) Create(bool declarationsEnabled = false)
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var clock = new Mock<TimeProvider>();
        clock
            .Setup(value => value.GetUtcNow())
            .Returns(new DateTimeOffset(2026, 12, 10, 6, 30, 0, TimeSpan.Zero));
        var policy = new AlertPolicyService(
            factory,
            Options.Create(new AlertDeliveryOptions()),
            new UnavailableProactiveAllowance(),
            new ClosedAlertWhatsAppSender(),
            clock.Object
        );
        var languages = new UnknownOwnerLanguageSource();
        var service = new AgentDeclaredAlertService(
            policy,
            new ApprovalDigestBuilder(Mock.Of<IApprovalDigestSource>(), languages),
            languages,
            factory,
            Options.Create(new AgentDeclaredAlertOptions { Enabled = declarationsEnabled }),
            clock.Object
        );
        return (service, factory);
    }

    private static CustomerAlert Alert(
        Guid tenant,
        Guid relationship,
        string category,
        string readState = "UNREAD",
        string source = AlertSources.AgentDeclared
    ) =>
        new()
        {
            TenantId = tenant,
            RelationshipId = relationship,
            Category = category,
            Source = source,
            ReadState = readState,
            AlertClass = "AT_RISK",
            DedupKey = Guid.NewGuid().ToString("N"),
        };

    [Fact]
    public async Task CancellingClosesOnlyTheUnreadAgentDeclaredNudgesOfThisRelationshipAndSendsNothing()
    {
        var (service, factory) = Create();
        var other = Guid.NewGuid();
        await using (var seed = factory.CreateDbContext())
        {
            seed.CustomerAlerts.AddRange(
                Alert(Tenant, Relationship, "NUDGE"),
                Alert(Tenant, Relationship, "NUDGE"),
                Alert(Tenant, Relationship, "NUDGE", readState: "READ"),
                Alert(Tenant, Relationship, "WEEKLY_NOTE"),
                Alert(Tenant, Relationship, "NUDGE", source: "SYSTEM"),
                Alert(Tenant, other, "NUDGE"),
                Alert(Guid.NewGuid(), Relationship, "NUDGE")
            );
            await seed.SaveChangesAsync();
        }

        Assert.Equal(2, await service.CancelNudgesAsync(Tenant, Relationship, default));
        Assert.Equal(0, await service.CancelNudgesAsync(Tenant, Relationship, default));

        await using var db = factory.CreateDbContext();
        var mine = db
            .CustomerAlerts.Where(alert =>
                alert.TenantId == Tenant && alert.RelationshipId == Relationship
            )
            .ToList();
        Assert.Equal(
            2,
            mine.Count(alert =>
                alert.Category == "NUDGE" && alert.ReadState == "ACKNOWLEDGED" && alert.Version == 2
            )
        );
        Assert.Single(mine, alert => alert.Category == "NUDGE" && alert.ReadState == "READ");
        Assert.Single(
            mine,
            alert => alert.Category == "WEEKLY_NOTE" && alert.ReadState == "UNREAD"
        );
        Assert.Single(mine, alert => alert.Source == "SYSTEM" && alert.ReadState == "UNREAD");
        Assert.Equal(
            "UNREAD",
            db.CustomerAlerts.Single(alert => alert.RelationshipId == other).ReadState
        );
        Assert.Equal(
            "UNREAD",
            db.CustomerAlerts.Single(alert => alert.TenantId != Tenant).ReadState
        );
        Assert.Empty(db.AlertDeliveries);
    }

    [Fact]
    public async Task StoppingIsNeverGatedByTheDeclarationSwitch()
    {
        var (service, factory) = Create(declarationsEnabled: false);
        await using (var seed = factory.CreateDbContext())
        {
            seed.CustomerAlerts.Add(Alert(Tenant, Relationship, "NUDGE"));
            await seed.SaveChangesAsync();
        }

        Assert.Equal(1, await service.CancelNudgesAsync(Tenant, Relationship, default));
        await Assert.ThrowsAsync<AlertDeclarationException>(() =>
            service.DeclareAsync(
                new DeclareAlertRequest(
                    Tenant,
                    Relationship,
                    "NUDGE",
                    "MEDIUM",
                    "TRIAL_ASK:2026-12-10",
                    "NUDGE",
                    "ALERTS",
                    null,
                    new DeclareAlertContext()
                ),
                default
            )
        );
    }
}

public sealed class TrialPlannerControllerTests(OwnerGatewayIdentityFixture fixture)
    : IClassFixture<OwnerGatewayIdentityFixture>,
        IDisposable
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    private readonly System.Security.Cryptography.X509Certificates.X509Certificate2 _peer =
        System.Security.Cryptography.X509Certificates.X509Certificate2.CreateFromPem(
            File.ReadAllText(
                Path.Combine(
                    fixture.CredentialsPath,
                    "workloads",
                    "professional-runtime",
                    "tls-cert.pem"
                )
            )
        );

    private InferenceWorkloadValidator Validator() =>
        new(
            new ConfigurationBuilder()
                .AddInMemoryCollection(
                    new Dictionary<string, string?>
                    {
                        ["WAOOAW_WORKLOAD_CREDENTIALS"] = fixture.CredentialsPath,
                    }
                )
                .Build(),
            TimeProvider.System
        );

    private TrialPlannerStateController StateController(
        bool on,
        out InMemoryTrialPlannerStore store,
        IKillSwitchStore? switches = null
    )
    {
        store = new InMemoryTrialPlannerStore();
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [TrialPlannerSwitches.PlannerKey] = on ? "true" : null,
                }
            )
            .Build();
        return new TrialPlannerStateController(
            Validator(),
            new TrialPlannerService(store, switches ?? Mock.Of<IKillSwitchStore>()),
            configuration,
            NullLogger<TrialPlannerStateController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
    }

    private static JsonElement StateBody(
        Guid? relationship = null,
        Action<Dictionary<string, object?>>? change = null
    )
    {
        var body = new Dictionary<string, object?>
        {
            ["schemaVersion"] = "1.0",
            ["tenantId"] = Tenant,
            ["relationshipId"] = relationship ?? Relationship,
            ["op"] = "FACT_PUT",
            ["key"] = "moments_level",
            ["value"] = "LOW",
        };
        change?.Invoke(body);
        return JsonSerializer.SerializeToElement(body, Json);
    }

    [Fact]
    public async Task TheStateRouteAnswersAsIfItDidNotExistUntilTheFounderSwitchIsOn()
    {
        var controller = StateController(on: false, out var store);
        var body = StateBody();
        Sign(
            controller.HttpContext,
            body,
            TrialPlannerStateController.Route,
            TrialPlannerStateController.Purpose,
            TrialPlannerStateController.Operation,
            TrialPlannerStateController.ActorSource
        );

        Assert.IsType<NotFoundResult>(await controller.RunAsync(body, default));
        Assert.Null(await store.GetFactAsync(Tenant, Relationship, "moments_level", default));
    }

    [Fact]
    public async Task AnUnsignedStateCallIsDenied()
    {
        var controller = StateController(on: true, out _);

        var result = Assert.IsType<ObjectResult>(await controller.RunAsync(StateBody(), default));

        Assert.Equal(403, result.StatusCode);
    }

    [Fact]
    public async Task ASignedCallStoresAndReadsTheFactForItsOwnRelationship()
    {
        var controller = StateController(on: true, out var store);
        var put = StateBody();
        Sign(
            controller.HttpContext,
            put,
            TrialPlannerStateController.Route,
            TrialPlannerStateController.Purpose,
            TrialPlannerStateController.Operation,
            TrialPlannerStateController.ActorSource
        );
        Assert.IsType<OkObjectResult>(await controller.RunAsync(put, default));

        Assert.Equal(
            "LOW",
            (
                await store.GetFactAsync(Tenant, Relationship, "moments_level", default)
            )!.Value.GetString()
        );
        var read = StateBody(change: body =>
        {
            body["op"] = "FACT_GET";
            body.Remove("value");
        });
        Sign(
            controller.HttpContext,
            read,
            TrialPlannerStateController.Route,
            TrialPlannerStateController.Purpose,
            TrialPlannerStateController.Operation,
            TrialPlannerStateController.ActorSource
        );
        var answer = JsonSerializer.SerializeToElement(
            Assert.IsType<OkObjectResult>(await controller.RunAsync(read, default)).Value,
            Json
        );
        Assert.True(answer.GetProperty("found").GetBoolean());
    }

    [Fact]
    public async Task ABodyThatNamesAnotherRelationshipThanTheSignedEnvelopeIsDenied()
    {
        var controller = StateController(on: true, out var store);
        var body = StateBody(Guid.NewGuid());
        Sign(
            controller.HttpContext,
            body,
            TrialPlannerStateController.Route,
            TrialPlannerStateController.Purpose,
            TrialPlannerStateController.Operation,
            TrialPlannerStateController.ActorSource
        );

        var result = Assert.IsType<ObjectResult>(await controller.RunAsync(body, default));

        Assert.Equal(403, result.StatusCode);
        Assert.Null(await store.GetFactAsync(Tenant, Relationship, "moments_level", default));
    }

    [Fact]
    public async Task ARecordWithATextKeyIsRefusedWithTheClosedCode()
    {
        var controller = StateController(on: true, out _);
        var run = Guid.NewGuid().ToString("D");
        var body = StateBody(change: value =>
        {
            value["op"] = "TURN_APPEND";
            value["runId"] = run;
            value["stepIndex"] = 0;
            value["day"] = "2026-12-18";
            value["record"] = new Dictionary<string, object?>
            {
                ["runId"] = run,
                ["stepIndex"] = 0,
                ["message"] = "never",
            };
            value.Remove("key");
            value.Remove("value");
        });
        Sign(
            controller.HttpContext,
            body,
            TrialPlannerStateController.Route,
            TrialPlannerStateController.Purpose,
            TrialPlannerStateController.Operation,
            TrialPlannerStateController.ActorSource
        );

        var result = Assert.IsType<ObjectResult>(await controller.RunAsync(body, default));

        Assert.Equal(400, result.StatusCode);
        Assert.Equal(
            "{\"code\":\"PLANNER_RECORD_TEXT_KEY\"}",
            JsonSerializer.Serialize(result.Value, Json)
        );
    }

    [Fact]
    public async Task AnUnreadableKillSwitchIsAServiceUnavailableAnswerNeverNotHeld()
    {
        var switches = new Mock<IKillSwitchStore>();
        switches
            .Setup(value =>
                value.IsHeldAsync(
                    It.IsAny<string>(),
                    It.IsAny<Guid>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ThrowsAsync(new InvalidOperationException("unreadable"));
        var controller = StateController(on: true, out _, switches.Object);
        var body = StateBody(change: value =>
        {
            value["op"] = "SKILL_HELD";
            value["skills"] = new[] { "CUSTOMER_PROFILING" };
            value.Remove("key");
            value.Remove("value");
        });
        Sign(
            controller.HttpContext,
            body,
            TrialPlannerStateController.Route,
            TrialPlannerStateController.Purpose,
            TrialPlannerStateController.Operation,
            TrialPlannerStateController.ActorSource
        );

        var result = Assert.IsType<ObjectResult>(await controller.RunAsync(body, default));

        Assert.Equal(503, result.StatusCode);
    }

    private AlertCancelNudgesController CancelController(
        out InMemoryEmploymentRelationshipFactory factory
    )
    {
        factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var clock = new Mock<TimeProvider>();
        clock
            .Setup(value => value.GetUtcNow())
            .Returns(new DateTimeOffset(2026, 12, 10, 6, 30, 0, TimeSpan.Zero));
        var languages = new UnknownOwnerLanguageSource();
        var service = new AgentDeclaredAlertService(
            new AlertPolicyService(
                factory,
                Options.Create(new AlertDeliveryOptions()),
                new UnavailableProactiveAllowance(),
                new ClosedAlertWhatsAppSender(),
                clock.Object
            ),
            new ApprovalDigestBuilder(Mock.Of<IApprovalDigestSource>(), languages),
            languages,
            factory,
            Options.Create(new AgentDeclaredAlertOptions()),
            clock.Object
        );
        return new AlertCancelNudgesController(
            Validator(),
            service,
            NullLogger<AlertCancelNudgesController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
    }

    private static JsonElement CancelBody(Action<Dictionary<string, object?>>? change = null)
    {
        var body = new Dictionary<string, object?>
        {
            ["schemaVersion"] = "1.0",
            ["tenantId"] = Tenant,
            ["relationshipId"] = Relationship,
        };
        change?.Invoke(body);
        return JsonSerializer.SerializeToElement(body, Json);
    }

    private void SignCancel(HttpContext http, JsonElement body) =>
        Sign(
            http,
            body,
            AlertCancelNudgesController.Route,
            AlertCancelNudgesController.Purpose,
            AlertCancelNudgesController.Operation,
            AlertCancelNudgesController.ActorSource
        );

    [Fact]
    public async Task AnUnsignedCancelIsDeniedAndASignedOneClosesTheNudgesOfItsOwnRelationship()
    {
        var controller = CancelController(out var factory);
        Assert.Equal(
            403,
            Assert
                .IsType<ObjectResult>(await controller.CancelAsync(CancelBody(), default))
                .StatusCode
        );
        await using (var seed = factory.CreateDbContext())
        {
            seed.CustomerAlerts.Add(
                new CustomerAlert
                {
                    TenantId = Tenant,
                    RelationshipId = Relationship,
                    Category = "NUDGE",
                    Source = AlertSources.AgentDeclared,
                    AlertClass = "AT_RISK",
                }
            );
            await seed.SaveChangesAsync();
        }
        var body = CancelBody();
        SignCancel(controller.HttpContext, body);

        var ok = Assert.IsType<OkObjectResult>(await controller.CancelAsync(body, default));

        Assert.Equal(
            1,
            JsonSerializer.SerializeToElement(ok.Value, Json).GetProperty("cancelled").GetInt32()
        );
        await using var db = factory.CreateDbContext();
        Assert.Equal("ACKNOWLEDGED", Assert.Single(db.CustomerAlerts).ReadState);
    }

    [Fact]
    public async Task ACancelForAnotherRelationshipThanTheSignedOneOrWithAnExtraFieldIsRefused()
    {
        var controller = CancelController(out _);
        var foreign = CancelBody(value => value["relationshipId"] = Guid.NewGuid());
        SignCancel(controller.HttpContext, foreign);
        Assert.Equal(
            403,
            Assert.IsType<ObjectResult>(await controller.CancelAsync(foreign, default)).StatusCode
        );

        var extra = CancelBody(value => value["channel"] = "whatsapp");
        SignCancel(controller.HttpContext, extra);
        var refused = Assert.IsType<ObjectResult>(await controller.CancelAsync(extra, default));
        Assert.Equal(400, refused.StatusCode);
        Assert.Equal(
            "{\"code\":\"ALERT_REQUEST_INVALID\"}",
            JsonSerializer.Serialize(refused.Value, Json)
        );
    }

    [Fact]
    public void TheRegistryGrantsTheRuntimeExactlyTheThreeRoutesTheWiringNeeds()
    {
        var registry = File.ReadAllText(
            RepositoryPaths.Resolve("infrastructure/workload-identity/registry.yaml")
        );
        foreach (
            var (route, operation) in new[]
            {
                ("/" + TrialPlannerStateController.Route, TrialPlannerStateController.Operation),
                ("/" + AlertCancelNudgesController.Route, AlertCancelNudgesController.Operation),
                ("/internal/v1/ledger/context", "readLedgerContext"),
            }
        )
            Assert.Contains(
                $"caller: professional-runtime, target: business-platform, method: POST, route: \"{route}\", operation: {operation}, contract_major: 1",
                registry
            );
    }

    [Fact]
    public void TheInitFileCreatesTheTwoTablesWithRowSecurityAndNoUnguardedConstraint()
    {
        var sql = File.ReadAllText(
            RepositoryPaths.Resolve(
                "infrastructure/postgres/init/99zzzzzzzz-wc220-07-planner-wiring.sql"
            )
        );

        Assert.StartsWith("-- wc177-apply: update", sql);
        foreach (
            var table in new[] { "business.trial_planner_state", "business.trial_planner_turns" }
        )
        {
            Assert.Contains($"CREATE TABLE IF NOT EXISTS {table}", sql);
            Assert.Contains($"ALTER TABLE {table} FORCE ROW LEVEL SECURITY", sql);
        }
        Assert.DoesNotContain("ADD CONSTRAINT", sql);
        Assert.Contains("CREATE OR REPLACE TRIGGER trg_trial_planner_turns_append_only", sql);
    }

    private void Sign(
        HttpContext http,
        JsonElement body,
        string route,
        string purpose,
        string operation,
        string actorSource
    )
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
            ["route"] = "/" + route,
            ["operation"] = operation,
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = purpose,
            ["actor_source"] = actorSource,
            ["request_digest"] = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            ),
            ["issued_at"] = now,
            ["not_before"] = now,
            ["expires_at"] = now + 60,
            ["tenant_id"] = Tenant.ToString("D"),
            ["relationship_id"] = Relationship.ToString("D"),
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
        http.Request.Path = "/" + route;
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
