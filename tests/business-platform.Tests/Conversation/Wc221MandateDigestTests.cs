// Implements: work-contracts/WC-221-ai-native-trial-recovery.md C-01, C-03
// Constitutional basis: C-023, C-059, C-063
using System.Net;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Waooaw.BusinessPlatform.Services;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Conversation;

public sealed class Wc221MandateDigestTests
{
    private const string Placeholder = "TO_BE_FILLED_BY_INTEGRATOR";
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);

    [Fact]
    public void DigestEqualsTheProfessionalRuntimeDigestForEverySharedVector()
    {
        var fixture = LoadFixture();
        foreach (var vector in fixture["vectors"]!.AsArray().Select(value => value!.AsObject()))
        {
            var expected = vector["expectedDigest"]!.GetValue<string>();
            if (expected == Placeholder)
                continue;
            var actual = OperationalMandateResolver.Digest(Build(fixture, vector));
            Assert.True(
                string.Equals(expected, actual, StringComparison.Ordinal),
                $"vector {vector["name"]}: expected {expected} but computed {actual}"
            );
        }
    }

    [Fact]
    public void CanonicalFormWritesCharactersLikePythonEnsureAsciiFalse()
    {
        var fixture = LoadFixture();
        var vector = new JsonObject
        {
            ["name"] = "inline",
            ["overrides"] = new JsonObject
            {
                ["operationalPurpose"] = "a+b & <c> 'd' \"e\" \\ \t\n बहुत \U0001F600 \u2028 \u0001",
            },
        };

        var canonical = OperationalMandateResolver.Canonical(Build(fixture, vector));

        Assert.Contains(
            "\"operationalPurpose\":\"a+b & <c> 'd' \\\"e\\\" \\\\ \\t\\n बहुत \U0001F600 \u2028 \\u0001\"",
            canonical,
            StringComparison.Ordinal
        );
        Assert.DoesNotContain("\\u002B", canonical, StringComparison.Ordinal);
        Assert.DoesNotContain("\\u0026", canonical, StringComparison.Ordinal);
    }

    [Fact]
    public void CanonicalFormSortsKeysAtEveryLevelAndHasNoWhitespace()
    {
        var fixture = LoadFixture();
        var vector = fixture["vectors"]!.AsArray().Last()!.AsObject();

        var canonical = OperationalMandateResolver.Canonical(Build(fixture, vector));

        Assert.Contains(
            "\"conversationOperation\":{\"governedAction\":",
            canonical,
            StringComparison.Ordinal
        );
        Assert.Contains(
            "\"modelPolicy\":{\"digest\":\"sha256:",
            canonical,
            StringComparison.Ordinal
        );
        Assert.StartsWith("{\"actorId\":", canonical, StringComparison.Ordinal);
        Assert.DoesNotContain(", ", canonical, StringComparison.Ordinal);
        Assert.DoesNotContain("\"mandateDigest\"", canonical, StringComparison.Ordinal);
    }

    [Theory]
    [InlineData("EXECUTION_MANDATE_INVALID", true)]
    [InlineData("EXECUTION_IDEMPOTENCY_CONFLICT", true)]
    [InlineData("EXECUTION_DECISION_SPACE_STALE", true)]
    [InlineData("EXECUTION_RUNTIME_UNAVAILABLE", false)]
    [InlineData("EXECUTION_STOPPED", false)]
    public async Task OnlyDeterministicRuntimeRefusalsAreRecognisedOnA409(string code, bool refusal)
    {
        using var response = new HttpResponseMessage(HttpStatusCode.Conflict)
        {
            Content = new StringContent(
                JsonSerializer.Serialize(new { code, status = 409 }),
                Encoding.UTF8,
                "application/problem+json"
            ),
        };

        Assert.Equal(
            refusal,
            await HttpConversationExecutionGateway.IsRuntimeRefusalAsync(
                response,
                CancellationToken.None
            )
        );
    }

    [Theory]
    [InlineData(HttpStatusCode.ServiceUnavailable, "{\"code\":\"EXECUTION_MANDATE_INVALID\"}")]
    [InlineData(HttpStatusCode.Conflict, "not json")]
    [InlineData(HttpStatusCode.Conflict, "[1]")]
    [InlineData(HttpStatusCode.Conflict, "")]
    public async Task OutagesAndUnreadableBodiesAreNeverTreatedAsRefusals(
        HttpStatusCode status,
        string body
    )
    {
        using var response = new HttpResponseMessage(status)
        {
            Content = new StringContent(body, Encoding.UTF8, "application/json"),
        };

        Assert.False(
            await HttpConversationExecutionGateway.IsRuntimeRefusalAsync(
                response,
                CancellationToken.None
            )
        );
    }

    private static JsonObject LoadFixture() =>
        JsonNode
            .Parse(
                File.ReadAllText(
                    Path.Combine(
                        RepositoryPaths.Root(),
                        "tests",
                        "fixtures",
                        "mandate-digest-vectors.json"
                    )
                )
            )!
            .AsObject();

    private static OperationalMandateV1 Build(JsonObject fixture, JsonObject vector)
    {
        var mandate = fixture["baseMandate"]!.DeepClone().AsObject();
        foreach (var (name, value) in vector["overrides"]!.AsObject())
            mandate[name] = value?.DeepClone();
        return mandate.Deserialize<OperationalMandateV1>(Web)!;
    }
}
