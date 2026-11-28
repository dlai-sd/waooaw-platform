// Implements: work-contracts/WC-179-login-defects.md WC179-R017, WC179-R018
// constitutional_basis: C-023, C-026, C-059, C-063
using System.Globalization;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

// The Professional Runtime verifies the Trial request against tests/contract/golden/wc179-trial-start-request.json
// (tests/professional-runtime/test_wc179_trial_request_contract.py). This pins the sending side to the same bytes:
// if the .NET serializer, the key order, the timestamp text or the signed digest changes, this fails here and the
// golden file must be changed on purpose, together with the Runtime.
public sealed class TrialRequestContractTests(OwnerGatewayIdentityFixture fixture)
    : IClassFixture<OwnerGatewayIdentityFixture>
{
    private const string GoldenPath = "tests/contract/golden/wc179-trial-start-request.json";

    [Fact]
    public async Task StartPrTrial_SendsTheGoldenBodyBytesAndSignsTheirDigest()
    {
        using var golden = JsonDocument.Parse(
            await File.ReadAllTextAsync(RepositoryPaths.Resolve(GoldenPath))
        );
        var root = golden.RootElement;
        var inputs = root.GetProperty("inputs");
        var relationshipId = inputs.GetProperty("relationshipId").GetGuid();
        var tenantId = inputs.GetProperty("tenantId").GetGuid();
        var correlationId = inputs.GetProperty("correlationId").GetGuid();
        var trialId = inputs.GetProperty("trialId").GetGuid();
        var startsAt = DateTimeOffset.Parse(
            inputs.GetProperty("startsAt").GetString()!,
            CultureInfo.InvariantCulture
        );
        var expiresAt = DateTimeOffset.Parse(
            inputs.GetProperty("expiresAt").GetString()!,
            CultureInfo.InvariantCulture
        );

        string? sentBody = null;
        string? sentPath = null;
        string? bearer = null;
        using var identity = fixture.CreateIdentity();
        using var gateway = new HttpRelationshipTrialOwnerGateway(
            new NoWbeClientFactory(),
            identity,
            new Uri("https://runtime.test")
        );
        using var runtimeClient = ReplaceRuntimeClient(
            gateway,
            new CapturingHandler(request =>
            {
                sentBody = request.Content!.ReadAsStringAsync().GetAwaiter().GetResult();
                sentPath = request.RequestUri!.AbsolutePath;
                bearer = request.Headers.Authorization?.Parameter;
                return new HttpResponseMessage(HttpStatusCode.OK)
                {
                    Content = new StringContent(
                        $$"""{"trialId":"{{trialId:D}}","workflowState":"TRIAL_DEMONSTRATING","expiresAt":"{{expiresAt:O}}"}""",
                        Encoding.UTF8,
                        "application/json"
                    ),
                };
            })
        );

        var started = await gateway.StartPrTrialAsync(
            tenantId,
            relationshipId,
            inputs.GetProperty("agentInstanceId").GetGuid(),
            inputs.GetProperty("professionalAdmissionId").GetGuid(),
            inputs.GetProperty("professionalType").GetString()!,
            inputs.GetProperty("professionalVersion").GetString()!,
            trialId,
            startsAt,
            expiresAt,
            correlationId,
            CancellationToken.None
        );

        Assert.NotNull(started);
        Assert.Equal(root.GetProperty("body").GetString(), sentBody);
        Assert.Equal(
            root.GetProperty("route")
                .GetString()!
                .Replace("{relationshipId}", relationshipId.ToString()),
            sentPath
        );
        var sentDigest = Convert.ToHexStringLower(
            SHA256.HashData(Encoding.UTF8.GetBytes(sentBody!))
        );
        Assert.Equal(root.GetProperty("request_digest").GetString(), sentDigest);

        using var envelope = JsonDocument.Parse(DecodeEnvelopePayload(bearer!));
        var signed = envelope.RootElement;
        Assert.Equal(sentDigest, signed.GetProperty("request_digest").GetString());
        Assert.Equal(
            root.GetProperty("route").GetString(),
            signed.GetProperty("route").GetString()
        );
        Assert.Equal(
            root.GetProperty("operation").GetString(),
            signed.GetProperty("operation").GetString()
        );
        Assert.Equal(
            root.GetProperty("method").GetString(),
            signed.GetProperty("method").GetString()
        );
        Assert.Equal(
            root.GetProperty("contract_major").GetInt32(),
            signed.GetProperty("contract_major").GetInt32()
        );
        Assert.Equal(tenantId.ToString(), signed.GetProperty("tenant_id").GetString());
        Assert.Equal(relationshipId.ToString(), signed.GetProperty("relationship_id").GetString());
        Assert.Equal(correlationId.ToString(), signed.GetProperty("correlation_id").GetString());
        Assert.Equal("BP_SESSION", signed.GetProperty("actor_source").GetString());
    }

    private static byte[] DecodeEnvelopePayload(string envelope)
    {
        var payload = envelope.Split('.', 2)[0].Replace('-', '+').Replace('_', '/');
        return Convert.FromBase64String(payload + new string('=', (4 - payload.Length % 4) % 4));
    }

    private static HttpClient ReplaceRuntimeClient(object gateway, HttpMessageHandler handler)
    {
        var field =
            gateway
                .GetType()
                .GetField("_professionalRuntime", BindingFlags.Instance | BindingFlags.NonPublic)
            ?? throw new InvalidOperationException("Missing field _professionalRuntime");
        var original = Assert.IsType<HttpClient>(field.GetValue(gateway));
        var replacement = new HttpClient(handler) { BaseAddress = new Uri("https://runtime.test") };
        try
        {
            field.SetValue(gateway, replacement);
        }
        catch
        {
            replacement.Dispose();
            throw;
        }
        original.Dispose();
        return replacement;
    }

    private sealed class NoWbeClientFactory : IHttpClientFactory
    {
        public HttpClient CreateClient(string name) =>
            throw new InvalidOperationException(
                "The Trial request contract does not call the billing owner."
            );
    }

    private sealed class CapturingHandler(Func<HttpRequestMessage, HttpResponseMessage> send)
        : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken
        ) => Task.FromResult(send(request));
    }
}
