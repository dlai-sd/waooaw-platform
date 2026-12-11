// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R005, WC216-R006, WC216-R012, WC216-R013 (GI-R024, GI-R025, GI-R031)
// Constitutional basis: C-048, C-049, C-059, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Policy.Checks;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

public sealed class ConsentOptInCheckTests
{
    private static Task<CheckOutcome> Run(
        PolicyCheckRequest request,
        FakeConsentReader consent,
        ContactThread? thread = null,
        PolicyRuleSet? ruleSet = null
    ) =>
        new ConsentOptInCheck(consent, new FakeContactThreadReader(thread)).CheckAsync(
            request,
            ruleSet ?? PolicyFixtures.RuleSet(),
            CancellationToken.None
        );

    [Fact]
    public async Task ACustomerMessageWithoutAConsentEntryIsBlocked()
    {
        var outcome = await Run(PolicyFixtures.Request(), FakeConsentReader.Of());

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Single().Code.Should().Be("consent_missing");
        outcome.CheckId.Should().Be("consent.optin");
    }

    [Fact]
    public async Task ALiveEntryForTheContactChannelAndPurposeAllowsTheMessage()
    {
        var outcome = await Run(
            PolicyFixtures.Request(),
            FakeConsentReader.Of(PolicyFixtures.Entry())
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Theory]
    [InlineData("instagram", "reply", true)]
    [InlineData("whatsapp", "marketing", true)]
    [InlineData("whatsapp", "reply", false)]
    public async Task AnEntryForAnotherChannelPurposeOrARevokedOneIsNotConsent(
        string channel,
        string purpose,
        bool live
    )
    {
        var outcome = await Run(
            PolicyFixtures.Request(),
            FakeConsentReader.Of(PolicyFixtures.Entry(channel, purpose, live: live))
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
    }

    [Fact]
    public async Task ACustomerStartedChatIsConsentToReplyToThatEnquiryOnly()
    {
        var entry = PolicyFixtures.Entry(
            source: ConsentSources.CustomerInitiatedEnquiry,
            enquiryRef: "enq-1"
        );

        var sameEnquiry = await Run(
            PolicyFixtures.Request(content: """{"enquiryRef":"enq-1"}"""),
            FakeConsentReader.Of(entry)
        );
        var otherEnquiry = await Run(
            PolicyFixtures.Request(content: """{"enquiryRef":"enq-2"}"""),
            FakeConsentReader.Of(entry)
        );
        var marketing = await Run(
            PolicyFixtures.Request(
                purpose: "marketing",
                when: PolicyFixtures.Ist(9, 12),
                content: """{"enquiryRef":"enq-1"}"""
            ),
            FakeConsentReader.Of(
                PolicyFixtures.Entry(
                    purpose: "marketing",
                    source: ConsentSources.CustomerInitiatedEnquiry,
                    enquiryRef: "enq-1"
                )
            ),
            PolicyFixtures.Thread()
        );

        sameEnquiry.Verdict.Should().Be(PolicyVerdict.Allow);
        otherEnquiry.Verdict.Should().Be(PolicyVerdict.Block);
        marketing.Verdict.Should().Be(PolicyVerdict.Block);
        marketing.Findings.Single().Rule.Should().Contain("reply to that enquiry only");
    }

    [Fact]
    public async Task AStopReceivedBlocksMarketingEvenWithALiveEntry()
    {
        var outcome = await Run(
            PolicyFixtures.Request(purpose: "marketing"),
            FakeConsentReader.Of(PolicyFixtures.Entry(purpose: "marketing")),
            PolicyFixtures.Thread(stop: true)
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Single().Code.Should().Be("stop_received");
    }

    [Theory]
    [InlineData("consent reader")]
    [InlineData("thread reader")]
    public async Task ASourceThatCannotAnswerHoldsTheItemAndNeverAllowsIt(string unavailable)
    {
        var request = PolicyFixtures.Request(purpose: "marketing");
        var consent =
            unavailable == "consent reader"
                ? FakeConsentReader.Unavailable()
                : FakeConsentReader.Of(PolicyFixtures.Entry(purpose: "marketing"));
        var thread = unavailable == "consent reader" ? PolicyFixtures.Thread() : null;

        var outcome = await Run(request, consent, thread);

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        outcome.Findings.Single().Result.Should().Be("unavailable");
    }

    [Fact]
    public async Task ARequestWithoutAContactOrPurposeIsHeldNotAllowed()
    {
        var noContact = await Run(
            PolicyFixtures.Request(contactId: null),
            FakeConsentReader.Of(PolicyFixtures.Entry())
        );
        var noPurpose = await Run(
            PolicyFixtures.Request(purpose: "unknown"),
            FakeConsentReader.Of(PolicyFixtures.Entry())
        );

        noContact.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
        noPurpose.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public async Task APostThatIsNotAMessageToACustomerNeedsNoConsent()
    {
        var outcome = await Run(
            PolicyFixtures.Request(
                channel: "instagram",
                purpose: null!,
                contactId: null,
                kind: "POST_CAPTION"
            ),
            FakeConsentReader.Of()
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Theory]
    [InlineData(ConsentSources.ImportedList)]
    [InlineData(ConsentSources.OwnerDeclaration)]
    public async Task AnImportedListOrTheOwnersDeclarationIsNeverConsent(string source)
    {
        var outcome = await Run(
            PolicyFixtures.Request(),
            FakeConsentReader.Of(PolicyFixtures.Entry(source: source))
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Single().Code.Should().Be("consent_not_from_contact");
        outcome.Findings.Single().Rule.Should().Contain("interim rule, ADR-067 and ADR-068");
    }

    [Fact]
    public async Task AnImportedContactWithAContactGrantStillNeedsOnlyTheGrant()
    {
        var outcome = await Run(
            PolicyFixtures.Request(),
            FakeConsentReader.Of(
                PolicyFixtures.Entry(source: ConsentSources.ImportedList),
                PolicyFixtures.Entry()
            )
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task EmailIsMarketingAndSendsNothingBeyondPilotContactsWhileNotReviewed()
    {
        var content = """{"from":"hello@rupali.example"}""";
        var consent = FakeConsentReader.Of(
            PolicyFixtures.Entry("email", "marketing") with
            {
                ContactId = "c_pilot",
            }
        );
        var notPilot = await Run(
            PolicyFixtures.Request("email", "marketing", contactId: "c_meera", content: content),
            FakeConsentReader.Of(PolicyFixtures.Entry("email", "marketing")),
            PolicyFixtures.Thread(),
            PolicyFixtures.RuleSet(reviewed: false)
        );
        var pilot = await Run(
            PolicyFixtures.Request("email", "marketing", contactId: "c_pilot", content: content),
            consent,
            PolicyFixtures.Thread(),
            PolicyFixtures.RuleSet(reviewed: false)
        );

        notPilot.Verdict.Should().Be(PolicyVerdict.Block);
        notPilot.Findings.Single().Code.Should().Be("interim_no_email");
        pilot.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Fact]
    public async Task AnEmailReplyNeedsALiveMarketingEntryAndTheBusinessOwnSender()
    {
        var content = """{"from":"hello@rupali.example"}""";

        var withoutEntry = await Run(
            PolicyFixtures.Request("email", "reply", content: content),
            FakeConsentReader.Of(PolicyFixtures.Entry("email", "reply")),
            PolicyFixtures.Thread()
        );
        var withEntry = await Run(
            PolicyFixtures.Request("email", "reply", content: content),
            FakeConsentReader.Of(PolicyFixtures.Entry("email", "marketing")),
            PolicyFixtures.Thread()
        );

        withoutEntry.Verdict.Should().Be(PolicyVerdict.Block);
        withEntry.Verdict.Should().Be(PolicyVerdict.Allow);
    }

    [Theory]
    [InlineData("""{"from":"Rupali <care@waooaw.com>"}""", "email_sender_platform_domain")]
    [InlineData("""{"from":"care@mail.waooaw.example"}""", "email_sender_platform_domain")]
    [InlineData("""{"from":"care@other.example"}""", "email_sender_not_own_domain")]
    public async Task AnEmailSenderThatIsNotTheBusinessOwnAuthenticatedDomainIsBlocked(
        string content,
        string code
    )
    {
        var outcome = await Run(
            PolicyFixtures.Request("email", "marketing", content: content),
            FakeConsentReader.Of(PolicyFixtures.Entry("email", "marketing")),
            PolicyFixtures.Thread()
        );

        outcome.Verdict.Should().Be(PolicyVerdict.Block);
        outcome.Findings.Single().Code.Should().Be(code);
    }

    [Fact]
    public async Task AnEmailWithoutAKnownSenderIsHeld()
    {
        var outcome = await Run(
            PolicyFixtures.Request("email", "marketing"),
            FakeConsentReader.Of(PolicyFixtures.Entry("email", "marketing")),
            PolicyFixtures.Thread()
        );

        outcome.Verdict.Should().Be(PolicyVerdict.HoldForOwner);
    }

    [Fact]
    public void TheCheckIsDynamicSoItRunsAgainAtDispatch()
    {
        var check = new ConsentOptInCheck(
            FakeConsentReader.Of(),
            new FakeContactThreadReader(null)
        );

        check.Id.Should().Be("consent.optin");
        check.Dynamic.Should().BeTrue();
    }
}
