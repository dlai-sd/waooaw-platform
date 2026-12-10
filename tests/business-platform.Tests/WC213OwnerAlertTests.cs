// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R049, WC213-R050, WC213-R053, WC213-R054, WC213-R055, WC213-R056, WC213-R057, WC213-R059
// Constitutional basis: C-001, C-049, C-059, C-063, C-076

using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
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
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class WC213AlertBodyComposerTests
{
    private static AlertBodyInput Digest(string? language, int count = 8, params string[] titles) =>
        new(
            AlertSignals.ApprovalsWaiting,
            language,
            count,
            ApprovalDigestBuilder.EstimateMinutes(count),
            titles.Select(title => new AlertBodyItem(title)).ToArray()
        );

    [Theory]
    [InlineData("en-IN", "waiting for your approval", "en-IN")]
    [InlineData("hi-IN", "आपकी मंज़ूरी के लिए", "hi-IN")]
    [InlineData("mr", "तुमच्या मंजुरीसाठी", "mr-IN")]
    [InlineData(null, "waiting for your approval", "en-IN")]
    public void TheBodyIsComposedInTheOwnersLanguageWhenKnown(
        string? requested,
        string expectedText,
        string expectedLanguage
    )
    {
        var body = AlertBodyComposer.Compose(Digest(requested, 8, "Spring offer post"));

        Assert.Contains(expectedText, body.Text);
        Assert.Equal(expectedLanguage, body.Language);
        Assert.False(body.FellBackToEnglish);
    }

    [Fact]
    public void AnUnsupportedLanguageFallsBackToEnglishAndSaysSo()
    {
        var body = AlertBodyComposer.Compose(Digest("fr-FR", 3, "A post"));

        Assert.Equal("en-IN", body.Language);
        Assert.True(body.FellBackToEnglish);
        Assert.Contains("waiting for your approval", body.Text);
    }

    [Theory]
    [InlineData(AlertSignals.ApprovalsWaiting)]
    [InlineData(AlertSignals.SafetyConcern)]
    [InlineData(AlertSignals.ExecutionSlipped)]
    [InlineData(AlertSignals.ConnectionAction)]
    [InlineData(AlertSignals.WeeklyNote)]
    [InlineData(AlertSignals.Nudge)]
    public void EveryBodyOffersOneClearNextStepAndNeverApprovesARoutine(string signal)
    {
        foreach (var language in AlertBodyComposer.SupportedLanguages)
        {
            var body = AlertBodyComposer.Compose(
                new AlertBodyInput(
                    signal,
                    language,
                    2,
                    1,
                    [new AlertBodyItem("A post", Guid.NewGuid())]
                )
            );

            Assert.Equal(body.Actions[0], body.NextStep);
            Assert.DoesNotContain(body.Actions, action => action.Contains("approve_routine"));
            Assert.True(body.Text.Length <= AlertBodyComposer.MaximumLength);
            Assert.Contains(
                body.NextStep,
                signal == AlertSignals.ApprovalsWaiting ? new[] { "review_all" } : new[] { "open" }
            );
        }
    }

    [Fact]
    public void ADigestListsAtMostThreeTitlesAndCountsTheRest()
    {
        var body = AlertBodyComposer.Compose(
            Digest("en-IN", 8, "One", "Two", "Three", "Four", "Five")
        );

        Assert.Contains("One; Two; Three and 5 more", body.Text);
        Assert.DoesNotContain("Four", body.Text);
    }

    [Fact]
    public void ADigestNamesCountsAndTitlesOnlyNeverContactDetailOrCustomerText()
    {
        var body = AlertBodyComposer.Compose(
            Digest(
                "en-IN",
                3,
                "Call Ravi on +919812345678",
                "Reply to anita@example.com",
                "See https://example.com/offer"
            )
        );

        Assert.DoesNotContain("9198", body.Text);
        Assert.DoesNotContain("@", body.Text);
        Assert.DoesNotContain("http", body.Text);
        Assert.Contains("an item", body.Text);
    }

    [Fact]
    public void TheDigestReplacesTheTitleOfAnyCustomerMessageWithAGenericPhrase()
    {
        var digest = ApprovalDigestBuilder.Compose(
            [
                new ApprovalDigestItem(
                    Guid.NewGuid(),
                    "MESSAGE_REPLY",
                    "Thanks Priya, your order 4411 ships today"
                ),
                new ApprovalDigestItem(Guid.NewGuid(), "CONTENT", "Diwali offer post"),
            ],
            "2026-12-10",
            "en-IN"
        );

        Assert.Equal(2, digest.Count);
        Assert.Contains("a customer message", digest.Body.Text);
        Assert.Contains("Diwali offer post", digest.Body.Text);
        Assert.DoesNotContain("Priya", digest.Body.Text);
        Assert.DoesNotContain("4411", digest.Body.Text);
    }

    [Fact]
    public void AnUnknownSignalIsRefusedByTheComposer() =>
        Assert.Throws<ArgumentException>(() =>
            AlertBodyComposer.Compose(new AlertBodyInput("NOT_A_SIGNAL", "en-IN"))
        );
}

public sealed class WC213DeclaredAlertServiceTests
{
    private static readonly Guid Tenant = Guid.NewGuid();
    private static readonly Guid Relationship = Guid.NewGuid();

    private sealed class FakeDigestSource : IApprovalDigestSource
    {
        public List<ApprovalDigestItem> Items { get; } = [];

        public Task<IReadOnlyList<ApprovalDigestItem>> ListWaitingAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken cancellationToken
        ) => Task.FromResult<IReadOnlyList<ApprovalDigestItem>>(Items.ToArray());

        public void Wait(int count)
        {
            Items.Clear();
            for (var index = 1; index <= count; index++)
                Items.Add(new ApprovalDigestItem(Guid.NewGuid(), "CONTENT", $"Post {index}"));
        }
    }

    private sealed class FixedLanguage(string? language) : IOwnerLanguageSource
    {
        public Task<string?> GetAsync(
            Guid tenantId,
            Guid? relationshipId,
            CancellationToken cancellationToken
        ) => Task.FromResult(language);
    }

    private sealed class ThrowingSender : IAlertWhatsAppSender
    {
        public bool Available => true;

        public Task<bool> SendAsync(
            AlertSendRequest request,
            CancellationToken cancellationToken
        ) => throw new InvalidOperationException("the provider is down");
    }

    private sealed class ExhaustedAllowance : IProactiveAllowance
    {
        public Task<AllowanceOutcome> ConsumeAsync(
            Guid tenantId,
            Guid? relationshipId,
            string idempotencyKey,
            CancellationToken cancellationToken
        ) => Task.FromResult(AllowanceOutcome.Exhausted);
    }

    private sealed class GrantedAllowance : IProactiveAllowance
    {
        public Task<AllowanceOutcome> ConsumeAsync(
            Guid tenantId,
            Guid? relationshipId,
            string idempotencyKey,
            CancellationToken cancellationToken
        ) => Task.FromResult(AllowanceOutcome.Consumed);
    }

    private sealed record Harness(
        AgentDeclaredAlertService Service,
        AlertPolicyService Policy,
        InMemoryEmploymentRelationshipFactory Factory,
        FakeDigestSource Source
    );

    private static Harness Create(
        bool enabled = true,
        string? language = null,
        bool gateOpen = false,
        IProactiveAllowance? allowance = null,
        IAlertWhatsAppSender? sender = null
    )
    {
        var factory = new InMemoryEmploymentRelationshipFactory(Guid.NewGuid().ToString("N"));
        var clock = new Mock<TimeProvider>();
        clock
            .Setup(value => value.GetUtcNow())
            .Returns(new DateTimeOffset(2026, 12, 10, 6, 30, 0, TimeSpan.Zero));
        var policy = new AlertPolicyService(
            factory,
            Options.Create(new AlertDeliveryOptions { ProactiveWhatsAppEnabled = gateOpen }),
            allowance ?? new UnavailableProactiveAllowance(),
            sender ?? new ClosedAlertWhatsAppSender(),
            clock.Object
        );
        var source = new FakeDigestSource();
        var languages = new FixedLanguage(language);
        var service = new AgentDeclaredAlertService(
            policy,
            new ApprovalDigestBuilder(source, languages),
            languages,
            factory,
            Options.Create(new AgentDeclaredAlertOptions { Enabled = enabled }),
            clock.Object
        );
        return new Harness(service, policy, factory, source);
    }

    private static DeclareAlertRequest Declaration(
        string signal = AlertSignals.ApprovalsWaiting,
        string severity = "HIGH",
        string period = "2026-12-10",
        string category = "APPROVALS"
    ) =>
        new(
            Tenant,
            Relationship,
            signal,
            severity,
            period,
            category,
            "ALERTS",
            null,
            new DeclareAlertContext()
        );

    [Fact]
    public async Task EightWaitingApprovalsGiveOnePrimaryMessageAndANinthUpdatesTheSameAlert()
    {
        var harness = Create();
        harness.Source.Wait(8);

        var first = await harness.Service.DeclareAsync(Declaration(), default);
        harness.Source.Wait(9);
        var ninth = await harness.Service.DeclareAsync(Declaration(), default);

        Assert.False(first.Deduplicated);
        Assert.True(ninth.Deduplicated);
        Assert.Equal(first.AlertId, ninth.AlertId);
        Assert.Equal(AlertClasses.ActionRequired, first.Class);
        await using var db = harness.Factory.CreateDbContext();
        var alert = Assert.Single(db.CustomerAlerts);
        Assert.Contains("9 items are waiting", alert.DueMeaning);
        Assert.Equal("UNREAD", alert.ReadState);
        Assert.Equal(2, alert.Version);
    }

    [Fact]
    public async Task ADigestForTheNextDayIsANewAlertAndADayWithNothingWaitingRaisesNone()
    {
        var harness = Create();
        harness.Source.Wait(2);
        var today = await harness.Service.DeclareAsync(Declaration(), default);
        var tomorrow = await harness.Service.DeclareAsync(
            Declaration(period: "2026-12-11"),
            default
        );
        harness.Source.Items.Clear();

        var empty = await Assert.ThrowsAsync<AlertDeclarationException>(() =>
            harness.Service.DeclareAsync(Declaration(period: "2026-12-12"), default)
        );

        Assert.NotEqual(today.AlertId, tomorrow.AlertId);
        Assert.Equal("ALERT_NOTHING_WAITING", empty.Code);
        await using var db = harness.Factory.CreateDbContext();
        Assert.Equal(2, db.CustomerAlerts.Count());
    }

    [Fact]
    public async Task TheSameDeclarationTwiceReturnsTheSameAlertAsDeduplicated()
    {
        var harness = Create();

        var first = await harness.Service.DeclareAsync(
            Declaration(AlertSignals.Nudge, "MEDIUM", "topic-a:2026-W50", "NUDGE"),
            default
        );
        var second = await harness.Service.DeclareAsync(
            Declaration(AlertSignals.Nudge, "MEDIUM", "topic-a:2026-W50", "NUDGE"),
            default
        );

        Assert.False(first.Deduplicated);
        Assert.True(second.Deduplicated);
        Assert.Equal(first.AlertId, second.AlertId);
        Assert.Equal(AlertClasses.AtRisk, second.Class);
        await using var db = harness.Factory.CreateDbContext();
        Assert.Single(db.CustomerAlerts);
    }

    [Fact]
    public async Task TheBodyIsComposedInTheOwnersLanguage()
    {
        var harness = Create(language: "mr-IN");
        harness.Source.Wait(3);

        await harness.Service.DeclareAsync(Declaration(), default);

        await using var db = harness.Factory.CreateDbContext();
        Assert.Contains("तुमच्या मंजुरीसाठी", Assert.Single(db.CustomerAlerts).DueMeaning);
    }

    [Fact]
    public async Task ASafetyConcernIsAFloorAlertTheProducerCannotDowngrade()
    {
        var harness = Create();

        var result = await harness.Service.DeclareAsync(
            Declaration(AlertSignals.SafetyConcern, "INFO", "event-7", "SAFETY"),
            default
        );

        Assert.Equal(AlertClasses.Floor, result.Class);
        await using var db = harness.Factory.CreateDbContext();
        var alert = Assert.Single(db.CustomerAlerts);
        Assert.Equal("CRITICAL", alert.Severity);
        Assert.Equal("SAFETY", alert.Category);
    }

    [Fact]
    public async Task WithTheSwitchOffNothingIsDeclaredAndNothingIsWritten()
    {
        var harness = Create(enabled: false);
        harness.Source.Wait(2);

        var error = await Assert.ThrowsAsync<AlertDeclarationException>(() =>
            harness.Service.DeclareAsync(Declaration(), default)
        );

        Assert.Equal("ALERT_DECLARATIONS_DISABLED", error.Code);
        await using var db = harness.Factory.CreateDbContext();
        Assert.Empty(db.CustomerAlerts);
    }

    [Fact]
    public async Task AnUnknownSignalIsRefusedAndNeverGuessed()
    {
        var harness = Create();

        var error = await Assert.ThrowsAsync<AlertDeclarationException>(() =>
            harness.Service.DeclareAsync(Declaration("MADE_UP_SIGNAL"), default)
        );

        Assert.Equal("ALERT_SOURCE_UNKNOWN", error.Code);
    }

    [Fact]
    public async Task AFailingWhatsAppSendLeavesThePortalDeliveryAndRecordsAFailedDelivery()
    {
        var harness = Create(
            gateOpen: true,
            allowance: new GrantedAllowance(),
            sender: new ThrowingSender()
        );

        var outcome = await harness.Policy.RaiseAsync(
            new AlertEvent(
                AlertSources.AgentDeclared,
                Tenant,
                Relationship,
                AlertSignals.ExecutionSlipped,
                "MEDIUM",
                "artifact-1",
                "A scheduled item did not go out.",
                "EXECUTION"
            ),
            whatsAppConsent: true,
            stopReceived: false,
            default
        );

        Assert.Equal(WhatsAppDecisions.SenderUnavailable, outcome.WhatsAppDecision);
        await using var db = harness.Factory.CreateDbContext();
        Assert.Single(db.CustomerAlerts);
        var deliveries = db.AlertDeliveries.OrderBy(value => value.Channel).ToList();
        var portal = Assert.Single(deliveries, value => value.Channel == "portal");
        var whatsApp = Assert.Single(deliveries, value => value.Channel == "whatsapp_text");
        Assert.Equal(AlertDeliveryEvents.Delivered, AlertDeliveryEvents.NameOf(portal));
        Assert.Equal(AlertDeliveryEvents.Failed, AlertDeliveryEvents.NameOf(whatsApp));
    }

    [Fact]
    public async Task AnExhaustedAllowanceKeepsTheAlertInThePortalOnly()
    {
        var harness = Create(
            gateOpen: true,
            allowance: new ExhaustedAllowance(),
            sender: new ThrowingSender()
        );

        var outcome = await harness.Policy.RaiseAsync(
            new AlertEvent(
                AlertSources.AgentDeclared,
                Tenant,
                Relationship,
                AlertSignals.ApprovalsWaiting,
                "HIGH",
                "2026-12-10",
                "Items are waiting.",
                "APPROVALS"
            ),
            whatsAppConsent: true,
            stopReceived: false,
            default
        );

        Assert.Equal(WhatsAppDecisions.AllowanceExhausted, outcome.WhatsAppDecision);
        await using var db = harness.Factory.CreateDbContext();
        Assert.Single(db.CustomerAlerts);
        Assert.DoesNotContain(db.AlertDeliveries, value => value.Channel == "whatsapp_text");
    }
}

public sealed class WC213AlertDeclareControllerTests(OwnerGatewayIdentityFixture fixture)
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

    private (
        AlertDeclareController Controller,
        InMemoryEmploymentRelationshipFactory Factory
    ) Create()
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
            Options.Create(new AgentDeclaredAlertOptions { Enabled = true }),
            clock.Object
        );
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = fixture.CredentialsPath,
                }
            )
            .Build();
        var controller = new AlertDeclareController(
            new InferenceWorkloadValidator(configuration, TimeProvider.System),
            service,
            NullLogger<AlertDeclareController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        return (controller, factory);
    }

    private static JsonElement Body(Action<Dictionary<string, object?>>? change = null)
    {
        var body = new Dictionary<string, object?>
        {
            ["schemaVersion"] = "1.0",
            ["tenantId"] = Tenant,
            ["relationshipId"] = Relationship,
            ["source"] = "AGENT_DECLARED",
            ["signal"] = "NUDGE",
            ["severity"] = "MEDIUM",
            ["period"] = "topic-a:2026-W50",
            ["category"] = "NUDGE",
            ["destinationSurface"] = "ALERTS",
        };
        change?.Invoke(body);
        return JsonSerializer.SerializeToElement(body, Json);
    }

    [Theory]
    [InlineData("class")]
    [InlineData("alertClass")]
    [InlineData("channel")]
    [InlineData("channels")]
    [InlineData("whatsappDecision")]
    public async Task ARequestThatNamesAClassOrAChannelIsRefusedAndWritesNothing(string field)
    {
        var (controller, factory) = Create();
        var body = Body(value =>
            value[field] = field.StartsWith("channel", StringComparison.Ordinal)
                ? (object)new[] { "whatsapp" }
                : "FLOOR"
        );
        Sign(controller.HttpContext, body);

        var result = Assert.IsType<ObjectResult>(await controller.DeclareAsync(body, default));

        Assert.Equal(400, result.StatusCode);
        Assert.Equal(
            "{\"code\":\"ALERT_CLASS_NOT_ALLOWED\"}",
            JsonSerializer.Serialize(result.Value, Json)
        );
        await using var db = factory.CreateDbContext();
        Assert.Empty(db.CustomerAlerts);
    }

    [Fact]
    public async Task AnUnknownSignalIsRefusedWithTheClosedCode()
    {
        var (controller, factory) = Create();
        var body = Body(value => value["signal"] = "SOMETHING_ELSE");
        Sign(controller.HttpContext, body);

        var result = Assert.IsType<ObjectResult>(await controller.DeclareAsync(body, default));

        Assert.Equal(400, result.StatusCode);
        Assert.Equal(
            "{\"code\":\"ALERT_SOURCE_UNKNOWN\"}",
            JsonSerializer.Serialize(result.Value, Json)
        );
        await using var db = factory.CreateDbContext();
        Assert.Empty(db.CustomerAlerts);
    }

    [Fact]
    public async Task ASignedDeclarationAnswersThePoliciesClassAndIsIdempotent()
    {
        var (controller, factory) = Create();
        var body = Body();
        Sign(controller.HttpContext, body);
        var first = Assert.IsType<OkObjectResult>(await controller.DeclareAsync(body, default));
        Sign(controller.HttpContext, body);
        var second = Assert.IsType<OkObjectResult>(await controller.DeclareAsync(body, default));

        var firstJson = JsonSerializer.SerializeToElement(first.Value, Json);
        var secondJson = JsonSerializer.SerializeToElement(second.Value, Json);
        Assert.Equal("AT_RISK", firstJson.GetProperty("class").GetString());
        Assert.False(firstJson.GetProperty("deduplicated").GetBoolean());
        Assert.True(secondJson.GetProperty("deduplicated").GetBoolean());
        Assert.Equal(
            firstJson.GetProperty("alertId").GetGuid(),
            secondJson.GetProperty("alertId").GetGuid()
        );
        Assert.Equal(
            new[] { "portal" },
            firstJson.GetProperty("channels").EnumerateArray().Select(value => value.GetString()!)
        );
        await using var db = factory.CreateDbContext();
        Assert.Single(db.CustomerAlerts);
    }

    [Fact]
    public async Task ABodyNamingAnotherTenantThanTheSignedEnvelopeIsDenied()
    {
        var (controller, factory) = Create();
        var body = Body(value => value["tenantId"] = Guid.NewGuid());
        Sign(controller.HttpContext, body);

        var result = Assert.IsType<ObjectResult>(await controller.DeclareAsync(body, default));

        Assert.Equal(403, result.StatusCode);
        await using var db = factory.CreateDbContext();
        Assert.Empty(db.CustomerAlerts);
    }

    [Fact]
    public async Task AnUnsignedCallIsDenied()
    {
        var (controller, _) = Create();

        var result = Assert.IsType<ObjectResult>(await controller.DeclareAsync(Body(), default));

        Assert.Equal(403, result.StatusCode);
    }

    private void Sign(HttpContext http, JsonElement body)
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
            ["route"] = "/" + AlertDeclareController.Route,
            ["operation"] = AlertDeclareController.Operation,
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = AlertDeclareController.Purpose,
            ["actor_source"] = AlertDeclareController.ActorSource,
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
        http.Request.Path = "/" + AlertDeclareController.Route;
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
