// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027, WC219-R028, WC219-R030
// Constitutional basis: C-023, C-041, C-048, C-059, C-062, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Email;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;
using PolicyVerdictKind = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests.EmailSend;

public sealed class EmailConsentTests
{
    [Fact]
    public async Task ARecipientWithoutALiveOptInIsDroppedAndTheOthersProceed()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();
        rig.Consent.Without.Add("c2");

        var result = await rig.SendAsync();

        EmailRig.Status(result, "c2").Should().Be(EmailRecipientStatuses.Dropped);
        EmailRig.Code(result, "c2").Should().Be(EmailCodes.ConsentMissing);
        EmailRig.Status(result, "c1").Should().Be(EmailRecipientStatuses.Sent);
        EmailRig.Status(result, "c3").Should().Be(EmailRecipientStatuses.Sent);
        result.Summary.State.Should().Be(PublicationStates.Published);
        result.Summary.Code.Should().Be(EmailCodes.PartialFailure);
        rig.Client.Sent.Select(call => call.AddressHash).Should().Equal("hash-c1", "hash-c3");
        (await rig.IntentOfAsync("c2"))!.Code.Should().Be(EmailCodes.ConsentMissing);
    }

    [Fact]
    public async Task APartialSendIsNeverRetriedForARecipientThatWasAccepted()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();
        rig.Consent.Without.Add("c2");
        await rig.SendAsync();

        rig.Consent.Without.Clear();
        var retry = await rig.SendAsync();

        EmailRig.Status(retry, "c1").Should().Be(EmailRecipientStatuses.Duplicate);
        EmailRig.Status(retry, "c3").Should().Be(EmailRecipientStatuses.Duplicate);
        EmailRig.Status(retry, "c2").Should().Be(EmailRecipientStatuses.Sent);
        rig.Client.Sent.Select(call => call.AddressHash)
            .Should()
            .Equal("hash-c1", "hash-c3", "hash-c2");
    }

    [Fact]
    public async Task AnImportedListOrTheOwnersWordIsNotConsentAndAnUnreadableSourceDropsTheRecipient()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();
        rig.Consent.SourceOf["c1"] = ConsentSources.ImportedList;
        rig.Consent.SourceOf["c2"] = ConsentSources.OwnerDeclaration;
        rig.Consent.Unavailable.Add("c3");

        var result = await rig.SendAsync();

        EmailRig.Code(result, "c1").Should().Be(EmailCodes.ConsentMissing);
        EmailRig.Code(result, "c2").Should().Be(EmailCodes.ConsentMissing);
        EmailRig.Code(result, "c3").Should().Be(EmailCodes.ConsentUnavailable);
        result.Summary.State.Should().Be(PublicationStates.Blocked);
        rig.Client.Sent.Should().BeEmpty();

        var threads = new EmailRig();
        threads.Threads.Unavailable.Add("c1");
        EmailRig
            .Code(await threads.SendAsync(["c1"]), "c1")
            .Should()
            .Be(EmailCodes.ConsentUnavailable);
    }

    [Fact]
    public async Task AnEnquiryIsConsentToReplyNotToMarketingByEmail()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();
        rig.Consent.SourceOf["c1"] = ConsentSources.CustomerInitiatedEnquiry;

        var result = await rig.SendAsync(["c1"]);

        EmailRig.Code(result, "c1").Should().Be(EmailCodes.ConsentMissing);
        rig.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task WithNoPolicyServiceNoEmailIsSentAtAll()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();
        rig.PolicyService.Enabled = false;

        var result = await rig.SendAsync();

        result.Summary.Code.Should().Be(PublicationCodes.PolicyBlocked);
        result
            .Recipients.Should()
            .OnlyContain(item => item.Status == EmailRecipientStatuses.Blocked);
        rig.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task TheDynamicChecksRunAgainForEachRecipientWithTheEmailChannelAndPurpose()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();

        await rig.SendAsync();

        rig.PolicyService.Rechecks.Should().HaveCount(3);
        rig.PolicyService.Rechecks.Select(check => check.ContactId)
            .Should()
            .Equal("c1", "c2", "c3");
        rig.PolicyService.Rechecks.Should()
            .OnlyContain(check =>
                check.Channel == "email"
                && check.Purpose == "marketing"
                && check.Kind == "MESSAGE_OUTBOUND"
                && check.ArtifactDigest == rig.Request.ArtifactDigest
                && check.Text == "Come in this week for a free check."
                && check.Operation == ExecutorOperations.EmailSend
            );
    }

    [Theory]
    [InlineData("stop_received", EmailCodes.Suppressed, true)]
    [InlineData("frequency_cap_reached", EmailCodes.CapReached, true)]
    [InlineData("consent_not_from_contact", EmailCodes.ConsentMissing, true)]
    [InlineData("consent_missing", EmailCodes.ConsentMissing, true)]
    [InlineData("interim_no_email", EmailCodes.InterimNoEmail, true)]
    [InlineData("interim_marketing_off", EmailCodes.InterimMarketingOff, true)]
    [InlineData("claims_prohibited", PublicationCodes.PolicyBlocked, false)]
    public async Task APolicyBlockOfOneRecipientDropsItAndABlockOfTheArtifactStopsTheSend(
        string finding,
        string expected,
        bool recipientOnly
    )
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();
        rig.PolicyService.Answer = request =>
            request.ContactId == "c1"
                ? FakePolicyService.Result(PolicyVerdictKind.Block, finding)
                : FakePolicyService.Result(PolicyVerdictKind.Allow);

        var result = await rig.SendAsync();

        EmailRig.Code(result, "c1").Should().Be(expected);
        if (recipientOnly)
        {
            EmailRig.Status(result, "c1").Should().Be(EmailRecipientStatuses.Dropped);
            result.Accepted.Should().Be(2);
        }
        else
        {
            result.Accepted.Should().Be(0);
            rig.Client.Sent.Should().BeEmpty();
        }
    }

    [Fact]
    public async Task AHoldForTheOwnerStopsTheWholeSend()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();
        rig.PolicyService.Answer = _ => FakePolicyService.Result(PolicyVerdictKind.HoldForOwner);

        var result = await rig.SendAsync();

        result.Summary.Code.Should().Be(PublicationCodes.PolicyBlocked);
        rig.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task ARecipientInTheQuietWindowIsHeldToTheNextAllowedTimeAndNeverSentNow()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R030
        var rig = new EmailRig(rendering: EmailKit.Rendering(end: EmailKit.Now.AddDays(2)));
        var nextAllowed = EmailKit.Now.AddHours(20);
        rig.PolicyService.Answer = request =>
            request.ContactId == "c2"
                ? FakePolicyService.Result(
                    PolicyVerdictKind.AllowWithChanges,
                    "send_time_moved",
                    nextAllowed.ToString("o")
                )
                : FakePolicyService.Result(PolicyVerdictKind.Allow);

        var result = await rig.SendAsync();

        var held = result.Recipients.Single(item => item.ContactId == "c2");
        held.Status.Should().Be(EmailRecipientStatuses.Held);
        held.Code.Should().Be(EmailCodes.QuietHours);
        held.NotBefore.Should().Be(nextAllowed);
        rig.Client.Sent.Select(call => call.AddressHash).Should().Equal("hash-c1", "hash-c3");
        (await rig.IntentOfAsync("c2"))!.State.Should().Be(PublicationStates.Blocked);

        // At the next allowed time the same recipient is sent, and the ones already sent are not.
        rig.Clock.Value = nextAllowed;
        rig.PolicyService.Answer = null;
        rig.RefreshApproval();
        var later = await rig.SendAsync();
        EmailRig.Status(later, "c2").Should().Be(EmailRecipientStatuses.Sent);
        EmailRig.Status(later, "c1").Should().Be(EmailRecipientStatuses.Duplicate);
        rig.Client.Sent.Should().HaveCount(3);
    }

    [Fact]
    public async Task AMovedSendWithNoReadableTimeIsStillHeldAndNeverSent()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R030
        var rig = new EmailRig();
        rig.PolicyService.Answer = _ =>
            FakePolicyService.Result(PolicyVerdictKind.AllowWithChanges, "send_time_moved", "soon");

        var result = await rig.SendAsync(["c1"]);

        var held = result.Recipients.Single();
        held.Status.Should().Be(EmailRecipientStatuses.Held);
        held.NotBefore.Should().BeNull();
        rig.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task AStopThatArrivesBetweenApprovalAndDispatchStopsThatRecipient()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028
        var rig = new EmailRig();
        var ledger = new FakeLedger { OnStop = contact => rig.Threads.Stopped.Add(contact) };
        var receiver = new EmailUnsubscribeReceiver(rig.Tokens, ledger, rig.Store, rig.Clock);
        var link = rig.Links.UrlFor(PublicationKit.Tenant, PublicationKit.Relationship, "c2")!;

        // The owner approved an hour ago; the contact clicks unsubscribe before the send goes out.
        rig.Clock.Value = EmailKit.Now.AddMinutes(30);
        var outcome = await receiver.UnsubscribeAsync(
            link[(link.LastIndexOf('/') + 1)..],
            CancellationToken.None
        );
        var result = await rig.SendAsync();

        outcome.Status.Should().Be(EmailReceiverStatuses.Applied);
        EmailRig.Code(result, "c2").Should().Be(EmailCodes.Suppressed);
        EmailRig.Status(result, "c1").Should().Be(EmailRecipientStatuses.Sent);
        EmailRig.Status(result, "c3").Should().Be(EmailRecipientStatuses.Sent);
        rig.Client.Sent.Select(call => call.AddressHash).Should().NotContain("hash-c2");
    }
}
