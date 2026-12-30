// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R010, WC216-R011, WC216-R013 (GI-R029, GI-R030)
// Constitutional basis: C-048, C-049, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

/// <summary>The clock is the request's <c>When</c>: every case fixes it, so the fake clock is the fixture.</summary>
public sealed class QuietHoursCheckTests
{
    private static readonly DateTimeOffset Midday = PolicyFixtures.Ist(9, 12);

    private static Task<CheckOutcome> Run(
        PolicyCheckRequest request,
        ContactThread? thread,
        PolicyRuleSet? ruleSet = null
    ) =>
        new QuietHoursCheck(new FakeContactThreadReader(thread)).CheckAsync(
            request,
            ruleSet ?? PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    private static PolicyCheckRequest Marketing(
        DateTimeOffset when,
        string contactId = "c_meera"
    ) => PolicyFixtures.Request(purpose: "marketing", when: when, contactId: contactId);

    [Fact]
    public async Task AReplyInsideACustomerStartedThreadHasNoTimeBlock()
    {
        var reads = new FakeContactThreadReader(PolicyFixtures.Thread());
        var outcome = await new QuietHoursCheck(reads).CheckAsync(
            PolicyFixtures.Request(when: PolicyFixtures.Ist(9, 23, 30)),
            PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
        reads.Reads.Should().Be(0);
    }

    [Theory]
    [InlineData(22, 0, 10, 10)]
    [InlineData(9, 0, 9, 10)]
    [InlineData(21, 0, 10, 10)]
    // covers ADD-26: a proactive (marketing) message outside the quiet-time window is moved to the next window start
    public async Task AMarketingMessageOutsideTheWindowMovesToTheNextWindowStart(
        int hour,
        int minute,
        int expectedDay,
        int expectedHour
    )
    {
        var when = PolicyFixtures.Ist(9, hour, minute);

        var outcome = await Run(Marketing(when), PolicyFixtures.Thread());

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome.NotBefore.Should().Be(PolicyFixtures.Ist(expectedDay, expectedHour));
        outcome.RequiredChanges.Should().ContainSingle();
    }

    [Fact]
    public async Task AMarketingMessageInsideTheWindowPasses()
    {
        var outcome = await Run(Marketing(Midday), PolicyFixtures.Thread());

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Theory]
    [InlineData(7, 0, true)]
    [InlineData(8, 30, false)]
    [InlineData(21, 30, true)]
    public async Task ABookingReminderUsesItsOwnWindow(int hour, int minute, bool moved)
    {
        var request = PolicyFixtures.Request(
            purpose: "reminder",
            when: PolicyFixtures.Ist(9, hour, minute)
        );

        var outcome = await Run(request, PolicyFixtures.Thread());

        outcome.Verdict.Should().Be(moved ? PolicyVerdict.AllowWithChanges : PolicyVerdict.Allow);
        if (moved)
            outcome.NotBefore.Should().Be(PolicyFixtures.Ist(hour == 7 ? 9 : 10, 8));
    }

    [Fact]
    public async Task WhileTheRuleSetIsNotReviewedMarketingIsOffExceptForPilotContacts()
    {
        var notReviewed = PolicyFixtures.RuleSet(reviewed: false);

        var customer = await Run(Marketing(Midday), PolicyFixtures.Thread(), notReviewed);
        var pilot = await Run(Marketing(Midday, "c_pilot"), PolicyFixtures.Thread(), notReviewed);
        var reviewed = await Run(Marketing(Midday), PolicyFixtures.Thread());

        customer.Verdict.Should().Be(PolicyVerdict.Block);
        customer.Findings.Single().Code.Should().Be("interim_marketing_off");
        pilot.Verdict.Should().Be(PolicyVerdict.Allow);
        reviewed.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AReminderIsNotTurnedOffByTheInterimDefault()
    {
        var outcome = await Run(
            PolicyFixtures.Request(purpose: "reminder", when: Midday),
            PolicyFixtures.Thread(),
            PolicyFixtures.RuleSet(reviewed: false)
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task TheWeeklyCapCountsEverySendOfEveryChannelAndSkill()
    {
        // One send came by Instagram and one by email; the thread holds both.
        var sends = new[] { PolicyFixtures.Ist(7, 12), PolicyFixtures.Ist(8, 11) };

        var outcome = await Run(Marketing(Midday), PolicyFixtures.Thread(marketing: sends));

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome.NotBefore.Should().Be(PolicyFixtures.Ist(15, 11));
    }

    [Fact]
    public async Task TheMonthlyCapMovesTheSendToWhenTheOldestSendLeavesTheMonth()
    {
        var sends = new[] { 29, 24, 16, 8 }.Select(days => Midday.AddDays(-days)).ToArray();

        var outcome = await Run(Marketing(Midday), PolicyFixtures.Thread(marketing: sends));

        outcome.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        outcome.NotBefore.Should().Be(PolicyFixtures.Ist(10, 12));
    }

    [Fact]
    public async Task TheCapsAreReadFromTheRuleSet()
    {
        var sends = new[] { Midday.AddDays(-3) };

        var oneAWeek = await Run(Marketing(Midday), PolicyFixtures.Thread(marketing: sends));
        var twoAWeek = await Run(
            Marketing(Midday),
            PolicyFixtures.Thread(marketing: sends),
            PolicyFixtures.RuleSet(marketingPer7Days: 2)
        );

        oneAWeek.Verdict.Should().Be(PolicyVerdict.AllowWithChanges);
        twoAWeek.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task ARuleSetThatAllowsNoMarketingBlocksIt()
    {
        var outcome = await Run(
            Marketing(Midday),
            PolicyFixtures.Thread(),
            PolicyFixtures.RuleSet(marketingPer7Days: 0)
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Fact]
    public async Task TheReminderCapPerBookingBlocksTheThirdReminder()
    {
        var request = PolicyFixtures.Request(purpose: "reminder", when: Midday);

        var second = await Run(request, PolicyFixtures.Thread(reminders: [Midday.AddDays(-2)]));
        var third = await Run(
            request,
            PolicyFixtures.Thread(reminders: [Midday.AddDays(-3), Midday.AddDays(-1)])
        );

        second.Verdict.Should().Be(PolicyVerdict.Allow);
        third.Verdict.Should().Be(PolicyVerdict.Block);
        third.Findings.Single().Code.Should().Be("frequency_cap_reached");
    }

    [Theory]
    [InlineData(0, 12, PolicyVerdict.Allow)]
    [InlineData(1, 12, PolicyVerdict.Allow)]
    [InlineData(2, 12, PolicyVerdict.Block)]
    [InlineData(0, 22, PolicyVerdict.AllowWithChanges)]
    public async Task AReviewAskIsOneAskAndOneReminderPerServiceInTheMarketingWindow(
        int prior,
        int hour,
        PolicyVerdict expected
    )
    {
        var request = PolicyFixtures.Request(
            purpose: "review_ask",
            kind: "REVIEW_ASK",
            when: PolicyFixtures.Ist(9, hour),
            content: "{\"priorReviewAsks\":" + prior + "}"
        );

        var outcome = await Run(request, PolicyFixtures.Thread());

        outcome.Verdict.Should().Be(expected);
    }

    [Fact]
    public async Task AReviewAskWithoutItsHistoryIsHeldAndNotReviewedBlocksNonPilotAsks()
    {
        var noHistory = await Run(
            PolicyFixtures.Request(purpose: "review_ask", kind: "REVIEW_ASK", when: Midday),
            PolicyFixtures.Thread()
        );
        var interim = await Run(
            PolicyFixtures.Request(
                purpose: "review_ask",
                kind: "REVIEW_ASK",
                when: Midday,
                content: """{"priorReviewAsks":0}"""
            ),
            PolicyFixtures.Thread(),
            PolicyFixtures.RuleSet(reviewed: false)
        );

        noHistory.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        interim.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Fact]
    public async Task ASendHistoryOrAWindowThatCannotBeReadHoldsTheItem()
    {
        var noThread = await Run(Marketing(Midday), thread: null);
        var noWindow = await Run(
            Marketing(Midday),
            PolicyFixtures.Thread(),
            PolicyFixtures.EmptyRuleSet()
        );

        noThread.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        noWindow.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public void TheCheckIsDynamic()
    {
        var check = new QuietHoursCheck(new FakeContactThreadReader(null));

        check.Id.Should().Be("quiet_hours");
        check.Dynamic.Should().BeTrue();
    }
}
