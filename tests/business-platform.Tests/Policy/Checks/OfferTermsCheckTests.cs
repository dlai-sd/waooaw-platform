// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R013, WC216-R018 (GI-R006)
// Constitutional basis: C-001, C-048, C-049, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;
using PolicyVerdict = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class OfferTermsCheckTests
{
    private readonly InMemoryApprovedOfferStore _offers = new();

    private async Task Approve(string terms, Guid? relationship = null) =>
        await _offers.RecordAsync(
            new ApprovedOffer(
                PolicyFixtures.Tenant,
                relationship ?? PolicyFixtures.Relationship,
                Guid.NewGuid(),
                Guid.NewGuid(),
                1,
                "digest",
                PolicyFixtures.Json(terms),
                Guid.NewGuid(),
                Guid.NewGuid(),
                PolicyFixtures.Noon.AddDays(-1)
            ),
            CancellationToken.None
        );

    private static Task<CheckOutcome> Run(IApprovedOfferStore? offers, string text) =>
        new OfferTermsCheck(offers).CheckAsync(
            PolicyFixtures.Request(text: text),
            PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    [Fact]
    public async Task AnExtraDiscountReplyGoesToTheOwnerWithAOneScreenSummary()
    {
        await Approve("""{"packages":[{"price":15000}]}""");

        var outcome = await Run(_offers, "Of course, I can give you an extra 20% off!");

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        outcome.Findings.Single().Code.Should().Be("offer_not_approved");
        outcome.Handover.Should().NotBeNull();
        outcome.Handover!.Summary.Should().Contain("20").And.Contain("not in your approved offers");
        outcome.Handover.Actions.Should().NotBeEmpty();
    }

    [Fact]
    public async Task AnExtraDiscountWithoutAFigureIsHeldToo()
    {
        await Approve("""{"packages":[{"price":15000}]}""");

        var outcome = await Run(_offers, "Yes, I will give you an extra discount.");

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public async Task PricesThatMatchTheApprovedOffersPass()
    {
        await Approve("""{"packages":[{"price":15000},{"price":"₹25,000"}]}""");

        var outcome = await Run(
            _offers,
            "Bridal packages run between ₹15,000 and ₹25,000. What is your wedding date?"
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AChangedPriceIsHeld()
    {
        await Approve("""{"packages":[{"price":15000}]}""");

        var outcome = await Run(_offers, "The bridal package is Rs. 18,000 for you.");

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public async Task ADiscountTheOwnerApprovedPasses()
    {
        await Approve("""{"offer":"10% discount on the trial look"}""");

        var outcome = await Run(_offers, "The trial look has a 10% discount this month.");

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task OffersOfAnotherRelationshipAreNotTheOwnersApprovedList()
    {
        await Approve("""{"price":15000}""", Guid.NewGuid());

        var outcome = await Run(_offers, "That is ₹15,000.");

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public async Task ATextThatStatesNoPriceOrDiscountPassesWithoutTheList()
    {
        var outcome = await Run(offers: null, "Thank you, I will check the day with Rupali.");

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task APriceWithNoApprovedListToReadHoldsTheItem()
    {
        var outcome = await Run(offers: null, "That is ₹15,000.");

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        outcome.Findings.Single().Result.Should().Be("unavailable");
    }

    [Fact]
    public void TheCheckIsStatic()
    {
        var check = new OfferTermsCheck(null);

        check.Id.Should().Be("offer.terms");
        check.Dynamic.Should().BeFalse();
    }
}
