using System.Text.Json;
using FluentAssertions;
using Waooaw.ConstitutionalEngine.Evaluators;
using Waooaw.ConstitutionalEngine.Grpc;
using Xunit;

namespace Waooaw.ConstitutionalEngine.Tests.Evaluators;

public sealed class StandingEventTurnEvaluatorTests
{
    private static readonly string Digest = "sha256:" + new string('a', 64);

    private static EvaluationContext Context(Dictionary<string, object?>? change = null)
    {
        var values = new Dictionary<string, object?>
        {
            ["dispatch_id"] = Guid.NewGuid(),
            ["trigger_identity"] = Digest,
            ["standing_authority_state"] = "ACTIVE",
            ["standing_authority_revision"] = 2,
            ["lineage_stage"] = 0,
            ["scope"] = StandingEventTurnEvaluator.Scope,
        };
        foreach (var (key, value) in change ?? [])
            if (value is null)
                values.Remove(key);
            else
                values[key] = value;
        return new EvaluationContext(
            Guid.NewGuid().ToString(),
            StandingEventTurnEvaluator.ActionType,
            JsonSerializer.Serialize(values),
            1,
            Guid.NewGuid().ToString()
        );
    }

    [Fact]
    public async Task ActiveReadAndProposeTurnIsAllowed() =>
        (await new StandingEventTurnEvaluator().EvaluateAsync(Context()))
            .Verdict.Should()
            .Be(EvaluationVerdict.Allow);

    [Theory]
    [InlineData("standing_authority_state", "PAUSED")]
    [InlineData("standing_authority_state", "REVOKED")]
    [InlineData("standing_authority_revision", 0)]
    [InlineData("scope", "PUBLISH")]
    [InlineData("trigger_identity", "sha256:short")]
    [InlineData("dispatch_id", "not-a-guid")]
    [InlineData("publish", true)]
    [InlineData("spend_paise", 100)]
    [InlineData("approve", true)]
    [InlineData("execute_assignment", "a1")]
    [InlineData("lineage_stage", null)]
    public async Task AnythingBeyondReadingAndProposingOrWithoutActiveAuthorityIsDenied(
        string name,
        object? value
    ) =>
        (await new StandingEventTurnEvaluator().EvaluateAsync(Context(new() { [name] = value })))
            .Verdict.Should()
            .Be(EvaluationVerdict.Deny);

    [Fact]
    public async Task OtherActionsAreOutsideScope() =>
        (
            await new StandingEventTurnEvaluator().EvaluateAsync(
                Context() with
                {
                    ActionType = "SEND_CONVERSATION_MESSAGE",
                }
            )
        )
            .Verdict.Should()
            .Be(EvaluationVerdict.Allow);
}
