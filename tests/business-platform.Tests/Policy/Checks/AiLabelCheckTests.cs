// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R013 (GI-R001, ai.label)
// Constitutional basis: C-048, C-049, C-059, C-062

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class AiLabelCheckTests
{
    private static Task<CheckOutcome> Run(string content, PolicyRuleSet? ruleSet = null) =>
        new AiLabelCheck().CheckAsync(
            PolicyFixtures.Request(
                channel: "instagram",
                contactId: null,
                kind: "REEL",
                content: content
            ),
            ruleSet ?? PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    [Fact]
    public async Task AnAiVideoWithoutALabelOrMetadataIsAllowedWithTheLabelAdded()
    {
        var outcome = await Run("""{"media":[{"type":"video","aiGenerated":true}]}""");

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome
            .Findings.Select(finding => finding.Code)
            .Should()
            .BeEquivalentTo("ai_label_missing", "ai_metadata_missing");
        outcome.RequiredChanges.Select(change => change.To).Should().Contain("Made with AI");
    }

    [Fact]
    public async Task AnAiVideoWithALabelAndMetadataPasses()
    {
        var outcome = await Run(
            """{"media":[{"type":"video","aiGenerated":true,"visibleLabel":true,"aiMetadata":true}]}"""
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AnAiAudioNeedsASpokenPrefixToo()
    {
        var outcome = await Run(
            """{"media":[{"type":"audio","aiGenerated":true,"visibleLabel":true,"aiMetadata":true}]}"""
        );

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome.Findings.Single().Code.Should().Be("ai_spoken_prefix_missing");
        outcome.RequiredChanges.Single().To.Should().Be("This voice is made with AI");
    }

    [Theory]
    [InlineData("""{"media":[{"type":"image","aiGenerated":true}]}""")]
    [InlineData("""{"media":[{"type":"video","aiGenerated":false}]}""")]
    [InlineData("""{"text":"no media"}""")]
    public async Task MediaThatNeedsNoLabelPasses(string content)
    {
        var outcome = await Run(content);

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task ARuleSetThatNamesNoLabelledTypeHoldsAnAiAsset()
    {
        var outcome = await Run(
            """{"media":[{"type":"video","aiGenerated":true}]}""",
            PolicyFixtures.EmptyRuleSet()
        );

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public void TheCheckIsStatic()
    {
        var check = new AiLabelCheck();

        check.Id.Should().Be("ai.label");
        check.Dynamic.Should().BeFalse();
    }
}
