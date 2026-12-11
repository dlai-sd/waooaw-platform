// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R013 (GI-R001, ai.disclosure)
// Constitutional basis: C-048, C-049, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class AiDisclosureCheckTests
{
    private static Task<CheckOutcome> Run(
        string text,
        ContactThread? thread,
        PolicyRuleSet? ruleSet = null
    ) =>
        new AiDisclosureCheck(new FakeContactThreadReader(thread)).CheckAsync(
            PolicyFixtures.Request(text: text),
            ruleSet ?? PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    [Fact]
    public async Task TheFirstReplyThatDoesNotSayItIsAnAssistantIsAllowedWithTheDisclosureAdded()
    {
        var outcome = await Run(
            "Hi Meera! Bridal packages start next week.",
            PolicyFixtures.Thread(introduced: false)
        );

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome.Findings.Single().Code.Should().Be("ai_disclosure_missing");
        outcome.RequiredChanges.Single().To.Should().Contain("AI assistant");
    }

    [Fact]
    public async Task TheFirstReplyThatSaysItIsAnAssistantPasses()
    {
        var outcome = await Run(
            "Hi Meera! I am Rupali's AI assistant. How can I help?",
            PolicyFixtures.Thread(introduced: false)
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task ALaterReplyNeedsNoDisclosure()
    {
        var outcome = await Run("See you on Friday.", PolicyFixtures.Thread(introduced: true));

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AThreadOrADisclosureWordingThatCannotBeReadHoldsTheItem()
    {
        var noThread = await Run("Hello", thread: null);
        var noWording = await Run(
            "Hello",
            PolicyFixtures.Thread(introduced: false),
            PolicyFixtures.EmptyRuleSet()
        );

        noThread.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        noWording.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public void TheCheckIsStatic()
    {
        var check = new AiDisclosureCheck(new FakeContactThreadReader(null));

        check.Id.Should().Be("ai.disclosure");
        check.Dynamic.Should().BeFalse();
    }
}
