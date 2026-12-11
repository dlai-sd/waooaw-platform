// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R009, WC216-R013 (GI-R028)
// Constitutional basis: C-048, C-049, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class ReviewFairAskCheckTests
{
    private const string FairAsk =
        """{"askList":["name","service"],"publicReviewLink":"https://g.example/r","audience":"ALL_ELIGIBLE"}""";

    private static Task<CheckOutcome> Run(
        string text,
        string content = FairAsk,
        ContactThread? thread = null,
        string contactId = "c_meera"
    ) =>
        new ReviewFairAskCheck(
            new FakeContactThreadReader(thread ?? PolicyFixtures.Thread())
        ).CheckAsync(
            PolicyFixtures.Request(
                purpose: "review_ask",
                kind: "REVIEW_ASK",
                text: text,
                content: content,
                contactId: contactId
            ),
            PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    [Fact]
    public async Task AFairAskPasses()
    {
        var outcome = await Run("Thank you for visiting. We would value your honest review.");

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
        outcome.CheckId.Should().Be("review.fair_ask");
    }

    [Theory]
    [InlineData("""{"askList":["name","sentiment_prescreen"]}""", "review_ask_gating_field")]
    [InlineData("""{"askList":[{"field":"satisfaction_survey"}]}""", "review_ask_gating_field")]
    [InlineData(
        """{"askList":["post_visit_rating"],"publicReviewLink":"x"}""",
        "review_ask_gating_field"
    )]
    [InlineData("""{"askList":[],"audience":"HAPPY_CUSTOMERS"}""", "review_ask_selective")]
    [InlineData(
        """{"askList":[],"privateFeedbackLink":"https://f.example"}""",
        "review_ask_private_only"
    )]
    public async Task AGatingFieldASelectedAudienceOrPrivateFeedbackInsteadOfThePublicLinkIsBlocked(
        string content,
        string code
    )
    {
        var outcome = await Run("We would value your review.", content);

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Select(finding => finding.Code).Should().Contain(code);
    }

    [Theory]
    [InlineData("Review us and get a coupon on your next visit", "review_ask_incentive")]
    [InlineData("Please give us a 5 star rating", "review_ask_requested_rating")]
    [InlineData("Please review us right now, before you leave", "review_ask_pressure")]
    public async Task AnIncentiveARequestedRatingOrPressureInTheTextIsBlocked(
        string text,
        string code
    )
    {
        var outcome = await Run(text);

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Select(finding => finding.Code).Should().Contain(code);
    }

    [Fact]
    public async Task PrivateFeedbackAlongsideThePublicLinkPasses()
    {
        var outcome = await Run(
            "We would value your review, or tell us privately.",
            """{"askList":["name"],"publicReviewLink":"https://g.example/r","privateFeedbackLink":"https://f.example"}"""
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AnIdenticalAskPassesForEveryEligibleCustomer()
    {
        const string text = "Thank you for visiting. We would value your honest review.";

        var first = await Run(text, contactId: "c_meera");
        var second = await Run(text, contactId: "c_asha");

        first.Verdict.Should().Be(PolicyVerdict.Allow);
        second.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AnAskIsHeldNotDroppedWhileTheOwnerHasTheThread()
    {
        var outcome = await Run(
            "We would value your honest review.",
            thread: PolicyFixtures.Thread(handover: true)
        );

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        outcome.Findings.Single().Code.Should().Be("thread_muted");
        outcome.Handover.Should().NotBeNull();
    }

    [Fact]
    public async Task ABlockingFindingWinsOverTheHandoverHold()
    {
        var outcome = await Run(
            "Get a coupon for your review.",
            thread: PolicyFixtures.Thread(handover: true)
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Fact]
    public async Task ARequestThatIsNotAReviewAskIsNotJudged()
    {
        var outcome = await new ReviewFairAskCheck(new FakeContactThreadReader(null)).CheckAsync(
            PolicyFixtures.Request(text: "Get a coupon for your review."),
            PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task ASourceOrRuleSetThatCannotAnswerHoldsTheAsk()
    {
        var noThread = await new ReviewFairAskCheck(new FakeContactThreadReader(null)).CheckAsync(
            PolicyFixtures.Request(purpose: "review_ask", kind: "REVIEW_ASK", content: FairAsk),
            PolicyFixtures.RuleSet(),
            CancellationToken.None
        );
        var noRules = await new ReviewFairAskCheck(
            new FakeContactThreadReader(PolicyFixtures.Thread())
        ).CheckAsync(
            PolicyFixtures.Request(purpose: "review_ask", kind: "REVIEW_ASK", content: FairAsk),
            PolicyFixtures.EmptyRuleSet(),
            CancellationToken.None
        );

        noThread.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        noRules.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public void TheCheckIsStatic()
    {
        var check = new ReviewFairAskCheck(new FakeContactThreadReader(null));

        check.Id.Should().Be("review.fair_ask");
        check.Dynamic.Should().BeFalse();
    }
}
