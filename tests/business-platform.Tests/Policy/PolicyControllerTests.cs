// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §5, §5.1, §5.2, §8, §9 (WC216-R001, WC216-R015, WC216-R023, WC216-R024, WC216-R027)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-046

using System.Security.Claims;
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
using Waooaw.BusinessPlatform.Services.PlatformAccess;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.WorkloadIdentity;
using Xunit;
using static Waooaw.BusinessPlatform.Tests.Policy.Wc216P2Kit;

namespace Waooaw.BusinessPlatform.Tests.Policy;

public sealed class PolicyControllerTests(OwnerGatewayIdentityFixture fixture)
    : IClassFixture<OwnerGatewayIdentityFixture>,
        IDisposable
{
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

    private sealed class FakeService(bool enabled = true) : IPolicyCheckService
    {
        public bool Enabled => enabled;

        public PolicyCheckRequest? Last { get; private set; }

        public Func<PolicyCheckResult> Answer { get; set; } = () => Result(PolicyVerdict.Allow);

        public Task<PolicyCheckResult> CheckAsync(PolicyCheckRequest request, CancellationToken ct)
        {
            Last = request;
            return Task.FromResult(Answer());
        }

        public Task<PolicyCheckResult> RecheckAsync(
            PolicyCheckRequest request,
            CancellationToken ct
        ) => CheckAsync(request, ct);
    }

    private static PolicyCheckResult Result(PolicyVerdict verdict) =>
        new(
            verdict,
            "v1",
            Digest,
            [
                new PolicyFinding(
                    "claims.domain",
                    verdict == PolicyVerdict.Allow ? "pass" : "fail",
                    "no guaranteed results",
                    "soften it",
                    null
                ),
            ],
            [new RequiredChange("Guaranteed glow", "A look made for your day")],
            [new PolicyAlternative("APPROVED_TEMPLATE", "trial_followup_v2")],
            verdict == PolicyVerdict.HoldForOwner
                ? new PolicyHandover("Extra discount asked", ["APPROVE", "DECLINE"])
                : null,
            "stored"
        );

    private PolicyController Controller(
        IPolicyCheckService service,
        IPolicyVerdictStore? verdicts = null
    )
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = fixture.CredentialsPath,
                }
            )
            .Build();
        return new PolicyController(
            new PolicyWorkloadAuthority(
                new InferenceWorkloadValidator(configuration, TimeProvider.System)
            ),
            service,
            verdicts ?? new InMemoryPolicyVerdictStore(),
            NullLogger<PolicyController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
    }

    private static Dictionary<string, object?> CheckBody(Guid? relationship = null) =>
        new()
        {
            ["schemaVersion"] = "1.0.0",
            ["relationshipId"] = relationship ?? Relationship,
            ["artifactId"] = Artifact,
            ["artifactDigest"] = Digest,
            ["requestId"] = "req-1",
            ["kind"] = "MESSAGE_REPLY",
            ["channel"] = "WhatsApp",
            ["contactId"] = "c_meera",
            ["content"] = new { language = "en-IN", text = "Hi Meera" },
            ["context"] = new
            {
                domain = "beauty_artist",
                campaign = "cmp",
                purpose = "reply",
                operation = (string?)null,
            },
            ["when"] = Now,
        };

    private static JsonElement Json(object value) => JsonSerializer.SerializeToElement(value);

    private static int StatusOf(IActionResult result) =>
        result switch
        {
            ContentResult content => content.StatusCode!.Value,
            ObjectResult value => value.StatusCode ?? 200,
            _ => 200,
        };

    private static JsonElement ValueOf(IActionResult result) =>
        result is ContentResult content
            ? JsonDocument.Parse(content.Content!).RootElement.Clone()
            : Json(((ObjectResult)result).Value!);

    private static string CodeOf(IActionResult result) =>
        ValueOf(result).GetProperty("code").GetString()!;

    // ───────────────────────── the check route ─────────────────────────

    [Theory]
    [InlineData(PolicyVerdict.Allow)]
    [InlineData(PolicyVerdict.HoldForOwner)]
    [InlineData(PolicyVerdict.Block)]
    public async Task ASignedCheckReturnsTheVerdictTheChecksAndTheStoredId(PolicyVerdict verdict)
    {
        var service = new FakeService { Answer = () => Result(verdict) };
        var controller = Controller(service);
        var body = Json(CheckBody());
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.ChecksRoute, Relationship);

        var result = await controller.CheckAsync(body, default);

        Assert.Equal(200, StatusOf(result));
        var value = ValueOf(result);
        Assert.Equal(PolicyVerdicts.Wire(verdict), value.GetProperty("verdict").GetString());
        Assert.Equal("v1", value.GetProperty("ruleSetVersion").GetString());
        Assert.Equal(Digest, value.GetProperty("artifactDigest").GetString());
        Assert.Equal("claims.domain", value.GetProperty("checks")[0].GetProperty("id").GetString());
        Assert.Equal(
            "A look made for your day",
            value.GetProperty("requiredChanges")[0].GetProperty("to").GetString()
        );
        Assert.Equal(
            "trial_followup_v2",
            value.GetProperty("alternatives")[0].GetProperty("templateId").GetString()
        );
        Assert.Equal(
            verdict == PolicyVerdict.HoldForOwner ? JsonValueKind.Object : JsonValueKind.Null,
            value.GetProperty("handover").ValueKind
        );
        Assert.Equal("stored", value.GetProperty("storedWith").GetString());
        Assert.False(value.GetProperty("systemHold").GetBoolean());
        Assert.Equal(JsonValueKind.Null, value.GetProperty("ownerNote").ValueKind);
    }

    [Fact]
    public async Task TheRequestIsBuiltFromTheSignedScopeAndTheBodyNeverFromAClientTenant()
    {
        var service = new FakeService();
        var controller = Controller(service);
        var body = Json(CheckBody());
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.ChecksRoute, Relationship);

        await controller.CheckAsync(body, default);

        var request = service.Last!;
        Assert.Equal(Tenant, request.TenantId);
        Assert.Equal(Relationship, request.RelationshipId);
        Assert.Equal(Artifact, request.ArtifactId);
        Assert.Equal("whatsapp", request.Channel);
        Assert.Equal("Hi Meera", request.Text);
        Assert.Equal("en-IN", request.Language);
        Assert.Equal("beauty_artist", request.Domain);
        Assert.Equal("reply", request.Purpose);
        Assert.Null(request.Operation);
        Assert.Equal("req-1", request.RequestId);
        Assert.Equal(Now, request.When);
    }

    [Fact]
    public async Task ContentWithoutATextOrALanguageIsStillACheckableRequest()
    {
        var service = new FakeService();
        var controller = Controller(service);
        var values = CheckBody();
        values["content"] = new { image = "asset-1" };
        values.Remove("context");
        values["contactId"] = null;
        var body = Json(values);
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.ChecksRoute, Relationship);

        var result = await controller.CheckAsync(body, default);

        Assert.Equal(200, StatusOf(result));
        Assert.Equal(string.Empty, service.Last!.Text);
        Assert.Equal("und", service.Last.Language);
        Assert.Null(service.Last.Domain);
        Assert.Null(service.Last.ContactId);
    }

    public static IEnumerable<object[]> InvalidBodies()
    {
        yield return Mutation("schemaVersion", "2.0.0");
        yield return Mutation("relationshipId", Guid.Empty);
        yield return Mutation("artifactId", Guid.Empty);
        yield return Mutation("artifactDigest", "NOT-A-DIGEST");
        yield return Mutation("artifactDigest", new string('A', 64));
        yield return Mutation("requestId", "");
        yield return Mutation("requestId", new string('r', 129));
        yield return Mutation("kind", " ");
        yield return Mutation("channel", "");
        yield return Mutation("content", "just text");
        yield return Mutation("content", new[] { 1 });
        yield return Mutation("when", null);
        yield return Mutation("unexpected", 1);
    }

    private static object[] Mutation(string name, object? value) => [name, value ?? "<null>"];

    [Theory]
    [MemberData(nameof(InvalidBodies))]
    public async Task AnInvalidCheckBodyIsRequestInvalid(string name, object value)
    {
        var service = new FakeService();
        var controller = Controller(service);
        var values = CheckBody();
        if (value is "<null>")
            values.Remove(name);
        else
            values[name] = value;
        var body = Json(values);
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.ChecksRoute, Relationship);

        var result = await controller.CheckAsync(body, default);

        Assert.Equal(400, StatusOf(result));
        Assert.Equal("request_invalid", CodeOf(result));
        Assert.Null(service.Last);
    }

    [Fact]
    public async Task ABodyThatIsNotAnObjectOrHasTheWrongTypesIsRequestInvalid()
    {
        foreach (var raw in new[] { "[]", """{"relationshipId":"not-a-guid"}""" })
        {
            var controller = Controller(new FakeService());
            var body = JsonDocument.Parse(raw).RootElement.Clone();
            Sign(controller.HttpContext, body, PolicyWorkloadAuthority.ChecksRoute, Relationship);

            var result = await controller.CheckAsync(body, default);

            Assert.Equal(400, StatusOf(result));
            Assert.Equal("request_invalid", CodeOf(result));
        }
    }

    [Fact]
    public async Task ABodyNamingAnotherRelationshipThanTheSignedEnvelopeIsScopeDenied()
    {
        var service = new FakeService();
        var controller = Controller(service);
        var body = Json(CheckBody(OtherRelationship));
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.ChecksRoute, Relationship);

        var result = await controller.CheckAsync(body, default);

        Assert.Equal(403, StatusOf(result));
        Assert.Equal("scope_denied", CodeOf(result));
        Assert.Null(service.Last);
    }

    [Fact]
    public async Task AnUnsignedOrWronglyRoutedCallIsAuthorityDenied()
    {
        var service = new FakeService();
        var unsigned = Controller(service);
        var body = Json(CheckBody());

        var refused = await unsigned.CheckAsync(body, default);

        var wrongRoute = Controller(service);
        Sign(wrongRoute.HttpContext, body, PolicyWorkloadAuthority.RechecksRoute, Relationship);
        var mismatched = await wrongRoute.CheckAsync(body, default);

        Assert.Equal("POLICY_AUTHORITY_DENIED", CodeOf(refused));
        Assert.Equal(403, StatusOf(mismatched));
        Assert.Null(service.Last);
    }

    [Fact]
    public async Task ADigestMismatchIs409AndAMissingVerdictIs404()
    {
        var service = new FakeService();
        var controller = Controller(service);
        var body = Json(CheckBody());
        service.Answer = () => throw new PolicyDigestMismatchException();
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.ChecksRoute, Relationship);

        var mismatch = await controller.CheckAsync(body, default);

        var recheck = Controller(service);
        service.Answer = () => throw new PolicyArtifactNotFoundException();
        Sign(recheck.HttpContext, body, PolicyWorkloadAuthority.RechecksRoute, Relationship);
        var missing = await recheck.RecheckAsync(body, default);

        Assert.Equal((409, "digest_mismatch"), (StatusOf(mismatch), CodeOf(mismatch)));
        Assert.Equal((404, "artifact_not_found"), (StatusOf(missing), CodeOf(missing)));
    }

    [Fact]
    public async Task ASignedRecheckReturnsTheDynamicVerdict()
    {
        var service = new FakeService { Answer = () => Result(PolicyVerdict.Block) };
        var controller = Controller(service);
        var body = Json(CheckBody());
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.RechecksRoute, Relationship);

        var result = await controller.RecheckAsync(body, default);

        Assert.Equal(200, StatusOf(result));
        Assert.Equal("BLOCK", ValueOf(result).GetProperty("verdict").GetString());
        Assert.Equal(Now, service.Last!.When);
    }

    [Fact]
    public async Task WithThePolicySwitchOffEveryRouteAnswersAsIfItDidNotExistEvenWhenSigned()
    {
        var service = new FakeService(enabled: false);
        var body = Json(CheckBody());
        var controller = Controller(service);
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.ChecksRoute, Relationship);

        var check = await controller.CheckAsync(body, default);
        var recheck = await Controller(service).RecheckAsync(body, default);
        var read = await Controller(service).ReadVerdictAsync(body, default);

        foreach (var result in new[] { check, recheck, read })
        {
            Assert.Equal(404, StatusOf(result));
            Assert.Equal("not_enabled", CodeOf(result));
        }
        Assert.Null(service.Last);
    }

    // ───────────────────────── the verdict read route ─────────────────────────

    private static StoredPolicyVerdict Stored(string verdict, Guid? tenant = null) =>
        new(
            Guid.NewGuid(),
            tenant ?? Tenant,
            Relationship,
            Artifact,
            Digest,
            "v1",
            1,
            verdict,
            new PolicyVerdictBody(
                [new PolicyFinding("claims.domain", "fail", "no guaranteed results", null, null)],
                [new StoredCheckOutcome("claims.domain", verdict, false)]
            ).ToJson(),
            Now,
            null
        );

    private static JsonElement ReadBody(Guid? relationship = null, string? digest = null) =>
        Json(
            new { relationshipId = relationship ?? Relationship, artifactDigest = digest ?? Digest }
        );

    [Fact]
    public async Task TheVerdictThatStandsForADigestIsReadWithItsRuleSetVersionAndChecks()
    {
        var store = new InMemoryPolicyVerdictStore();
        var stored = await store.AppendAsync(Stored("BLOCK"), default);
        var controller = Controller(new FakeService(), store);
        var body = ReadBody();
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.VerdictReadRoute, Relationship);

        var result = await controller.ReadVerdictAsync(body, default);

        Assert.Equal(200, StatusOf(result));
        var value = ValueOf(result);
        Assert.Equal("BLOCK", value.GetProperty("verdict").GetString());
        Assert.Equal("v1", value.GetProperty("ruleSetVersion").GetString());
        Assert.Equal(stored.VerdictId.ToString("N"), value.GetProperty("storedWith").GetString());
        Assert.Equal("claims.domain", value.GetProperty("checks")[0].GetProperty("id").GetString());
    }

    [Fact]
    public async Task ADigestThatWasNeverCheckedIsNotFoundAndAnotherTenantsVerdictIsNeverRead()
    {
        var store = new InMemoryPolicyVerdictStore();
        await store.AppendAsync(Stored("ALLOW", OtherTenant), default);
        var controller = Controller(new FakeService(), store);
        var body = ReadBody();
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.VerdictReadRoute, Relationship);

        var result = await controller.ReadVerdictAsync(body, default);

        Assert.Equal((404, "artifact_not_found"), (StatusOf(result), CodeOf(result)));
    }

    [Fact]
    public async Task AVerdictStoreThatFailsGivesTheUnavailableHoldNotAServerError()
    {
        var faulty = new FaultyVerdictStore(new InMemoryPolicyVerdictStore()) { FailRead = true };
        var controller = Controller(new FakeService(), faulty);
        var body = ReadBody();
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.VerdictReadRoute, Relationship);

        var result = await controller.ReadVerdictAsync(body, default);

        Assert.Equal(200, StatusOf(result));
        var value = ValueOf(result);
        Assert.Equal("HOLD_FOR_OWNER", value.GetProperty("verdict").GetString());
        Assert.True(value.GetProperty("systemHold").GetBoolean());
        Assert.Equal(
            PolicyCodes.ServiceUnavailable,
            value.GetProperty("checks")[0].GetProperty("code").GetString()
        );
    }

    [Fact]
    public async Task AVerdictBodyThatCannotBeReadIsTheSameUnavailableHold()
    {
        var store = new InMemoryPolicyVerdictStore();
        await store.AppendAsync(Stored("ALLOW") with { ChecksJson = "not json" }, default);
        var controller = Controller(new FakeService(), store);
        var body = ReadBody();
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.VerdictReadRoute, Relationship);

        var result = await controller.ReadVerdictAsync(body, default);

        Assert.Equal("HOLD_FOR_OWNER", ValueOf(result).GetProperty("verdict").GetString());
    }

    [Theory]
    [InlineData("digest")]
    [InlineData("relationship")]
    [InlineData("shape")]
    [InlineData("scope")]
    public async Task AnInvalidOrForeignVerdictReadIsRefused(string defect)
    {
        var controller = Controller(new FakeService());
        var body = defect switch
        {
            "digest" => ReadBody(digest: "xyz"),
            "relationship" => ReadBody(Guid.Empty),
            "shape" => Json(
                new
                {
                    relationshipId = Relationship,
                    artifactDigest = Digest,
                    extra = 1,
                }
            ),
            _ => ReadBody(OtherRelationship),
        };
        Sign(controller.HttpContext, body, PolicyWorkloadAuthority.VerdictReadRoute, Relationship);

        var result = await controller.ReadVerdictAsync(body, default);

        Assert.Equal(
            defect == "scope" ? (403, "scope_denied") : (400, "request_invalid"),
            (StatusOf(result), CodeOf(result))
        );
    }

    [Fact]
    public async Task AnUnsignedVerdictReadIsAuthorityDenied()
    {
        var result = await Controller(new FakeService()).ReadVerdictAsync(ReadBody(), default);

        Assert.Equal((403, "POLICY_AUTHORITY_DENIED"), (StatusOf(result), CodeOf(result)));
    }

    // ───────────────────────── the Founder's administration ─────────────────────────

    private static PolicyAdminController Admin(RuleSetRepository rules, string? role)
    {
        var claims = new List<Claim> { new("participant_id", "founder-1") };
        if (role is not null)
            claims.Add(new("participant_role", role));
        claims.Add(new("amr", "mfa"));
        claims.Add(new("acr", "2"));
        claims.Add(
            new("auth_time", DateTimeOffset.UtcNow.AddMinutes(-1).ToUnixTimeSeconds().ToString())
        );
        return new PolicyAdminController(rules)
        {
            ControllerContext = new ControllerContext
            {
                HttpContext = new DefaultHttpContext
                {
                    User = new ClaimsPrincipal(new ClaimsIdentity(claims, "test")),
                },
            },
        };
    }

    private static RuleSetRepository Rules() =>
        new(
            new InMemoryRuleSetStore(),
            new PolicyOptions(true, RuleSetName, TimeSpan.Zero),
            new FixedTime(Now)
        );

    private static Guid IdOf(IActionResult created) =>
        Guid.Parse(ValueOf(created).GetProperty("ruleSetId").GetString()!);

    [Fact]
    public async Task OnlyTheFounderReadsARuleSetAndAMissingOneIsNotFound()
    {
        var rules = Rules();
        var founder = Admin(rules, PlatformRoles.Founder);
        var created = await founder.DraftAsync(
            new DraftRuleSetRequest(RuleSetName, "v1", "NOT_REVIEWED", Json(new { a = 1 })),
            default
        );
        var id = IdOf(created);

        var read = await founder.GetAsync(id, default);
        var missing = await founder.GetAsync(Guid.NewGuid(), default);
        var refused = await Admin(rules, "staff").GetAsync(id, default);

        Assert.Equal(200, StatusOf(read));
        Assert.Equal("v1", ValueOf(read).GetProperty("version").GetString());
        Assert.Equal("DRAFT", ValueOf(read).GetProperty("status").GetString());
        Assert.Equal(1, ValueOf(read).GetProperty("body").GetProperty("a").GetInt32());
        Assert.Equal((404, "POLICY_RULE_SET_NOT_FOUND"), (StatusOf(missing), CodeOf(missing)));
        Assert.Equal((403, "POLICY_RULE_SET_FORBIDDEN"), (StatusOf(refused), CodeOf(refused)));
    }

    [Fact]
    public async Task PublishingTwiceOrRetiringADraftOrAMissingRuleSetIsRefusedWithStableCodes()
    {
        var rules = Rules();
        var founder = Admin(rules, PlatformRoles.Founder);
        var id = IdOf(
            await founder.DraftAsync(
                new DraftRuleSetRequest(RuleSetName, "v1", "REVIEWED", Json(new { a = 1 })),
                default
            )
        );

        var retireDraft = await founder.RetireAsync(id, default);
        var published = await founder.PublishAsync(id, default);
        var again = await founder.PublishAsync(id, default);
        var retired = await founder.RetireAsync(id, default);
        var retiredAgain = await founder.RetireAsync(id, default);
        var retireMissing = await founder.RetireAsync(Guid.NewGuid(), default);
        var publishMissing = await founder.PublishAsync(Guid.NewGuid(), default);

        Assert.Equal(409, StatusOf(retireDraft));
        Assert.Equal("REVIEWED", ValueOf(published).GetProperty("counselStatus").GetString());
        Assert.Equal((409, "POLICY_RULE_SET_NOT_DRAFT"), (StatusOf(again), CodeOf(again)));
        Assert.Equal("RETIRED", ValueOf(retired).GetProperty("status").GetString());
        Assert.Equal(
            (409, "POLICY_RULE_SET_NOT_PUBLISHED"),
            (StatusOf(retiredAgain), CodeOf(retiredAgain))
        );
        Assert.Equal(404, StatusOf(retireMissing));
        Assert.Equal(404, StatusOf(publishMissing));
    }

    private void Sign(HttpContext http, JsonElement body, string route, Guid relationship)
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
            ["operation"] = PolicyWorkloadAuthority.OperationOf(route),
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = PolicyWorkloadAuthority.PurposeOf(route),
            ["actor_source"] = PolicyWorkloadAuthority.ActorSource,
            ["request_digest"] = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            ),
            ["issued_at"] = now,
            ["not_before"] = now,
            ["expires_at"] = now + 60,
            ["tenant_id"] = Tenant.ToString("D"),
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
