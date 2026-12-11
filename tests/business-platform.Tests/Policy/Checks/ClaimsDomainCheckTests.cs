// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R013, WC216-R017 (GI-R005)
// Constitutional basis: C-048, C-049, C-059, C-062

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class ClaimsDomainCheckTests
{
    private static Task<CheckOutcome> Run(
        string text,
        string? domain = "beauty_artist",
        PolicyRuleSet? ruleSet = null
    ) =>
        new ClaimsDomainCheck().CheckAsync(
            PolicyFixtures.Request(
                channel: "instagram",
                text: text,
                contactId: null,
                kind: "POST_CAPTION",
                domain: domain
            ),
            ruleSet ?? PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    [Fact]
    public async Task GuaranteedGlowIsAllowedWithACompliantWording()
    {
        var outcome = await Run("Guaranteed glow for your big day! Book your bridal trial today.");

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome.RequiredChanges.Should().ContainSingle();
        outcome.RequiredChanges[0].From.Should().Be("Guaranteed glow");
        outcome.RequiredChanges[0].To.Should().Be("A look made for your day");
        outcome.Findings.Single().Rule.Should().Be("no guaranteed results");
        outcome.Findings.Single().Suggestion.Should().Contain("invite a trial");
    }

    [Fact]
    public async Task AMatchIgnoresLetterCase()
    {
        var outcome = await Run("GUARANTEED GLOW, every time");

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
    }

    [Theory]
    [InlineData("See the before and after of my skin work")]
    [InlineData("This facial cures acne in a week")]
    public async Task AProhibitedClaimIsBlocked(string text)
    {
        var outcome = await Run(text);

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Single().Code.Should().Be("claim_prohibited");
    }

    [Fact]
    public async Task AProhibitedClaimWinsOverARewrite()
    {
        var outcome = await Run("Guaranteed glow, see the before and after");

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Should().HaveCount(2);
        outcome.RequiredChanges.Should().BeEmpty();
    }

    [Fact]
    public async Task ACleanTextPasses()
    {
        var outcome = await Run("A look made for your day. Book a trial.");

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("plumbing")]
    public async Task AMissingOrUnknownDomainHoldsTheItem(string? domain)
    {
        var outcome = await Run("Guaranteed glow", domain);

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public async Task ARuleSetWithoutClaimsHoldsTheItem()
    {
        var outcome = await Run("Hello", ruleSet: PolicyFixtures.EmptyRuleSet());

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public void TheCheckIsStatic()
    {
        var check = new ClaimsDomainCheck();

        check.Id.Should().Be("claims.domain");
        check.Dynamic.Should().BeFalse();
    }
}
