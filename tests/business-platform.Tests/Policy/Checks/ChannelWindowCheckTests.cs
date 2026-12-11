// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R013, WC216-R016 (GI-R004)
// Constitutional basis: C-048, C-049, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class ChannelWindowCheckTests
{
    private static Task<CheckOutcome> Run(
        PolicyCheckRequest request,
        ContactThread? thread,
        PolicyRuleSet? ruleSet = null
    ) =>
        new ChannelWindowCheck(new FakeContactThreadReader(thread)).CheckAsync(
            request,
            ruleSet ?? PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    [Fact]
    public async Task AWhatsAppReply25HoursAfterTheLastInboundMessageIsBlockedWithTheApprovedTemplate()
    {
        var outcome = await Run(
            PolicyFixtures.Request(),
            PolicyFixtures.Thread(lastInbound: PolicyFixtures.Noon.AddHours(-25))
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Single().Code.Should().Be("window_closed");
        outcome.Alternatives.Should().ContainSingle();
        outcome.Alternatives[0].Type.Should().Be("APPROVED_TEMPLATE");
        outcome.Alternatives[0].TemplateId.Should().Be("trial_followup_v2");
    }

    [Fact]
    public async Task AWhatsAppReplyInsideTheWindowPasses()
    {
        var outcome = await Run(
            PolicyFixtures.Request(),
            PolicyFixtures.Thread(lastInbound: PolicyFixtures.Noon.AddHours(-23))
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task TheWindowLengthIsReadFromTheRuleSetNotFromCode()
    {
        var thread = PolicyFixtures.Thread(lastInbound: PolicyFixtures.Noon.AddHours(-25));

        var longer = await Run(
            PolicyFixtures.Request(),
            thread,
            PolicyFixtures.RuleSet(whatsappHours: 48)
        );
        var shorter = await Run(
            PolicyFixtures.Request(),
            PolicyFixtures.Thread(lastInbound: PolicyFixtures.Noon.AddHours(-2)),
            PolicyFixtures.RuleSet(whatsappHours: 1)
        );

        longer.Verdict.Should().Be(PolicyVerdict.Allow);
        shorter.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Fact]
    public async Task ATemplateSendIsAllowedOutsideTheWindow()
    {
        var outcome = await Run(
            PolicyFixtures.Request(content: """{"templateId":"trial_followup_v2"}"""),
            PolicyFixtures.Thread(lastInbound: PolicyFixtures.Noon.AddDays(-10))
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AContactWhoNeverWroteHasNoOpenWindow()
    {
        var outcome = await Run(PolicyFixtures.Request(), PolicyFixtures.Thread());

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Fact]
    public async Task InstagramUsesItsOwnPrivateReplyWindow()
    {
        var thread = PolicyFixtures.Thread(lastInbound: PolicyFixtures.Noon.AddHours(-100));

        var instagram = await Run(PolicyFixtures.Request(channel: "instagram"), thread);
        var whatsapp = await Run(PolicyFixtures.Request(channel: "whatsapp"), thread);

        instagram.Verdict.Should().Be(PolicyVerdict.Allow);
        whatsapp.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Theory]
    [InlineData("email")]
    [InlineData("portal")]
    public async Task AChannelWithoutAWindowPasses(string channel)
    {
        var outcome = await Run(PolicyFixtures.Request(channel: channel), thread: null);

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AThreadOrAWindowLengthThatCannotBeReadHoldsTheItem()
    {
        var noThread = await Run(PolicyFixtures.Request(), thread: null);
        var noWindow = await Run(
            PolicyFixtures.Request(),
            PolicyFixtures.Thread(lastInbound: PolicyFixtures.Noon),
            PolicyFixtures.EmptyRuleSet()
        );

        noThread.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        noWindow.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public void TheCheckIsDynamic()
    {
        var check = new ChannelWindowCheck(new FakeContactThreadReader(null));

        check.Id.Should().Be("channel.window");
        check.Dynamic.Should().BeTrue();
    }
}
