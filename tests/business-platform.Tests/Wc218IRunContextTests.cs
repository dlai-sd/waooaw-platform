// Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §2a, §12 GK-R009 (WC-218 package I: the run context a restarted scheduler reads back from the platform)
// Constitutional basis: C-001, C-023, C-059, C-063, ADR-046

using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.RealWork;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

/// <summary>
/// The run-context route driven as the Professional Runtime drives it: a real signed workload call for one relationship, and the answer
/// built from what the platform already holds. Off (<c>Scheduler:Enabled</c>) it answers as if it did not exist.
/// </summary>
public sealed class Wc218IRunContextTests(OwnerGatewayIdentityFixture fixture)
    : IClassFixture<OwnerGatewayIdentityFixture>,
        IDisposable
{
    private static readonly Guid Tenant = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly Guid Relationship = Guid.Parse("22222222-2222-4222-8222-222222222222");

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

    private sealed class Relationships(bool known) : IRelationshipTenantCheck
    {
        public Task<bool> ExistsAsync(Guid tenantId, Guid relationshipId, CancellationToken ct) =>
            Task.FromResult(known && tenantId == Tenant && relationshipId == Relationship);
    }

    private sealed class Versions(long? version) : IDecisionSpaceVersions
    {
        public long? Current(Guid tenantId, Guid relationshipId) => version;
    }

    private static SchedulerRunContext Service(bool known = true, long? version = 7) =>
        new(new Relationships(known), new Versions(version));

    private SchedulerRunContextController Controller(
        ISchedulerRunContext service,
        bool enabled = true
    )
    {
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = fixture.CredentialsPath,
                    [SchedulerOptions.EnabledKey] = enabled ? "true" : null,
                }
            )
            .Build();
        return new SchedulerRunContextController(
            new InferenceWorkloadValidator(configuration, TimeProvider.System),
            service,
            configuration
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
    }

    private Task<IActionResult> CallAsync(
        SchedulerRunContextController controller,
        object body,
        string? purpose = null,
        Guid? tenant = null
    )
    {
        var json = JsonSerializer.SerializeToElement(body);
        Sign(
            controller.HttpContext,
            json,
            SchedulerRunContextController.RunContextRoute,
            purpose ?? SchedulerRunContextController.RunContextPurpose,
            tenant ?? Tenant,
            Relationship
        );
        return controller.ReadRunContextAsync(json, default);
    }

    private static object Body() => new { requestId = Guid.NewGuid() };

    private static int StatusOf(IActionResult result) => ((ObjectResult)result).StatusCode ?? 200;

    private static JsonElement ValueOf(IActionResult result) =>
        JsonSerializer.SerializeToElement(
            ((ObjectResult)result).Value!,
            new JsonSerializerOptions(JsonSerializerDefaults.Web)
        );

    [Fact]
    public async Task TheRunContextIsTheRelationshipsContractTheDecisionSpaceVersionAndTheSchedulerActor()
    {
        var result = await CallAsync(Controller(Service()), Body());

        Assert.Equal(200, StatusOf(result));
        var value = ValueOf(result);
        Assert.Equal(Relationship.ToString("D"), value.GetProperty("contractId").GetString());
        Assert.Equal(7, value.GetProperty("decisionSpaceVersion").GetInt64());
        Assert.Equal(SchedulerActor.Name, value.GetProperty("delegatedActorId").GetString());
    }

    [Fact]
    public async Task AnUnknownRelationshipOrNoDecisionSpaceVersionHasNoRunContext()
    {
        Assert.Null(await Service(known: false).ReadAsync(Tenant, Relationship, default));
        Assert.Null(await Service(version: null).ReadAsync(Tenant, Relationship, default));
        Assert.Null(await Service(version: 0).ReadAsync(Tenant, Relationship, default));

        var unknown = await CallAsync(Controller(Service(known: false)), Body());
        Assert.Equal(404, StatusOf(unknown));
        Assert.Equal("run_context_unavailable", ValueOf(unknown).GetProperty("code").GetString());
    }

    [Fact]
    public async Task WithTheSchedulerOffTheRouteDoesNotExist()
    {
        var result = await CallAsync(Controller(Service(), enabled: false), Body());

        Assert.Equal(404, StatusOf(result));
        Assert.Equal("not_enabled", ValueOf(result).GetProperty("code").GetString());
    }

    [Fact]
    public async Task ACallForAnotherPurposeOrWithoutASignatureIsRefusedBeforeAnyRead()
    {
        var wrongPurpose = await CallAsync(
            Controller(Service()),
            Body(),
            purpose: "ITEM_FACTS_READ"
        );
        var unsigned = await Controller(Service())
            .ReadRunContextAsync(JsonSerializer.SerializeToElement(Body()), default);

        foreach (var refused in new[] { wrongPurpose, unsigned })
        {
            Assert.Equal(403, StatusOf(refused));
            Assert.Equal(
                "SCHEDULER_AUTHORITY_DENIED",
                ValueOf(refused).GetProperty("code").GetString()
            );
        }
    }

    [Fact]
    public async Task AnInvalidBodyIsRequestInvalid()
    {
        foreach (
            var body in new object[]
            {
                new { requestId = Guid.Empty },
                new { requestId = Guid.NewGuid(), unexpected = 1 },
                new { requestId = "not-a-guid" },
            }
        )
        {
            var result = await CallAsync(Controller(Service()), body);
            Assert.Equal(
                (400, "request_invalid"),
                (StatusOf(result), ValueOf(result).GetProperty("code").GetString())
            );
        }
    }

    [Fact]
    public async Task TheRegistrationBuildsTheReadFromTheRelationshipCheckAndTheVersions()
    {
        var services = new ServiceCollection();
        services.AddSingleton<IRelationshipTenantCheck>(new Relationships(true));
        services.AddSingleton<IDecisionSpaceVersions>(new Versions(4));
        services.AddWc218RunContext(new ConfigurationBuilder().Build());
        await using var provider = services.BuildServiceProvider(
            new ServiceProviderOptions { ValidateScopes = true }
        );
        await using var scope = provider.CreateAsyncScope();

        var view = await scope
            .ServiceProvider.GetRequiredService<ISchedulerRunContext>()
            .ReadAsync(Tenant, Relationship, default);

        Assert.Equal(4, view!.DecisionSpaceVersion);
        Assert.False(provider.GetRequiredService<SchedulerOptions>().Enabled);
    }

    private void Sign(
        HttpContext http,
        JsonElement body,
        string route,
        string purpose,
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
            ["operation"] = SchedulerRunContextController.RunContextOperation,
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
