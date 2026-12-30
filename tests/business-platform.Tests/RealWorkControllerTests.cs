// Implements: work-contracts/WC-171-agent-navigation-alerts-and-oversight.md WC171-R011 (B6 tenant check, B8 controller tests)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R065
// Constitutional basis: C-001, C-023, C-059, C-063, C-076, ADR-046
// IB: IB-171

using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Infrastructure;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Autonomous;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class RealWorkIngestControllerTests(OwnerGatewayIdentityFixture fixture)
    : IClassFixture<OwnerGatewayIdentityFixture>,
        IDisposable
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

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

    [Fact]
    public async Task ASignedEventForTheSignedTenantAndRelationshipIsIngested()
    {
        var (controller, timeline) = Controller();
        var body = Event(Tenant, Relationship);
        Sign(controller.HttpContext, body, Tenant, Relationship);

        var result = await controller.IngestAsync(body, CancellationToken.None);

        Assert.IsType<OkObjectResult>(result);
        Assert.Single(timeline.Read(Tenant, Relationship).Events);
    }

    [Theory]
    [InlineData("tenant")]
    [InlineData("relationship")]
    public async Task ABodyNamingAnotherTenantOrRelationshipThanTheSignedEnvelopeIsRefusedAndWritesNothing(
        string defect
    )
    {
        var (controller, timeline) = Controller();
        var otherTenant = Guid.NewGuid();
        var otherRelationship = Guid.NewGuid();
        var body =
            defect == "tenant"
                ? Event(otherTenant, Relationship)
                : Event(Tenant, otherRelationship);
        Sign(controller.HttpContext, body, Tenant, Relationship);

        var result = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );

        Assert.Equal(403, result.StatusCode);
        Assert.Equal(
            "{\"code\":\"REAL_WORK_AUTHORITY_DENIED\"}",
            JsonSerializer.Serialize(result.Value, Json)
        );
        Assert.Empty(timeline.Read(otherTenant, Relationship).Events);
        Assert.Empty(timeline.Read(Tenant, otherRelationship).Events);
        Assert.Empty(timeline.Read(Tenant, Relationship).Events);
    }

    [Fact]
    public async Task AnUnsignedCallIsDeniedBeforeAnyOwnerIsReached()
    {
        var (controller, timeline) = Controller();
        var body = Event(Tenant, Relationship);

        var result = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );

        Assert.Equal(403, result.StatusCode);
        Assert.Empty(timeline.Read(Tenant, Relationship).Events);
    }

    [Fact]
    public async Task AnUnknownTypeOrAnEventWithoutItsPayloadIsAnInvalidRequest()
    {
        var (controller, _) = Controller();
        var body = JsonSerializer.SerializeToElement(
            new
            {
                type = "TIMELINE_EVENT",
                tenantId = Tenant,
                relationshipId = Relationship,
            },
            Json
        );
        Sign(controller.HttpContext, body, Tenant, Relationship);

        var result = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );

        Assert.Equal(400, result.StatusCode);
    }

    [Fact]
    public async Task ABlindRetryOfAnUnknownOutcomeIsAConflictTheRuntimeCanRecognise()
    {
        var (controller, timeline) = Controller();
        var workItem = Guid.NewGuid();
        timeline.Ingest(
            Tenant,
            Relationship,
            new TimelineEventInput(
                Guid.NewGuid(),
                workItem,
                "SOCIAL_POST",
                TimelineStates.Executing,
                DateTimeOffset.UtcNow,
                ReasonCode: TimelineReasons.UnknownOutcome,
                ProducesArtifact: true
            )
        );
        var body = Event(Tenant, Relationship, workItem, TimelineStates.Executing, true);
        Sign(controller.HttpContext, body, Tenant, Relationship);

        var result = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );

        Assert.Equal(409, result.StatusCode);
        Assert.Equal(
            "{\"code\":\"REAL_WORK_BLIND_RETRY\"}",
            JsonSerializer.Serialize(result.Value, Json)
        );
    }

    private sealed class FixedGate(StandingEffect effect) : IStandingEffectGate
    {
        public StandingEffect Effect { get; set; } = effect;

        public Task<StandingEffect> EvaluateAsync(
            AutonomousScope scope,
            Guid dispatchId,
            CancellationToken ct
        ) => Task.FromResult(Effect);
    }

    private static JsonElement ArtifactMessage(
        Guid? origin,
        string summary = "A finding",
        object? inside = null
    )
    {
        var artifact = new Dictionary<string, object?>
        {
            ["artifactType"] = "FINDING",
            ["content"] = new { note = summary },
            ["plainLanguageSummary"] = summary,
        };
        if (inside is not null)
            artifact["originDispatchId"] = inside;
        var message = new Dictionary<string, object?>
        {
            ["type"] = "ARTIFACT_PROPOSAL",
            ["tenantId"] = Tenant,
            ["relationshipId"] = Relationship,
            ["artifact"] = artifact,
        };
        if (origin is not null)
            message["originDispatchId"] = origin;
        return JsonSerializer.SerializeToElement(message, Json);
    }

    [Fact]
    public async Task AnAutonomousArtifactIsRegisteredWithItsDispatchOnlyWhileBusinessPlatformAllowsIt()
    {
        var dispatch = Guid.NewGuid();
        var gate = new FixedGate(StandingEffect.Allowed);
        var (controller, _) = Controller(standing: gate);
        var body = ArtifactMessage(dispatch);
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var created = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );
        Assert.Equal(201, created.StatusCode);
        var artifact = Assert.IsType<ArtifactView>(created.Value);
        Assert.Equal(dispatch, _artifacts!.OriginOf(Tenant, Relationship, artifact.ArtifactId));

        // The runtime never heard of the revocation: Business Platform's own record still refuses the next effect.
        gate.Effect = StandingEffect.Revoked;
        var refused = ArtifactMessage(dispatch, "A later finding");
        Sign(controller.HttpContext, refused, Tenant, Relationship);
        var result = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(refused, CancellationToken.None)
        );
        Assert.Equal(
            (409, "{\"code\":\"STANDING_AUTHORITY_REVOKED\"}"),
            (result.StatusCode, JsonSerializer.Serialize(result.Value, Json))
        );
        Assert.Single(_artifacts.List(Tenant, Relationship));

        gate.Effect = StandingEffect.NotInFlight;
        Sign(controller.HttpContext, refused, Tenant, Relationship);
        var ended = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(refused, CancellationToken.None)
        );
        Assert.Equal(
            "{\"code\":\"STANDING_DISPATCH_NOT_IN_FLIGHT\"}",
            JsonSerializer.Serialize(ended.Value, Json)
        );
    }

    [Fact]
    public async Task AStandingFindingRaisesTheExistingApprovalsWaitingAlertOnlyAfterTheAuthorityRecheck()
    {
        var alerts = new Mock<IOwnerAlertDeclarer>();
        var gate = new FixedGate(StandingEffect.Allowed);
        var (controller, _) = Controller(standing: gate, ownerAlerts: alerts.Object);
        var dispatch = Guid.NewGuid();
        var body = ArtifactMessage(dispatch);
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var created = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );
        var artifact = Assert.IsType<ArtifactView>(created.Value);
        alerts.Verify(
            declarer =>
                declarer.DeclareAsync(
                    Tenant,
                    Relationship,
                    AlertSignals.ApprovalsWaiting,
                    $"standing:{dispatch:N}",
                    artifact.ArtifactId.ToString("D"),
                    null,
                    It.IsAny<CancellationToken>()
                ),
            Times.Once
        );

        // A refused (revoked) dispatch raises nothing, and an ordinary proposal with no dispatch raises nothing.
        gate.Effect = StandingEffect.Revoked;
        var refused = ArtifactMessage(dispatch, "A later finding");
        Sign(controller.HttpContext, refused, Tenant, Relationship);
        await controller.IngestAsync(refused, CancellationToken.None);
        var ordinary = ArtifactMessage(null, "An ordinary proposal");
        Sign(controller.HttpContext, ordinary, Tenant, Relationship);
        await controller.IngestAsync(ordinary, CancellationToken.None);
        alerts.Verify(
            declarer =>
                declarer.DeclareAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<string>(),
                    It.IsAny<string>(),
                    It.IsAny<string?>(),
                    It.IsAny<string?>(),
                    It.IsAny<CancellationToken>()
                ),
            Times.Once
        );
    }

    [Fact]
    public async Task ADispatchReferenceWithNoGateFailsClosedAndOneInsideTheArtifactBodyIsNeverTrusted()
    {
        var (controller, _) = Controller();
        var withOrigin = ArtifactMessage(Guid.NewGuid());
        Sign(controller.HttpContext, withOrigin, Tenant, Relationship);
        var closed = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(withOrigin, CancellationToken.None)
        );
        Assert.Equal(409, closed.StatusCode);
        Assert.Empty(_artifacts!.List(Tenant, Relationship));

        var claimed = ArtifactMessage(null, "An ordinary proposal", inside: Guid.NewGuid());
        Sign(controller.HttpContext, claimed, Tenant, Relationship);
        var ordinary = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(claimed, CancellationToken.None)
        );
        var artifact = Assert.IsType<ArtifactView>(ordinary.Value);
        Assert.Null(_artifacts.OriginOf(Tenant, Relationship, artifact.ArtifactId));
    }

    [Theory]
    [InlineData(StandingEffect.Revoked, "REAL_WORK_PENDING_RECHECK")]
    [InlineData(StandingEffect.Unknown, "REAL_WORK_PENDING_RECHECK")]
    [InlineData(StandingEffect.Allowed, null)]
    [InlineData(StandingEffect.NotInFlight, null)]
    public async Task AnEarlierOutputOfARevokedOrUnknownDispatchCannotBeApprovedButOthersCan(
        StandingEffect effect,
        string? expected
    )
    {
        var gate = new FixedGate(StandingEffect.Allowed);
        var (controller, _) = Controller(standing: gate);
        var body = ArtifactMessage(Guid.NewGuid());
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var artifact = Assert.IsType<ArtifactView>(
            Assert
                .IsType<ObjectResult>(await controller.IngestAsync(body, CancellationToken.None))
                .Value
        );
        gate.Effect = effect;

        async Task<DecisionView> Approve() =>
            await _decisions!.ApproveAsync(
                Tenant,
                Relationship,
                Guid.NewGuid(),
                "SOME_TYPE",
                artifact.ArtifactId,
                artifact.Digest,
                Guid.NewGuid(),
                1,
                CancellationToken.None
            );

        if (expected is null)
            Assert.NotNull(await Approve());
        else
            Assert.Equal(
                expected,
                (await Assert.ThrowsAsync<RealWorkConflictException>(Approve)).Code
            );
    }

    [Fact]
    public async Task AnArtifactNoAutonomousTurnProducedIsApprovedAsBefore()
    {
        var (controller, _) = Controller(standing: new FixedGate(StandingEffect.Revoked));
        var body = ArtifactMessage(null);
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var artifact = Assert.IsType<ArtifactView>(
            Assert
                .IsType<ObjectResult>(await controller.IngestAsync(body, CancellationToken.None))
                .Value
        );
        Assert.NotNull(
            await _decisions!.ApproveAsync(
                Tenant,
                Relationship,
                Guid.NewGuid(),
                "SOME_TYPE",
                artifact.ArtifactId,
                artifact.Digest,
                Guid.NewGuid(),
                1,
                CancellationToken.None
            )
        );
    }

    private static readonly DateTimeOffset ObservedAt = new(2026, 12, 28, 6, 0, 0, TimeSpan.Zero);

    private (
        RealWorkIngestController Controller,
        ImprovementLedgerService Ledger
    ) ControllerWithLedger()
    {
        var clock = new Wc213FixedClock(ObservedAt);
        var ledger = new ImprovementLedgerService(
            new InMemoryLedgerStore(),
            new OperationGoalBaselineSource(new InMemoryAgentOperationStore()),
            new Wc213RecordingDenials(),
            clock,
            new LedgerOptions(StrictMatching: true)
        );
        var (controller, _) = Controller(new ResultEventPublisher(ledger), clock);
        return (controller, ledger);
    }

    private static JsonElement Observation(
        Guid tenant,
        Guid relationship,
        IReadOnlyDictionary<string, object?>? change = null
    )
    {
        var result = new Dictionary<string, object?>
        {
            ["eventId"] = "obs-evt-0001",
            ["sequence"] = 1,
            ["source"] = "google.place_public",
            ["metric"] = "calls",
            ["value"] = 12,
            ["unit"] = "calls",
            ["population"] = "all callers",
            ["windowStart"] = ObservedAt.AddDays(-1),
            ["windowEnd"] = ObservedAt,
            ["evidenceId"] = "obs-evidence-0001",
        };
        if (change is not null)
            foreach (var (name, value) in change)
                result[name] = value;
        return JsonSerializer.SerializeToElement(
            new
            {
                type = "OBSERVATION_RESULT",
                tenantId = tenant,
                relationshipId = relationship,
                observationResult = result,
            },
            Json
        );
    }

    [Fact]
    public async Task ADailyObservationIsRecordedOnceWithItsReceiptAndAReplayReturnsTheSameReceipt()
    {
        var (controller, ledger) = ControllerWithLedger();
        var body = Observation(Tenant, Relationship);
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var first = Assert.IsType<OkObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var replay = Assert.IsType<OkObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );

        var one = JsonSerializer.SerializeToElement(first.Value, Json);
        var again = JsonSerializer.SerializeToElement(replay.Value, Json);
        Assert.False(string.IsNullOrEmpty(one.GetProperty("receiptId").GetString()));
        Assert.False(one.GetProperty("duplicate").GetBoolean());
        Assert.True(again.GetProperty("duplicate").GetBoolean());
        Assert.Equal(
            1,
            (
                await ledger.OwnHistoryAsync(
                    new LedgerScope(Tenant, Relationship),
                    "calls",
                    default
                )
            ).Samples
        );
    }

    [Theory]
    [InlineData("metric", "Not A Metric")]
    [InlineData("unit", "x; DROP")]
    [InlineData("eventId", "short")]
    [InlineData("sequence", 0)]
    public async Task AnObservationWithAMalformedFieldIsRefusedWithAClosedCodeAndRecordsNothing(
        string field,
        object value
    )
    {
        var (controller, ledger) = ControllerWithLedger();
        var body = Observation(
            Tenant,
            Relationship,
            new Dictionary<string, object?> { [field] = value }
        );
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var result = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );
        Assert.Equal(400, result.StatusCode);
        Assert.Equal(
            "{\"code\":\"OBSERVATION_RESULT_INVALID\"}",
            JsonSerializer.Serialize(result.Value, Json)
        );
        Assert.Equal(
            0,
            (
                await ledger.OwnHistoryAsync(
                    new LedgerScope(Tenant, Relationship),
                    "calls",
                    default
                )
            ).Samples
        );
    }

    [Fact]
    public async Task AnObservationWhoseWindowIsFutureEmptyOrTooLongIsRefused()
    {
        foreach (
            var change in new Dictionary<string, object?>[]
            {
                new()
                {
                    ["windowStart"] = ObservedAt.AddDays(1),
                    ["windowEnd"] = ObservedAt.AddDays(2),
                },
                new() { ["windowStart"] = ObservedAt, ["windowEnd"] = ObservedAt },
                new() { ["windowStart"] = ObservedAt.AddDays(-40), ["windowEnd"] = ObservedAt },
            }
        )
        {
            var (controller, _) = ControllerWithLedger();
            var body = Observation(Tenant, Relationship, change);
            Sign(controller.HttpContext, body, Tenant, Relationship);
            var result = Assert.IsType<ObjectResult>(
                await controller.IngestAsync(body, CancellationToken.None)
            );
            Assert.Equal(400, result.StatusCode);
        }
    }

    [Fact]
    public async Task AnObservationForAnotherTenantThanTheSignedEnvelopeIsRefusedAndRecordsNothing()
    {
        var (controller, ledger) = ControllerWithLedger();
        var other = Guid.NewGuid();
        var body = Observation(other, Relationship);
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var result = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );
        Assert.Equal(403, result.StatusCode);
        Assert.Equal(
            0,
            (
                await ledger.OwnHistoryAsync(
                    new LedgerScope(Tenant, Relationship),
                    "calls",
                    default
                )
            ).Samples
        );
    }

    [Fact]
    public async Task TheMessageTheRuntimeCollectorSendsIsAcceptedAsTheSharedFixtureRecordsIt()
    {
        var (controller, ledger) = ControllerWithLedger();
        var fixture = JsonDocument
            .Parse(
                File.ReadAllText(
                    RepositoryPaths.Resolve("tests/fixtures/wc229/observation-result-message.json")
                )
            )
            .RootElement;
        var body = JsonSerializer.SerializeToElement(
            new
            {
                type = "OBSERVATION_RESULT",
                tenantId = Tenant,
                relationshipId = Relationship,
                observationResult = fixture.GetProperty("message"),
            },
            Json
        );
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var accepted = Assert.IsType<OkObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );
        Assert.False(
            string.IsNullOrEmpty(
                JsonSerializer
                    .SerializeToElement(accepted.Value, Json)
                    .GetProperty("receiptId")
                    .GetString()
            )
        );
        Assert.Equal(
            1,
            (
                await ledger.OwnHistoryAsync(
                    new LedgerScope(Tenant, Relationship),
                    "calls",
                    default
                )
            ).Samples
        );
    }

    [Fact]
    public async Task AnObservationBodyCannotNameAStatedDerivationSoItIsNeverAnAgentStatement()
    {
        var (controller, _) = ControllerWithLedger();
        var body = Observation(
            Tenant,
            Relationship,
            new Dictionary<string, object?> { ["derivation"] = "AGENT_STATED" }
        );
        Sign(controller.HttpContext, body, Tenant, Relationship);
        var result = Assert.IsType<ObjectResult>(
            await controller.IngestAsync(body, CancellationToken.None)
        );
        Assert.Equal(400, result.StatusCode);
    }

    private RealWorkArtifactService? _artifacts;
    private RealWorkDecisionService? _decisions;

    private (RealWorkIngestController Controller, RealWorkTimelineService Timeline) Controller(
        ResultEventPublisher? results = null,
        TimeProvider? clock = null,
        IStandingEffectGate? standing = null,
        IOwnerAlertDeclarer? ownerAlerts = null
    )
    {
        var ledger = new InMemoryRealWorkLedger();
        var artifacts = new RealWorkArtifactService(ledger, TimeProvider.System);
        var constitutional = new Mock<IRelationshipConstitutionalGateway>();
        constitutional
            .Setup(gateway =>
                gateway.AuthorizeAndRecordAsync(
                    It.IsAny<Guid>(),
                    It.IsAny<Guid>(),
                    It.IsAny<string>(),
                    It.IsAny<string>(),
                    It.IsAny<Guid>(),
                    It.IsAny<object>(),
                    It.IsAny<int>(),
                    It.IsAny<CancellationToken>()
                )
            )
            .ReturnsAsync(Guid.NewGuid());
        var decisions = new RealWorkDecisionService(
            ledger,
            artifacts,
            constitutional.Object,
            TimeProvider.System,
            standing: standing
        );
        _artifacts = artifacts;
        _decisions = decisions;
        var timeline = new RealWorkTimelineService(ledger, decisions, TimeProvider.System);
        var outcomes = new RealWorkOutcomeService(ledger, timeline, TimeProvider.System);
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = fixture.CredentialsPath,
                }
            )
            .Build();
        var controller = new RealWorkIngestController(
            new InferenceWorkloadValidator(configuration, TimeProvider.System),
            artifacts,
            timeline,
            outcomes,
            NullLogger<RealWorkIngestController>.Instance,
            results: results,
            clock: clock,
            standing: standing,
            ownerAlerts: ownerAlerts
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        return (controller, timeline);
    }

    private static JsonElement Event(
        Guid tenant,
        Guid relationship,
        Guid? workItem = null,
        string state = TimelineStates.Proposed,
        bool producesArtifact = false
    ) =>
        JsonSerializer.SerializeToElement(
            new
            {
                type = "TIMELINE_EVENT",
                tenantId = tenant,
                relationshipId = relationship,
                @event = new
                {
                    eventId = Guid.NewGuid(),
                    workItemId = workItem ?? Guid.NewGuid(),
                    workItemType = "SOCIAL_POST",
                    state,
                    occurredAt = DateTimeOffset.UtcNow,
                    producesArtifact,
                },
            },
            Json
        );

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
            ["route"] = "/" + RealWorkIngestController.Route,
            ["operation"] = RealWorkIngestController.Operation,
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = RealWorkIngestController.Purpose,
            ["actor_source"] = RealWorkIngestController.ActorSource,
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
        http.Request.Path = "/" + RealWorkIngestController.Route;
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

public sealed class RealWorkControllerTests
{
    private static RealWorkController Controller(
        bool gateEnabled,
        string? tenantItem,
        Action<RealWorkArtifactService>? seed = null
    )
    {
        var gate = new Mock<IEmploymentProtocolGate>();
        gate.Setup(value => value.Snapshot())
            .Returns(new EmploymentProtocolGateSnapshot("gate", gateEnabled, 1));
        var ledger = new InMemoryRealWorkLedger();
        var artifacts = new RealWorkArtifactService(ledger, TimeProvider.System);
        seed?.Invoke(artifacts);
        var decisions = new RealWorkDecisionService(
            ledger,
            artifacts,
            Mock.Of<IRelationshipConstitutionalGateway>(),
            TimeProvider.System
        );
        var timeline = new RealWorkTimelineService(ledger, decisions, TimeProvider.System);
        var controller = new RealWorkController(
            null!,
            gate.Object,
            null!,
            artifacts,
            decisions,
            timeline,
            new RealWorkOutcomeService(ledger, timeline, TimeProvider.System)
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        if (tenantItem is not null)
            controller.HttpContext.Items[TenantIsolationMiddleware.TenantIdItemKey] = tenantItem;
        return controller;
    }

    [Fact]
    public async Task EveryReadAnswersTheSameNotAccessibleCodeWhenTheProtocolIsOff()
    {
        var controller = Controller(false, Guid.NewGuid().ToString());
        var relationship = Guid.NewGuid();

        foreach (
            var result in new[]
            {
                await controller.ListArtifactsAsync(relationship, null, CancellationToken.None),
                await controller.GetArtifactAsync(
                    relationship,
                    Guid.NewGuid(),
                    CancellationToken.None
                ),
                await controller.GetTimelineAsync(relationship, CancellationToken.None),
                await controller.GetOutcomesAsync(relationship, CancellationToken.None),
                await controller.GetOutcomeTraceAsync(
                    relationship,
                    "claim",
                    CancellationToken.None
                ),
            }
        )
        {
            var refused = Assert.IsType<ObjectResult>(result);
            Assert.Equal(404, refused.StatusCode);
            Assert.Equal(
                "{\"code\":\"EMPLOYMENT_NOT_ACCESSIBLE\"}",
                JsonSerializer.Serialize(refused.Value)
            );
        }
        Assert.Equal("no-store", controller.Response.Headers.CacheControl.ToString());
    }

    [Fact]
    public async Task ARequestFromAnotherTenantNeverSeesAnArtifactAndGetsTheSameNotAccessibleCode()
    {
        var ownerTenant = Guid.NewGuid();
        var relationship = Guid.NewGuid();
        var artifactId = Guid.Empty;
        var controller = Controller(
            true,
            Guid.NewGuid().ToString(),
            artifacts =>
                artifactId = artifacts
                    .Propose(
                        ownerTenant,
                        relationship,
                        new ArtifactProposal(
                            "CONTENT",
                            JsonSerializer.SerializeToElement(new { text = "private offer" }),
                            "A post."
                        )
                    )
                    .ArtifactId
        );

        var result = Assert.IsType<ObjectResult>(
            await controller.GetArtifactAsync(relationship, artifactId, CancellationToken.None)
        );

        Assert.Equal(404, result.StatusCode);
        Assert.Equal(
            "{\"code\":\"EMPLOYMENT_NOT_ACCESSIBLE\"}",
            JsonSerializer.Serialize(result.Value)
        );
    }

    [Theory]
    [InlineData(null)]
    [InlineData("not-a-guid")]
    public async Task ARequestWithoutAResolvedTenantIsNotAccessible(string? tenant)
    {
        var controller = Controller(true, tenant);

        var result = Assert.IsType<ObjectResult>(
            await controller.GetTimelineAsync(Guid.NewGuid(), CancellationToken.None)
        );

        Assert.Equal(404, result.StatusCode);
    }
}
