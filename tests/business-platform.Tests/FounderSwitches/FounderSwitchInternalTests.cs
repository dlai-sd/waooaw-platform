// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches: the internal read, package F)
// Constitutional basis: C-023, C-059, C-063, ADR-046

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
using Waooaw.BusinessPlatform.Services.FounderSwitches;
using Waooaw.WorkloadIdentity;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.FounderSwitches;

public sealed class FounderSwitchInternalTests : IClassFixture<OwnerGatewayIdentityFixture>
{
    private readonly OwnerGatewayIdentityFixture _fixture;

    public FounderSwitchInternalTests(OwnerGatewayIdentityFixture fixture)
    {
        _fixture = fixture;
        GrantTheRead();
    }

    private sealed class FailingStore : IPlatformSwitchStore
    {
        public Task<IReadOnlyList<SwitchOverride>> ListOverridesAsync(CancellationToken ct) =>
            Task.FromException<IReadOnlyList<SwitchOverride>>(
                new InvalidOperationException("down")
            );

        public Task<SwitchApplyResult> ApplyAsync(
            Guid requestId,
            string key,
            string? newValue,
            string reason,
            string changedBy,
            bool needsAcknowledged,
            DateTimeOffset at,
            CancellationToken ct
        ) => throw new InvalidOperationException("down");
    }

    // The lead's registry carries the grant; the test adds it to its own copy of the issued manifest so it proves the controller alone.
    private void GrantTheRead()
    {
        var path = Path.Combine(_fixture.CredentialsPath, "manifest.json");
        var root = JsonNode.Parse(File.ReadAllText(path))!.AsObject();
        var grants = root["route_grants"]!;
        foreach (var caller in new[] { "professional-runtime", "ai-runtime" })
        {
            if (grants is JsonArray array)
                array.Add(
                    new JsonObject
                    {
                        ["caller"] = caller,
                        ["target"] = "business-platform",
                        ["method"] = "POST",
                        ["route"] = PlatformSwitchesInternalController.ReadRoute,
                        ["operation"] = PlatformSwitchesInternalController.ReadOperation,
                        ["contract_major"] = 1,
                    }
                );
            else
            {
                var pairs = grants["pairs"]!.AsObject();
                var pair = $"{caller}>business-platform";
                var items = pairs[pair] as JsonArray ?? new JsonArray();
                items.Add(
                    new JsonArray(
                        PlatformSwitchesInternalController.ReadRoute,
                        PlatformSwitchesInternalController.ReadOperation
                    )
                );
                pairs[pair] = items;
            }
        }

        File.WriteAllText(path, root.ToJsonString());
    }

    private (PlatformSwitchesInternalController Controller, SwitchRig Rig) Build(
        string? caller,
        JsonElement body,
        IPlatformSwitchStore? store = null
    )
    {
        var rig = new SwitchRig(store: store);
        var configuration = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    ["WAOOAW_WORKLOAD_CREDENTIALS"] = _fixture.CredentialsPath,
                }
            )
            .Build();
        var controller = new PlatformSwitchesInternalController(
            new InferenceWorkloadValidator(configuration, TimeProvider.System),
            rig.Service,
            NullLogger<PlatformSwitchesInternalController>.Instance
        )
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        if (caller is not null)
            Sign(controller.HttpContext, caller, body);
        return (controller, rig);
    }

    private void Sign(HttpContext http, string caller, JsonElement body)
    {
        using var manifest = JsonDocument.Parse(
            File.ReadAllText(Path.Combine(_fixture.CredentialsPath, "manifest.json"))
        );
        var workloads = manifest.RootElement.GetProperty("workloads");
        var source = workloads.GetProperty(caller);
        var target = workloads.GetProperty("business-platform");
        var now = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
        var envelope = new Dictionary<string, object>
        {
            ["issuer_uri"] = source.GetProperty("identity_uri").GetString()!,
            ["key_id"] = source.GetProperty("delegation_key_id").GetString()!,
            ["target_audience"] = target.GetProperty("audience").GetString()!,
            ["method"] = "POST",
            ["route"] = PlatformSwitchesInternalController.ReadRoute,
            ["operation"] = PlatformSwitchesInternalController.ReadOperation,
            ["schema_version"] = "1.0",
            ["contract_major"] = 1,
            ["purpose"] = PlatformSwitchesInternalController.ReadPurpose,
            ["actor_source"] = PlatformSwitchesInternalController.ActorSource,
            ["request_digest"] = Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(AgentAdmissionCanonicalizer.Canonicalize(body))
                )
            ),
            ["issued_at"] = now,
            ["not_before"] = now,
            ["expires_at"] = now + 60,
            ["actor_subject"] = caller,
            ["effective_role"] = "WORKLOAD",
            ["envelope_id"] = Guid.NewGuid().ToString("D"),
        };
        using var signing = ECDsa.Create();
        signing.ImportFromPem(
            File.ReadAllText(
                Path.Combine(_fixture.CredentialsPath, "workloads", caller, "delegation-key.pem")
            )
        );
        var payload = JsonSerializer.SerializeToUtf8Bytes(envelope);
        static string Encode(byte[] value) =>
            Convert.ToBase64String(value).TrimEnd('=').Replace('+', '-').Replace('/', '_');
        http.Request.Method = "POST";
        http.Request.Path = PlatformSwitchesInternalController.ReadRoute;
        http.Connection.ClientCertificate = X509Certificate2.CreateFromPem(
            File.ReadAllText(
                Path.Combine(_fixture.CredentialsPath, "workloads", caller, "tls-cert.pem")
            )
        );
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

    private static JsonElement Empty() => JsonSerializer.SerializeToElement(new { });

    private static async Task Seed(SwitchRig rig)
    {
        rig.Probe.Connected = true;
        var controller = rig.Founder();
        await controller.SetAsync(
            "dma_scheduler_enabled",
            SwitchRig.Change("true", acknowledge: true),
            default
        );
        await controller.SetAsync(
            "dma_media_image_vendor",
            SwitchRig.Change("GEMINI_IMAGE"),
            default
        );
        await controller.SetAsync("workbench_enabled", SwitchRig.Change("true"), default);
    }

    [Theory]
    [InlineData("professional-runtime")]
    [InlineData("ai-runtime")]
    public async Task wc219_fs_12_a_signed_runtime_call_reads_the_runtime_values_and_nothing_else(
        string caller
    )
    {
        var store = new InMemoryPlatformSwitchStore();
        var (controller, rig) = Build(caller, Empty(), store);
        await Seed(rig);

        var result = await controller.ReadAsync(Empty(), default);

        Assert.Equal(200, SwitchRig.StatusOf(result));
        var values = SwitchRig.BodyOf(result).GetProperty("values");
        Assert.Equal("true", values.GetProperty("dma_scheduler_enabled").GetString());
        Assert.Equal("GEMINI_IMAGE", values.GetProperty("dma_media_image_vendor").GetString());
        Assert.False(values.TryGetProperty("workbench_enabled", out _));
        Assert.Equal(2, values.EnumerateObject().Count());
    }

    [Fact]
    public async Task wc219_fs_13_an_unsigned_or_replayed_call_a_body_or_a_failing_store_never_returns_values()
    {
        var (unsigned, _) = Build(null, Empty());
        var refused = await unsigned.ReadAsync(Empty(), default);
        Assert.Equal(403, SwitchRig.StatusOf(refused));
        Assert.Equal("PLATFORM_SWITCHES_AUTHORITY_DENIED", SwitchRig.CodeOf(refused));

        var (signed, _) = Build("professional-runtime", Empty());
        Assert.Equal(200, SwitchRig.StatusOf(await signed.ReadAsync(Empty(), default)));
        Assert.Equal(403, SwitchRig.StatusOf(await signed.ReadAsync(Empty(), default)));

        var withBody = JsonSerializer.SerializeToElement(new { extra = 1 });
        var (extra, _) = Build("professional-runtime", withBody);
        Assert.Equal(400, SwitchRig.StatusOf(await extra.ReadAsync(withBody, default)));
        var array = JsonSerializer.SerializeToElement(new[] { 1 });
        var (list, _) = Build("professional-runtime", array);
        Assert.Equal(400, SwitchRig.StatusOf(await list.ReadAsync(array, default)));

        var (failing, _) = Build("ai-runtime", Empty(), new FailingStore());
        var down = await failing.ReadAsync(Empty(), default);
        Assert.Equal(503, SwitchRig.StatusOf(down));
        Assert.Equal("switches_unavailable", SwitchRig.CodeOf(down));
    }
}
