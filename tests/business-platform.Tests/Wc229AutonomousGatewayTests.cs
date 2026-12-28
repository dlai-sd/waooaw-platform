// Implements: architecture/reference/api-specs/professional-runtime.openapi.yaml startStandingEventTurn (WC-229)
// Constitutional basis: C-023, C-059

using System.Text.Json;
using System.Text.Json.Nodes;
using Waooaw.BusinessPlatform.Services;
using Waooaw.BusinessPlatform.Services.Autonomous;
using Waooaw.BusinessPlatform.Services.TrialPass;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc229AutonomousGatewayTests
{
    [Fact]
    public void TheRequestBodyBusinessPlatformSendsEqualsTheSharedFixtureTheRuntimeAccepts()
    {
        var fixture = JsonNode.Parse(
            File.ReadAllText(
                RepositoryPaths.Resolve("tests/fixtures/wc229/standing-event-turn-request.json")
            )
        )!;
        var web = new JsonSerializerOptions(JsonSerializerDefaults.Web);
        var mandate = fixture["mandate"].Deserialize<OperationalMandateV1>(web)!;
        var reservation = fixture["reservation"]!;
        var envelope = new AutonomousTurnEnvelope(
            Guid.Parse(fixture["dispatchId"]!.GetValue<string>()),
            mandate,
            new ReasoningReservation(
                Guid.Parse(reservation["id"]!.GetValue<string>()),
                reservation["paise"]!.GetValue<long>(),
                reservation["expiresAt"]!.GetValue<DateTimeOffset>(),
                Guid.Parse(reservation["executionRef"]!.GetValue<string>())
            ),
            fixture["records"]!
                .AsArray()
                .Select(item => new TriggerRecord(
                    item!["kind"]!.GetValue<string>(),
                    item["ref"]!.GetValue<string>()
                ))
                .ToArray(),
            fixture["triggerIdentity"]!.GetValue<string>(),
            fixture["lineageId"]!.GetValue<string>(),
            fixture["stage"]!.GetValue<int>(),
            fixture["authorityRevision"]!.GetValue<int>()
        );

        var sent = JsonNode.Parse(HttpAutonomousTurnGateway.BuildBody(envelope))!;
        // Optional members the runtime model leaves out when empty are sent as null, which it accepts.
        foreach (
            var name in new[]
            {
                "stopEvidenceRef",
                "billingReservationRef",
                "billingAttributionRef",
            }
        )
            if (sent["mandate"]![name] is null)
                sent["mandate"]!.AsObject().Remove(name);

        Assert.True(
            JsonNode.DeepEquals(fixture, sent),
            $"sent body differs from the shared fixture:\n{sent.ToJsonString()}"
        );
    }
}
