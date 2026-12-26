// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 1 (S4: the signed, switch-gated route for verified industry knowledge)
// Constitutional basis: C-059, ADR-046

using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Context;
using Waooaw.BusinessPlatform.Services.Ledger;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Wc225F;

public sealed class Wc228IndustryKnowledgeRouteTests(OwnerGatewayIdentityFixture fixture)
    : IClassFixture<OwnerGatewayIdentityFixture>,
        IDisposable
{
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

    private readonly InMemoryContextFactStore _store = new();
    private readonly RecordingAudit _audit = new();

    private sealed class RecordingAudit : IKnowledgeWriteAudit
    {
        public List<KnowledgeWriteAuditRecord> Records { get; } = [];

        public void Record(KnowledgeWriteAuditRecord record) => Records.Add(record);
    }

    private static object Claim(
        string text = "An aligner is a removable orthodontic appliance.",
        string support = "SUPPORTED",
        int level = 1,
        string key = "industry.terminology.0123456789",
        string[]? corroboratedBy = null
    ) =>
        new
        {
            key,
            text,
            quote = "removable orthodontic appliance",
            sourceUrl = "https://indiandentalassociation.org/glossary",
            retrievedOn = "2026-12-20",
            claimKind = "TERMINOLOGY",
            risk = "LOWER",
            verificationLevel = level,
            support,
            knowledgeClass = "PUBLIC_INDUSTRY",
            corroboratedBy = corroboratedBy ?? [],
        };

    private IndustryKnowledgeWriteController Controller(bool on = true)
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = fixture.CredentialsPath,
                    [MemorySwitches.IndustryKnowledgeWrite] = on ? "true" : null,
                }
            )
            .Build();
        var clock = new Wc225Clock(Wc225Kit.Now);
        var service = new IndustryKnowledgeSubmissionService(
            new IndustryKnowledgeRecorder(new ContextFactWriter(_store, clock), clock),
            _store,
            _audit,
            clock
        );
        return new IndustryKnowledgeWriteController(
            new MemoryWorkloadAuthority(
                new InferenceWorkloadValidator(configuration, TimeProvider.System)
            ),
            service,
            configuration,
            NullLogger<IndustryKnowledgeWriteController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
    }

    private async Task<(int Status, string Body)> PostAsync(
        object claim,
        bool signed = true,
        Guid? tenant = null,
        Guid? relationship = null,
        bool on = true,
        object? signedClaim = null
    )
    {
        var controller = Controller(on);
        var body = JsonSerializer.SerializeToElement(claim, Json);
        if (signed)
            Sign(
                controller.HttpContext,
                JsonSerializer.SerializeToElement(signedClaim ?? claim, Json),
                tenant ?? Wc225Kit.TenantA,
                relationship ?? Wc225Kit.Rel1
            );
        var result = await controller.WriteAsync(body, CancellationToken.None);
        var objectResult = Assert.IsAssignableFrom<ObjectResult>(result);
        return (objectResult.StatusCode ?? 200, JsonSerializer.Serialize(objectResult.Value, Json));
    }

    private async Task<int> StoredAsync(Guid tenant, Guid relationship) =>
        (await _store.ListAsync(tenant, relationship, Wc225Kit.Now, default)).Count;

    [Fact]
    public async Task AnUnsignedCallIsRejectedAndWritesNothing()
    {
        var (status, body) = await PostAsync(Claim(), signed: false);

        Assert.Equal(403, status);
        Assert.Equal("{\"code\":\"MEMORY_AUTHORITY_DENIED\"}", body);
        Assert.Equal(0, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel1));
    }

    [Fact]
    public async Task ASignedCallWithTheSwitchOffAnswersAsIfTheRouteDidNotExist()
    {
        var (status, body) = await PostAsync(Claim(), on: false);

        Assert.Equal(404, status);
        Assert.Equal("{\"code\":\"not_enabled\"}", body);
        Assert.Equal(0, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel1));
        Assert.Empty(_audit.Records);
    }

    [Fact]
    public async Task ASignedClaimIsStoredInTheSignedRelationshipOnlyAndAudited()
    {
        var (status, body) = await PostAsync(Claim());

        Assert.Equal(200, status);
        Assert.Equal("{\"status\":\"RECORDED\",\"key\":\"industry.terminology.0123456789\"}", body);
        var fact = Assert.Single(
            await _store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default)
        );
        Assert.Equal(ContextProvenance.Observed, fact.Provenance);
        Assert.Equal(0, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel2));
        Assert.Equal(0, await StoredAsync(Wc225Kit.TenantB, Wc225Kit.Rel1));
        var audit = Assert.Single(_audit.Records);
        Assert.Equal(
            (Wc225Kit.TenantA, Wc225Kit.Rel1, "industry.terminology.0123456789", "recorded"),
            (audit.TenantId, audit.RelationshipId, audit.Key, audit.Outcome)
        );
    }

    [Theory]
    [InlineData("tenantId")]
    [InlineData("relationshipId")]
    public async Task ABodyThatNamesATenantOrRelationshipIsNotARequestAndWritesNothing(string name)
    {
        var node = JsonSerializer.SerializeToNode(Claim(), Json)!.AsObject();
        node[name] = Guid.NewGuid().ToString("D");

        var (status, body) = await PostAsync(node);

        Assert.Equal(400, status);
        Assert.Equal("{\"code\":\"request_invalid\"}", body);
        Assert.Equal(0, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel1));
        Assert.Equal(0, await StoredAsync(Wc225Kit.TenantB, Wc225Kit.Rel1));
    }

    [Fact]
    public async Task AnEnvelopeWithoutATenantAndRelationshipOrSignedOverAnotherBodyIsRejected()
    {
        var (noScope, _) = await PostAsync(Claim(), tenant: Guid.Empty, relationship: Guid.Empty);
        var (otherBody, _) = await PostAsync(
            Claim(),
            signedClaim: Claim(text: "A different claim than the one sent.")
        );

        Assert.Equal(403, noScope);
        Assert.Equal(403, otherBody);
        Assert.Equal(0, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel1));
        Assert.Equal(0, await StoredAsync(Guid.Empty, Guid.Empty));
    }

    [Fact]
    public async Task TheSameKeyWithTheSameClaimReplaysTheResultAndStoresNothingNew()
    {
        await PostAsync(Claim());

        var (status, body) = await PostAsync(Claim());

        Assert.Equal(200, status);
        Assert.Equal(
            "{\"status\":\"ALREADY_RECORDED\",\"key\":\"industry.terminology.0123456789\"}",
            body
        );
        Assert.Equal(1, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel1));
        Assert.Equal(["recorded", "replayed"], _audit.Records.Select(record => record.Outcome));
    }

    [Fact]
    public async Task TheSameKeyWithAnotherClaimIsAConflictAndChangesNothing()
    {
        await PostAsync(Claim());

        var (status, body) = await PostAsync(
            Claim(text: "An aligner is a fixed metal bracket appliance.")
        );

        Assert.Equal(409, status);
        Assert.Equal("{\"code\":\"idempotency_conflict\"}", body);
        var fact = Assert.Single(
            await _store.ListAsync(Wc225Kit.TenantA, Wc225Kit.Rel1, Wc225Kit.Now, default)
        );
        Assert.Contains("removable", fact.Value.GetProperty("text").GetString());
        Assert.Equal("conflict", _audit.Records.Last().Outcome);
    }

    [Fact]
    public async Task AnotherRelationshipMayStoreTheSameKeyWithoutAConflict()
    {
        await PostAsync(Claim());

        var (status, _) = await PostAsync(
            Claim(text: "An aligner is a removable appliance, said again."),
            relationship: Wc225Kit.Rel2
        );

        Assert.Equal(200, status);
        Assert.Equal(1, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel1));
        Assert.Equal(1, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel2));
    }

    [Theory]
    [InlineData(
        "NOT_SUPPORTED",
        1,
        "industry.terminology.0123456789",
        "knowledge_support_not_established"
    )]
    [InlineData(
        "UNJUDGED",
        1,
        "industry.terminology.0123456789",
        "knowledge_support_not_established"
    )]
    [InlineData("SUPPORTED", 0, "industry.terminology.0123456789", "knowledge_level_insufficient")]
    [InlineData("SUPPORTED", 1, "owner.constraint.0123456789", "knowledge_key_invalid")]
    public async Task AFailedUnsupportedOrOwnerKeyedClaimIsRejectedAtTheBoundaryAndNeverStored(
        string support,
        int level,
        string key,
        string code
    )
    {
        var (status, body) = await PostAsync(Claim(support: support, level: level, key: key));

        Assert.Equal(400, status);
        Assert.Equal($"{{\"code\":\"{code}\"}}", body);
        Assert.Equal(0, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel1));
        Assert.Equal("refused:" + code, Assert.Single(_audit.Records).Outcome);
    }

    [Fact]
    public async Task TooManyCorroboratingSourcesOrAnUnsafeOneAreRefused()
    {
        var (tooMany, manyBody) = await PostAsync(
            Claim(
                corroboratedBy: Enumerable
                    .Range(0, 6)
                    .Select(i => $"https://nrai.org/{i}")
                    .ToArray()
            )
        );
        var (unsafeSource, unsafeBody) = await PostAsync(
            Claim(corroboratedBy: ["http://nrai.org/x"])
        );

        Assert.Equal(400, tooMany);
        Assert.Equal(400, unsafeSource);
        Assert.Equal("{\"code\":\"knowledge_corroboration_invalid\"}", manyBody);
        Assert.Equal(manyBody, unsafeBody);
        Assert.Equal(0, await StoredAsync(Wc225Kit.TenantA, Wc225Kit.Rel1));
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
        var route = MemoryWorkloadAuthority.KnowledgeRoute;
        var envelope = new Dictionary<string, object>
        {
            ["issuer_uri"] = source.GetProperty("identity_uri").GetString()!,
            ["key_id"] = source.GetProperty("delegation_key_id").GetString()!,
            ["target_audience"] = target.GetProperty("audience").GetString()!,
            ["method"] = "POST",
            ["route"] = route,
            ["operation"] = MemoryWorkloadAuthority.OperationOf(route),
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = MemoryWorkloadAuthority.PurposeOf(route),
            ["actor_source"] = MemoryWorkloadAuthority.ActorSource,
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
