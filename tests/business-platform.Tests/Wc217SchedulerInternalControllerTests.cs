// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §9, §12 GK-R014, GK-R015 (WC216-R046, WC216-R047; WC-217 coverage of the scheduler's signed routes)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-046

using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.BusinessPlatform.Tests.AgentOperation;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The scheduler's two routes driven as the runtime drives them: real signed workload calls, the real calendar service behind them.
/// Every refusal is a typed answer; a call that is unsigned, mis-signed or for another route never reaches the calendar.
/// </summary>
public sealed class Wc217SchedulerInternalControllerTests(OwnerGatewayIdentityFixture fixture)
    : IClassFixture<OwnerGatewayIdentityFixture>,
        IDisposable
{
    private static readonly DateOnly SlotDay = new(2026, 12, 5);
    private static readonly Guid Tenant = Harness.Tenant;
    private static readonly Guid Relationship = Harness.Relationship;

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

    private sealed class RecordingGateway : IRelationshipConstitutionalGateway
    {
        public Dictionary<Guid, string> Evidence { get; } = [];

        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            CancellationToken cancellationToken
        ) =>
            AuthorizeAndRecordAsync(
                tenantId,
                relationshipId,
                professionalType,
                actionType,
                correlationId,
                actionParameters,
                1,
                cancellationToken
            );

        public Task<Guid> AuthorizeAndRecordAsync(
            Guid tenantId,
            Guid relationshipId,
            string professionalType,
            string actionType,
            Guid correlationId,
            object actionParameters,
            int decisionSpaceVersion,
            CancellationToken cancellationToken
        )
        {
            var evidenceId = Guid.NewGuid();
            Evidence[evidenceId] = actionType;
            return Task.FromResult(evidenceId);
        }

        public Task<Guid> ValidateExecuteStepAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid artifactId,
            string artifactDigest,
            string artifactStatus,
            Guid approvalEvidenceId,
            Guid scopeEvidenceId,
            int approvalWindowHours,
            long decisionSpaceVersion,
            CancellationToken cancellationToken
        ) =>
            Evidence.GetValueOrDefault(approvalEvidenceId) == "EMPLOYMENT_ACCEPT_ARTIFACT_VERSION"
            && Evidence.GetValueOrDefault(scopeEvidenceId) == "EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY"
                ? Task.FromResult(artifactId)
                : Task.FromException<Guid>(
                    new ConstitutionalActionDeniedException("EVIDENCE_NOT_FOUND")
                );
    }

    private sealed class FixedVersions : IDecisionSpaceVersions
    {
        public long? Current(Guid tenantId, Guid relationshipId) => 7;
    }

    private sealed class Rigged(
        Harness harness,
        AgentOperationService operation,
        ItemView content,
        Func<SchedulerInternalController> controller
    )
    {
        public Harness Harness { get; } = harness;
        public AgentOperationService Operation { get; } = operation;
        public ItemView Content { get; } = content;

        public SchedulerInternalController Controller() => controller();
    }

    private AgentOperationService Service(Harness harness, bool scheduler)
    {
        var versions = new FixedVersions();
        var gateway = new RecordingGateway();
        var windows = new ApprovalWindows(
            ApprovalWindowOptions.From(
                new ConfigurationBuilder()
                    .AddInMemoryCollection(
                        new Dictionary<string, string?>
                        {
                            [ApprovalWindowOptions.HoursKey] = "24",
                            [ApprovalWindowOptions.ExtendedHoursKey] = "72",
                        }
                    )
                    .Build()
            )
        );
        var links = new InMemoryApprovedArtifactLinkStore();
        var ledger = new InMemoryRealWorkLedger();
        var artifacts = new RealWorkArtifactService(ledger, harness.Clock);
        var decisions = new RealWorkDecisionService(
            ledger,
            artifacts,
            gateway,
            harness.Clock,
            versions,
            null,
            new ApprovalExpiryPolicy(false, windows)
        );
        var approvals = new ApprovalArtifactService(
            artifacts,
            decisions,
            links,
            new InMemoryApprovedOfferStore(),
            versions,
            harness.Clock,
            new ApprovalArtifactOptions(true)
        );
        var guard = new PublishEvidenceGuard(
            new ApprovedArtifactLinks(links),
            windows,
            decisions,
            gateway,
            versions,
            new PublishGuardOptions(true)
        );
        return new AgentOperationService(
            harness.Store,
            harness.Relationships,
            harness.Limits,
            harness.Connections,
            harness.Alerts,
            harness.Clock,
            false,
            null,
            null,
            guard,
            approvals,
            new SchedulerOptions(scheduler)
        );
    }

    private async Task<Rigged> NewAsync(bool configured = true, bool service = true)
    {
        var harness = new Harness();
        await harness.ReadyAsync();
        var operation = Service(harness, service);
        var proposed = await harness.ProposeOneAsync(Harness.Content("c1"));
        var content = await operation.ApproveAsync(
            harness.Caller,
            proposed.ItemId,
            proposed.VersionNo,
            null,
            CancellationToken.None
        );
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = fixture.CredentialsPath,
                    [SchedulerOptions.EnabledKey] = configured ? "true" : null,
                }
            )
            .Build();
        return new Rigged(
            harness,
            operation,
            content,
            () =>
                new SchedulerInternalController(
                    new InferenceWorkloadValidator(configuration, TimeProvider.System),
                    operation,
                    configuration,
                    NullLogger<SchedulerInternalController>.Instance
                )
                {
                    ControllerContext = new ControllerContext
                    {
                        HttpContext = new DefaultHttpContext(),
                    },
                }
        );
    }

    private static JsonElement Json(object value) => JsonSerializer.SerializeToElement(value);

    private static int StatusOf(IActionResult result) => ((ObjectResult)result).StatusCode ?? 200;

    private static JsonElement ValueOf(IActionResult result) => Json(((ObjectResult)result).Value!);

    private static string CodeOf(IActionResult result) =>
        ValueOf(result).GetProperty("code").GetString()!;

    private Task<IActionResult> DueAsync(
        Rigged rig,
        object body,
        string? purpose = null,
        Guid? tenant = null,
        Guid? relationship = null
    )
    {
        var controller = rig.Controller();
        var json = Json(body);
        Sign(
            controller.HttpContext,
            json,
            SchedulerInternalController.PublishDueRoute,
            purpose ?? SchedulerInternalController.PublishDuePurpose,
            SchedulerInternalController.PublishDueOperation,
            tenant ?? Tenant,
            relationship ?? Relationship
        );
        return controller.PublishDueAsync(json, default);
    }

    private Task<IActionResult> ProposeAsync(Rigged rig, object body)
    {
        var controller = rig.Controller();
        var json = Json(body);
        Sign(
            controller.HttpContext,
            json,
            SchedulerInternalController.SlotProposalRoute,
            SchedulerInternalController.SlotProposalPurpose,
            SchedulerInternalController.SlotProposalOperation,
            Tenant,
            Relationship
        );
        return controller.ProposeSlotAsync(json, default);
    }

    private static object DueBody(Guid itemId, int version) =>
        new
        {
            itemId,
            version,
            requestId = Guid.NewGuid(),
        };

    private static Dictionary<string, object?> SlotBody(ItemView content) =>
        new()
        {
            ["contentId"] = content.ItemId,
            ["version"] = content.ApprovedVersionNo,
            ["platformId"] = "FACEBOOK",
            ["date"] = SlotDay.ToString("yyyy-MM-dd"),
            ["plannerReason"] = "QUIET_WINDOW",
            ["requestId"] = Guid.NewGuid(),
        };

    private static async Task<Guid> ProposedSlotAsync(Rigged rig, AgentOperationService operation)
    {
        var slot = await operation.ProposeSlotAsync(
            new OperationCaller(Tenant, Relationship, Guid.Empty, SchedulerActor.Name, "delegate"),
            new SlotProposal(
                rig.Content.ItemId,
                rig.Content.ApprovedVersionNo,
                "FACEBOOK",
                SlotDay,
                null
            ),
            default
        );
        return slot.ItemId;
    }

    // ───────────────────────── slot proposals ─────────────────────────

    [Fact]
    public async Task ASignedSlotProposalWritesAProposalTheOwnerMustConfirmAndAReplayIsTheSameSlot()
    {
        var rig = await NewAsync();

        var first = await ProposeAsync(rig, SlotBody(rig.Content));
        var again = await ProposeAsync(rig, SlotBody(rig.Content));

        Assert.Equal(200, StatusOf(first));
        var value = ValueOf(first);
        Assert.Equal("SCHEDULED", value.GetProperty("state").GetString());
        Assert.True(value.GetProperty("proposal").GetBoolean());
        Assert.Equal("2026-12-05", value.GetProperty("date").GetString());
        Assert.Equal(
            value.GetProperty("itemId").GetGuid(),
            ValueOf(again).GetProperty("itemId").GetGuid()
        );
        Assert.Single(
            await rig.Harness.Service.ListAsync(rig.Harness.Caller, "SLOT", CancellationToken.None)
        );
    }

    [Fact]
    public async Task ASlotProposalTheCalendarRefusesIsAnErrorCodeAndWritesNothing()
    {
        var rig = await NewAsync();
        var unknownReason = SlotBody(rig.Content);
        unknownReason["plannerReason"] = "ANYTHING_ELSE";
        var unapproved = SlotBody(rig.Content);
        unapproved["version"] = rig.Content.ApprovedVersionNo + 1;
        var missingItem = SlotBody(rig.Content);
        missingItem["contentId"] = Guid.NewGuid();
        var otherPlatform = SlotBody(rig.Content);
        otherPlatform["platformId"] = "INSTAGRAM";

        var reason = await ProposeAsync(rig, unknownReason);
        var stale = await ProposeAsync(rig, unapproved);
        var missing = await ProposeAsync(rig, missingItem);
        var platform = await ProposeAsync(rig, otherPlatform);

        Assert.Equal((400, AgentOperationCodes.Invalid), (StatusOf(reason), CodeOf(reason)));
        Assert.Equal((409, AgentOperationCodes.NotApproved), (StatusOf(stale), CodeOf(stale)));
        Assert.Equal((404, AgentOperationCodes.NotFound), (StatusOf(missing), CodeOf(missing)));
        Assert.Equal(409, StatusOf(platform));
        Assert.Empty(
            await rig.Harness.Service.ListAsync(rig.Harness.Caller, "SLOT", CancellationToken.None)
        );
    }

    public static IEnumerable<object[]> InvalidSlotBodies()
    {
        yield return ["version", 0];
        yield return ["requestId", Guid.Empty];
        yield return ["date", "tomorrow"];
        yield return ["unexpected", 1];
        yield return ["platformId", 7];
    }

    [Theory]
    [MemberData(nameof(InvalidSlotBodies))]
    public async Task AnInvalidSlotProposalBodyIsRequestInvalid(string name, object value)
    {
        var rig = await NewAsync();
        var body = SlotBody(rig.Content);
        body[name] = value;

        var result = await ProposeAsync(rig, body);

        Assert.Equal((400, "request_invalid"), (StatusOf(result), CodeOf(result)));
        Assert.Empty(
            await rig.Harness.Service.ListAsync(rig.Harness.Caller, "SLOT", CancellationToken.None)
        );
    }

    // ───────────────────────── publish-due ─────────────────────────

    [Fact]
    public async Task ASignedPublishDueOfAConfirmedSlotPostsOnceAndAReplayReturnsTheSameReceipt()
    {
        var rig = await NewAsync();
        var slotId = await ProposedSlotAsync(rig, rig.Operation);
        await rig.Operation.SetPublishAuthorityAsync(
            rig.Harness.Caller,
            true,
            CancellationToken.None
        );
        await rig.Operation.ConfirmScopeAsync(
            rig.Harness.Caller,
            slotId,
            null,
            CancellationToken.None
        );

        var first = await DueAsync(rig, DueBody(slotId, rig.Content.ApprovedVersionNo));
        var replay = await DueAsync(rig, DueBody(slotId, rig.Content.ApprovedVersionNo));

        Assert.Equal(200, StatusOf(first));
        var value = ValueOf(first);
        Assert.Equal("PUBLISHED", value.GetProperty("state").GetString());
        Assert.Equal(JsonValueKind.Null, value.GetProperty("code").ValueKind);
        Assert.Equal("post-1", value.GetProperty("receiptRef").GetString());
        Assert.Equal("post-1", ValueOf(replay).GetProperty("receiptRef").GetString());
        Assert.Single(rig.Harness.Connections.Messages);
    }

    [Fact]
    public async Task EveryRefusalOfThePublishIsATypedAnswerAndNothingIsPosted()
    {
        var rig = await NewAsync();
        var slotId = await ProposedSlotAsync(rig, rig.Operation);
        var version = rig.Content.ApprovedVersionNo;

        var noAuthority = await DueAsync(rig, DueBody(slotId, version));
        await rig.Operation.SetPublishAuthorityAsync(
            rig.Harness.Caller,
            true,
            CancellationToken.None
        );
        var notConfirmed = await DueAsync(rig, DueBody(slotId, version));
        var stale = await DueAsync(rig, DueBody(slotId, version + 1));
        var unknown = await DueAsync(rig, DueBody(Guid.NewGuid(), version));
        var notASlot = await DueAsync(rig, DueBody(rig.Harness.Caller.RelationshipId, version));

        Assert.All(
            new[] { noAuthority, notConfirmed, stale, unknown },
            result => Assert.Equal(200, StatusOf(result))
        );
        Assert.Equal(PublishDueCodes.PublishAuthorityMissing, CodeOf(noAuthority));
        Assert.Equal(PublishDueCodes.ScopeNotConfirmed, CodeOf(notConfirmed));
        Assert.Equal(PublishDueCodes.NotApproved, CodeOf(stale));
        Assert.Equal(PublishDueCodes.NotFound, CodeOf(unknown));
        Assert.Equal("REFUSED", ValueOf(notConfirmed).GetProperty("state").GetString());
        Assert.Equal(200, StatusOf(notASlot));
        Assert.Empty(rig.Harness.Connections.Messages);
    }

    [Fact]
    public async Task ASandboxRefusalAndARevokedConnectionAreTypedAnswers()
    {
        var rig = await NewAsync();
        var slotId = await ProposedSlotAsync(rig, rig.Operation);
        var version = rig.Content.ApprovedVersionNo;
        await rig.Operation.SetPublishAuthorityAsync(
            rig.Harness.Caller,
            true,
            CancellationToken.None
        );
        await rig.Harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default,
            CancellationToken.None
        );
        var sandbox = await DueAsync(rig, DueBody(slotId, version));
        await rig.Harness.Service.SaveSettingsAsync(
            "founder",
            AgentOperationSettings.Default with
            {
                SandboxAccountIds = ["page-1"],
            },
            CancellationToken.None
        );
        await rig.Operation.ConfirmScopeAsync(
            rig.Harness.Caller,
            slotId,
            null,
            CancellationToken.None
        );
        rig.Harness.Connections.NeedsRepairOnPublish = true;
        var revoked = await DueAsync(rig, DueBody(slotId, version));
        rig.Harness.Connections.NeedsRepairOnPublish = false;
        rig.Harness.Connections.Explode = true;
        var failed = await DueAsync(rig, DueBody(slotId, version));

        Assert.Equal(PublishDueCodes.SandboxOnly, CodeOf(sandbox));
        Assert.Equal(PublishDueCodes.NotConnected, CodeOf(revoked));
        Assert.Equal(200, StatusOf(failed));
        Assert.Empty(rig.Harness.Connections.Messages);
    }

    public static IEnumerable<object[]> InvalidDueBodies()
    {
        yield return [new { version = 1, requestId = Guid.NewGuid() }];
        yield return
        [
            new
            {
                itemId = Guid.NewGuid(),
                version = 0,
                requestId = Guid.NewGuid(),
            },
        ];
        yield return
        [
            new
            {
                itemId = Guid.NewGuid(),
                version = 1,
                requestId = Guid.Empty,
            },
        ];
        yield return
        [
            new
            {
                itemId = Guid.NewGuid(),
                version = "one",
                requestId = Guid.NewGuid(),
            },
        ];
        yield return
        [
            new
            {
                itemId = Guid.NewGuid(),
                version = 1,
                requestId = Guid.NewGuid(),
                unexpected = true,
            },
        ];
        yield return [new[] { 1, 2 }];
    }

    [Theory]
    [MemberData(nameof(InvalidDueBodies))]
    public async Task AnInvalidPublishDueBodyIsRequestInvalid(object body)
    {
        var rig = await NewAsync();

        var result = await DueAsync(rig, body);

        Assert.Equal((400, "request_invalid"), (StatusOf(result), CodeOf(result)));
        Assert.Empty(rig.Harness.Connections.Messages);
    }

    [Fact]
    public async Task WithTheCalendarsOwnSchedulerSwitchOffTheRoutesAnswerWithTheNotEnabledCode()
    {
        var rig = await NewAsync(service: false);
        var slotId = Guid.NewGuid();

        var due = await DueAsync(rig, DueBody(slotId, 1));
        var propose = await ProposeAsync(rig, SlotBody(rig.Content));

        Assert.Equal((404, AgentOperationCodes.NotEnabled), (StatusOf(due), CodeOf(due)));
        Assert.Equal((404, AgentOperationCodes.NotEnabled), (StatusOf(propose), CodeOf(propose)));
    }

    // ───────────────────────── the switch and the signature ─────────────────────────

    [Fact]
    public async Task WithTheSwitchOffEveryRouteAnswersAsIfItDidNotExistBeforeAnySignatureIsRead()
    {
        var rig = await NewAsync(configured: false);
        var controller = rig.Controller();
        var body = Json(DueBody(Guid.NewGuid(), 1));

        var due = await controller.PublishDueAsync(body, default);
        var forItem = await controller.PublishDueForItemAsync(Guid.NewGuid(), body, default);
        var propose = await controller.ProposeSlotAsync(Json(SlotBody(rig.Content)), default);

        foreach (var result in new[] { due, forItem, propose })
        {
            Assert.Equal((404, "not_enabled"), (StatusOf(result), CodeOf(result)));
        }
    }

    [Fact]
    public async Task AnUnsignedCallIsAuthorityDeniedAndNeverReachesTheCalendar()
    {
        var rig = await NewAsync();
        var controller = rig.Controller();
        controller.HttpContext.Request.Method = "POST";
        controller.HttpContext.Request.Path = SchedulerInternalController.PublishDueRoute;

        var result = await controller.PublishDueAsync(Json(DueBody(Guid.NewGuid(), 1)), default);

        Assert.Equal((403, "SCHEDULER_AUTHORITY_DENIED"), (StatusOf(result), CodeOf(result)));
    }

    [Fact]
    public async Task ACallSignedForAnotherRouteOrPurposeOrWithoutAScopeIsAuthorityDenied()
    {
        var rig = await NewAsync();
        var body = Json(DueBody(Guid.NewGuid(), 1));
        var otherRoute = rig.Controller();
        Sign(
            otherRoute.HttpContext,
            body,
            SchedulerInternalController.SlotProposalRoute,
            SchedulerInternalController.PublishDuePurpose,
            SchedulerInternalController.PublishDueOperation,
            Tenant,
            Relationship
        );

        var routed = await otherRoute.PublishDueAsync(body, default);
        var purposed = await DueAsync(
            rig,
            DueBody(Guid.NewGuid(), 1),
            purpose: SchedulerInternalController.SlotProposalPurpose
        );
        var noTenant = await DueAsync(rig, DueBody(Guid.NewGuid(), 1), tenant: Guid.Empty);
        var noRelationship = await DueAsync(
            rig,
            DueBody(Guid.NewGuid(), 1),
            relationship: Guid.Empty
        );

        foreach (var result in new[] { routed, purposed, noTenant, noRelationship })
        {
            Assert.Equal((403, "SCHEDULER_AUTHORITY_DENIED"), (StatusOf(result), CodeOf(result)));
        }
    }

    [Fact]
    public async Task ABodyThatNamesAPropertyTwiceIsAuthorityDeniedAndTheColonRouteHasNoGrant()
    {
        var rig = await NewAsync();
        var itemId = Guid.NewGuid();
        using var duplicate = JsonDocument.Parse(
            $$"""{"itemId":"{{itemId}}","itemId":"{{itemId}}","version":1}"""
        );
        var twice = await rig.Controller().PublishDueAsync(duplicate.RootElement.Clone(), default);
        var colon = rig.Controller();
        var body = Json(new { version = 1, requestId = Guid.NewGuid() });
        var path = $"/internal/v1/agent-operation/items/{itemId:D}:publish-due";
        Sign(
            colon.HttpContext,
            body,
            path,
            SchedulerInternalController.PublishDuePurpose,
            SchedulerInternalController.PublishDueOperation,
            Tenant,
            Relationship
        );

        var viaColon = await colon.PublishDueForItemAsync(itemId, body, default);

        Assert.Equal((403, "SCHEDULER_AUTHORITY_DENIED"), (StatusOf(twice), CodeOf(twice)));
        Assert.Equal((403, "SCHEDULER_AUTHORITY_DENIED"), (StatusOf(viaColon), CodeOf(viaColon)));
    }

    private void Sign(
        HttpContext http,
        JsonElement body,
        string route,
        string purpose,
        string operation,
        Guid tenant,
        Guid relationship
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
            ["route"] = route,
            ["operation"] = operation,
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = purpose,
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
        http.Request.Path = route;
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
