// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R013, WC216-R019 (GI-R007)
// Constitutional basis: C-048, C-049, C-059, C-062

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class VoiceConductCheckTests
{
    private const string Profiled = """{"knownTopics":["wedding date","skin type"]}""";

    private static Task<CheckOutcome> Run(
        string text,
        string content = "{}",
        PolicyRuleSet? ruleSet = null
    ) =>
        new VoiceConductCheck().CheckAsync(
            PolicyFixtures.Request(text: text, content: content),
            ruleSet ?? PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    [Fact]
    public async Task AReplyAskingTwoAlreadyObservedQuestionsIsAllowedWithChanges()
    {
        var outcome = await Run(
            "Lovely to hear from you. What is your wedding date? What is your skin type?",
            Profiled
        );

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome
            .Findings.Select(finding => finding.Code)
            .Should()
            .BeEquivalentTo("more_than_one_question", "asks_for_a_known_fact");
        outcome.CheckId.Should().Be("voice.conduct");
    }

    [Fact]
    public async Task OneQuestionAboutSomethingNotYetKnownPasses()
    {
        var outcome = await Run("Lovely! Which look would you like to try?", Profiled);

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task OneQuestionThatRepeatsAKnownFactIsStillFlagged()
    {
        var outcome = await Run("Could you tell me your wedding date again?", Profiled);

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome.Findings.Single().Code.Should().Be("asks_for_a_known_fact");
    }

    [Fact]
    public async Task PressureWordingFromTheRuleSetIsFlagged()
    {
        var outcome = await Run("Hurry, this is your last chance to book.");

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome.Findings.Single().Code.Should().Be("pressure_wording");
    }

    [Fact]
    public async Task TheSameTextPassesWhenTheRuleSetListsNoPressureWording()
    {
        var calm = PolicyFixtures.RuleSet() with
        {
            Body = PolicyFixtures.Json("""{"voice":{"pressurePhrases":[]}}"""),
        };

        var outcome = await Run("Hurry, this is your last chance to book.", ruleSet: calm);

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AMessageThatIsNotForACustomerIsNotJudged()
    {
        var outcome = await new VoiceConductCheck().CheckAsync(
            PolicyFixtures.Request(
                channel: "instagram",
                text: "Why? Why? Hurry!",
                contactId: null,
                kind: "POST_CAPTION",
                purpose: null!
            ),
            PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task ARuleSetWithoutAVoiceSectionHoldsTheItem()
    {
        var outcome = await Run("Hello", ruleSet: PolicyFixtures.EmptyRuleSet());

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public void TheCheckIsStatic()
    {
        var check = new VoiceConductCheck();

        check.Id.Should().Be("voice.conduct");
        check.Dynamic.Should().BeFalse();
    }
}
