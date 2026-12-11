// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R025, WC219-R026, WC219-R032
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using FluentAssertions;
using Waooaw.BusinessPlatform.Services.Email;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.EmailSend;

public sealed class EmailDeliveryTests
{
    [Fact]
    public async Task ARepeatReturnsTheOriginalReceiptAndSendsNothing()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R025
        var rig = new EmailRig();

        var first = await rig.SendAsync();
        var second = await rig.SendAsync();

        first.Accepted.Should().Be(3);
        second
            .Recipients.Should()
            .OnlyContain(item => item.Status == EmailRecipientStatuses.Duplicate);
        second
            .Recipients.Select(item => item.Receipt!.ProviderCorrelation)
            .Should()
            .Equal(first.Recipients.Select(item => item.Receipt!.ProviderCorrelation));
        second
            .Recipients.Select(item => item.Receipt!.ReceiptDigest)
            .Should()
            .Equal(first.Recipients.Select(item => item.Receipt!.ReceiptDigest));
        rig.Client.Sent.Should().HaveCount(3);
        // Nothing new was reserved for what was already sent: the repeat settles from zero accepted.
        rig.Reservations.Settled.Last().Accepted.Should().Be(0);
    }

    [Fact]
    public async Task OneEmailGoesToARecipientPerDigestAcrossOverlappingSends()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R025
        var rig = new EmailRig();

        await rig.SendAsync(["c1"]);
        var all = await rig.SendAsync();

        EmailRig.Status(all, "c1").Should().Be(EmailRecipientStatuses.Duplicate);
        EmailRig.Status(all, "c2").Should().Be(EmailRecipientStatuses.Sent);
        rig.Client.Sent.Select(call => call.AddressHash)
            .Should()
            .Equal("hash-c1", "hash-c2", "hash-c3");
    }

    [Fact]
    public async Task ADifferentDigestIsAnotherEmailToTheSameRecipient()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R025
        var rig = new EmailRig();
        await rig.SendAsync(["c1"]);
        var next = EmailKit.Request(EmailKit.Rendering(body: "A second offer for the spring."));
        rig.ItemApprovals.Facts = new PublicationApprovalFacts(
            true,
            1,
            PublicationKit.Artifact,
            next.ArtifactDigest
        );

        var result = await rig.SendAsync(
            ["c1"],
            request: next with
            {
                IdempotencyKey = "email-send-0002",
            }
        );

        result.Accepted.Should().Be(1);
        rig.Client.Sent.Should().HaveCount(2);
        rig.Client.Sent.Select(call => call.IdempotencyKey).Distinct().Should().HaveCount(2);
    }

    [Fact]
    public void AKeyIsTheSameForTheSameDigestAndRecipientAndNeverCarriesTheHash()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R025
        var key = EmailDigests.IdempotencyKey(new string('a', 64), "hash-c1");

        key.Should().Be(EmailDigests.IdempotencyKey(new string('a', 64), "hash-c1"));
        key.Should().NotBe(EmailDigests.IdempotencyKey(new string('a', 64), "hash-c2"));
        key.Should().NotContain("hash-c1");
        key.Length.Should().BeInRange(8, 128);
    }

    [Fact]
    public async Task ACallThatWasUnderWayWhenTheProcessStoppedIsReconciledAndNeverSentAgain()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R025
        var rig = new EmailRig();
        var (intent, _) = await rig.Store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.Email,
            ExecutorOperations.EmailSend,
            rig.KeyOf("c1"),
            EmailDigests.RequestDigest(rig.Request.ArtifactDigest, "hash-c1"),
            CancellationToken.None
        );
        await rig.Store.SaveAsync(
            intent with
            {
                State = PublicationStates.Dispatching,
            },
            CancellationToken.None
        );

        var result = await rig.SendAsync(["c1"]);

        EmailRig.Status(result, "c1").Should().Be(EmailRecipientStatuses.Reconciling);
        rig.Client.Sent.Should().BeEmpty();
        (await rig.IntentOfAsync("c1"))!.State.Should().Be(PublicationStates.Reconciling);
        result.Summary.State.Should().Be(PublicationStates.Reconciling);
    }

    [Fact]
    public async Task TheSameKeyWithAnotherRequestDigestIsAConflictBeforeAnyCall()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R025
        var rig = new EmailRig();
        await rig.Store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.Email,
            ExecutorOperations.EmailSend,
            rig.KeyOf("c1"),
            new string('1', 64),
            CancellationToken.None
        );

        var result = await rig.SendAsync();

        EmailRig.Code(result, "c1").Should().Be(PublicationCodes.IdempotencyConflict);
        result.Summary.Code.Should().Be(PublicationCodes.IdempotencyConflict);
        rig.Client.Sent.Should().BeEmpty();
        result
            .Recipients.Should()
            .OnlyContain(item => item.Status == EmailRecipientStatuses.Blocked);
    }

    [Fact]
    public async Task ATimeoutEntersReconcilingAndTheRecipientIsNeverSentAgain()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var rig = new EmailRig();
        rig.Client.FailFor["hash-c1"] = EmailClientFailure.Timeout;
        rig.Client.FailFor["hash-c3"] = EmailClientFailure.Unavailable;

        var first = await rig.SendAsync();
        rig.Client.FailFor.Clear();
        var second = await rig.SendAsync();

        EmailRig.Status(first, "c1").Should().Be(EmailRecipientStatuses.Reconciling);
        EmailRig.Status(first, "c3").Should().Be(EmailRecipientStatuses.Reconciling);
        first.Summary.Code.Should().Be(EmailCodes.PartialFailure);
        (await rig.IntentOfAsync("c1"))!.State.Should().Be(PublicationStates.Reconciling);
        EmailRig.Status(second, "c1").Should().Be(EmailRecipientStatuses.Reconciling);
        EmailRig.Status(second, "c2").Should().Be(EmailRecipientStatuses.Duplicate);
        rig.Log.Count(line => line == "send:hash-c1").Should().Be(1);
        rig.Log.Count(line => line == "send:hash-c3").Should().Be(1);
    }

    [Fact]
    public async Task OnlyTimeoutsLeftReconcilingMakeTheWholeSendReconciling()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var rig = new EmailRig();
        foreach (var contact in new[] { "c1", "c2", "c3" })
            rig.Client.FailFor[$"hash-{contact}"] = EmailClientFailure.Timeout;

        var result = await rig.SendAsync();

        result.Summary.State.Should().Be(PublicationStates.Reconciling);
        result.Accepted.Should().Be(0);
    }

    [Fact]
    public async Task TheWorkerLooksTheMessageUpFirstAndNeverSends()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var rig = new EmailRig();
        rig.Client.FailFor["hash-c1"] = EmailClientFailure.Timeout;
        await rig.SendAsync(["c1"]);
        rig.Client.Lookup = EmailLookupState.Accepted;
        rig.Client.LookupRef = "msg-found";

        var settled = await rig.Reconciler.RunOnceAsync(CancellationToken.None);

        settled.Should().Be(1);
        var intent = (await rig.IntentOfAsync("c1"))!;
        intent.State.Should().Be(PublicationStates.Published);
        intent.PublicationRef.Should().Be("msg-found");
        intent.ReceiptDigest.Should().MatchRegex("^[0-9a-f]{64}$");
        var query = rig.Client.StatusQueries.Single();
        query.SenderIdentityRef.Should().Be(EmailKit.SenderRef);
        query.IdempotencyKey.Should().Be(rig.KeyOf("c1"));
        rig.Client.Sent.Should().BeEmpty();
        // The repeat now returns the proven receipt and still sends nothing.
        (await rig.SendAsync(["c1"]))
            .Recipients.Single()
            .Status.Should()
            .Be(EmailRecipientStatuses.Duplicate);
        rig.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task AMessageTheProviderCannotFindWaitsThenIsUnknownAndStaysUnsent()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var rig = new EmailRig(rendering: EmailKit.Rendering(end: EmailKit.Now.AddDays(5)));
        rig.Client.FailFor["hash-c1"] = EmailClientFailure.Timeout;
        await rig.SendAsync(["c1"]);
        rig.Client.Lookup = EmailLookupState.NotFoundUnproven;

        (await rig.Reconciler.RunOnceAsync(CancellationToken.None)).Should().Be(0);
        rig.Clock.Value = rig.Clock.Value.AddHours(25);
        rig.RefreshApproval();
        (await rig.Reconciler.RunOnceAsync(CancellationToken.None)).Should().Be(1);

        var intent = (await rig.IntentOfAsync("c1"))!;
        intent.State.Should().Be(PublicationStates.OutcomeUnknown);
        intent.Code.Should().Be(PublicationCodes.OutcomeUnknown);
        rig.Client.FailFor.Clear();
        var again = await rig.SendAsync(["c1"]);
        EmailRig.Status(again, "c1").Should().Be(EmailRecipientStatuses.Unknown);
        rig.Client.Sent.Should().BeEmpty();
        again.Summary.Code.Should().Be(PublicationCodes.OutcomeUnknown);
    }

    [Fact]
    public async Task WithNoLookupTheRecipientIsUnknownAtOnceAndIsNotSentAgainForThatDigest()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var rig = new EmailRig();
        rig.Client.SupportsLookup = false;
        rig.Client.FailFor["hash-c2"] = EmailClientFailure.Timeout;
        await rig.SendAsync();

        var settled = await rig.Reconciler.RunOnceAsync(CancellationToken.None);
        rig.Client.FailFor.Clear();
        var again = await rig.SendAsync();

        settled.Should().Be(1);
        rig.Client.StatusQueries.Should().BeEmpty();
        EmailRig.Status(again, "c2").Should().Be(EmailRecipientStatuses.Unknown);
        rig.Client.Sent.Select(call => call.AddressHash).Should().Equal("hash-c1", "hash-c3");
    }

    [Fact]
    public async Task AFailedLookupAnswerSettlesAFailureAndAnUnreadableLookupWaits()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var rig = new EmailRig();
        rig.Client.FailFor["hash-c1"] = EmailClientFailure.Timeout;
        await rig.SendAsync(["c1"]);

        rig.Client.LookupThrows = true;
        (await rig.Reconciler.RunOnceAsync(CancellationToken.None)).Should().Be(0);
        rig.Client.LookupThrows = false;
        rig.Client.Lookup = EmailLookupState.Processing;
        (await rig.Reconciler.RunOnceAsync(CancellationToken.None)).Should().Be(0);
        rig.Client.Lookup = EmailLookupState.Failed;
        (await rig.Reconciler.RunOnceAsync(CancellationToken.None)).Should().Be(1);

        var intent = (await rig.IntentOfAsync("c1"))!;
        intent.State.Should().Be(PublicationStates.Failed);
        intent.Code.Should().Be(PublicationCodes.ProviderUnavailable);
        rig.Clock.Value = rig.Clock.Value.AddHours(30);
        rig.Client.LookupThrows = true;
        (await rig.Reconciler.RunOnceAsync(CancellationToken.None)).Should().Be(0);
    }

    [Fact]
    public async Task AnUnreadableLookupBecomesUnknownAfterTheWindowAndAnIntentWithoutASenderIsUnknown()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var rig = new EmailRig();
        rig.Client.FailFor["hash-c1"] = EmailClientFailure.Timeout;
        await rig.SendAsync(["c1"]);
        rig.Client.LookupThrows = true;
        rig.Clock.Value = rig.Clock.Value.AddHours(30);

        (await rig.Reconciler.RunOnceAsync(CancellationToken.None)).Should().Be(1);
        (await rig.IntentOfAsync("c1"))!.State.Should().Be(PublicationStates.OutcomeUnknown);

        var (bare, _) = await rig.Store.BeginAsync(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            SandboxFamilies.Email,
            ExecutorOperations.EmailSend,
            "email:bare-intent-0001",
            new string('2', 64),
            CancellationToken.None
        );
        await rig.Store.SaveAsync(
            bare with
            {
                State = PublicationStates.Reconciling,
            },
            CancellationToken.None
        );
        (await rig.Reconciler.RunOnceAsync(CancellationToken.None)).Should().Be(1);
    }

    [Fact]
    public async Task ARejectionFailsTheRecipientAndARateLimitHoldsTheRestWithNothingSent()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R026
        var rejected = new EmailRig();
        rejected.Client.FailFor["hash-c2"] = EmailClientFailure.Rejected;
        var limited = new EmailRig();
        limited.Client.FailFor["hash-c2"] = EmailClientFailure.RateLimited;

        var one = await rejected.SendAsync();
        var two = await limited.SendAsync();

        EmailRig.Status(one, "c2").Should().Be(EmailRecipientStatuses.Failed);
        EmailRig.Code(one, "c2").Should().Be(EmailCodes.ContentRejected);
        (await rejected.IntentOfAsync("c2"))!.State.Should().Be(PublicationStates.Failed);
        one.Accepted.Should().Be(2);
        EmailRig.Status(two, "c2").Should().Be(EmailRecipientStatuses.Held);
        EmailRig.Status(two, "c3").Should().Be(EmailRecipientStatuses.Held);
        EmailRig.Code(two, "c3").Should().Be(PublicationCodes.RateLimited);
        limited.Client.Sent.Select(call => call.AddressHash).Should().Equal("hash-c1");
        // A slipped recipient sent nothing, so a later run may send it.
        limited.Client.FailFor.Clear();
        var later = await limited.SendAsync();
        later.Accepted.Should().Be(3);
        limited.Client.Sent.Should().HaveCount(3);
    }

    [Fact]
    public async Task AProviderThatIsNotConfiguredBlocksTheSendAndSendsNothing()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023
        var rig = new EmailRig();
        rig.Client.FailFor["hash-c1"] = EmailClientFailure.NotConfigured;

        var result = await rig.SendAsync();

        result.Summary.State.Should().Be(PublicationStates.Blocked);
        result.Summary.Code.Should().Be(PublicationCodes.NotConfigured);
        result.Accepted.Should().Be(0);
        rig.Client.Sent.Should().BeEmpty();
        rig.Log.Count(line => line.StartsWith("send:")).Should().Be(1);
    }

    [Fact]
    public async Task TheKillSwitchStopsTheFanOutBetweenRecipients()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R032
        var rig = new EmailRig();
        rig.Client.OnSend = _ =>
        {
            rig.Stop.State = new PublicationStopState(true, false, false);
            return Task.CompletedTask;
        };

        var result = await rig.SendAsync();

        EmailRig.Status(result, "c1").Should().Be(EmailRecipientStatuses.Sent);
        EmailRig.Status(result, "c2").Should().Be(EmailRecipientStatuses.Stopped);
        EmailRig.Status(result, "c3").Should().Be(EmailRecipientStatuses.Stopped);
        EmailRig.Code(result, "c3").Should().Be(PublicationCodes.KillSwitch);
        rig.Client.Sent.Should().HaveCount(1);
        result.Summary.Code.Should().Be(EmailCodes.PartialFailure);
        // The recipient that was never started has no intent; the one that met the switch kept a blocked one.
        (await rig.IntentOfAsync("c3"))
            .Should()
            .BeNull();
        (await rig.IntentOfAsync("c2"))!.Code.Should().Be(PublicationCodes.KillSwitch);
    }

    [Fact]
    public async Task AnEmergencyStopStopsEveryRecipientAndMarksTheIntentStopped()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R032
        var rig = new EmailRig();
        rig.Stop.State = new PublicationStopState(false, false, true);

        var result = await rig.SendAsync();

        result.Summary.State.Should().Be(PublicationStates.Stopped);
        result.Summary.Code.Should().Be(PublicationCodes.Stopped);
        result
            .Recipients.Should()
            .OnlyContain(item => item.Status == EmailRecipientStatuses.Stopped);
        (await rig.IntentOfAsync("c1"))!.State.Should().Be(PublicationStates.Stopped);
        rig.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task AnUnreadableSwitchSendsNothing()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R032
        var rig = new EmailRig();
        rig.Stop.Throws = true;

        var result = await rig.SendAsync();

        result.Summary.Code.Should().Be(PublicationCodes.KillSwitchUnknown);
        result
            .Recipients.Should()
            .OnlyContain(item => item.Status == EmailRecipientStatuses.Stopped);
        rig.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task AnAcceptanceThatLandsAfterAStopIsEvidenceOnly()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R032
        var rig = new EmailRig();
        rig.Client.OnSend = async call =>
        {
            var current = (
                await rig.Store.FindAsync(
                    PublicationKit.Tenant,
                    call.IdempotencyKey,
                    CancellationToken.None
                )
            )!;
            await rig.Store.SaveAsync(
                current with
                {
                    State = PublicationStates.Stopped,
                },
                CancellationToken.None
            );
        };

        var result = await rig.SendAsync(["c1"]);

        var intent = (await rig.IntentOfAsync("c1"))!;
        intent.State.Should().Be(PublicationStates.Stopped);
        intent.Code.Should().Be(MetaPublishCodes.LateSuccessEvidence);
        intent.ProviderCorrelation.Should().Be("msg-1");
        result.Recipients.Single().Status.Should().Be(EmailRecipientStatuses.Sent);
        result.Accepted.Should().Be(1);
        rig.Reservations.Settled.Single().Accepted.Should().Be(1);
    }

    [Fact]
    public async Task APrincipalFailureInTheClientStillSettlesWhatWasAccepted()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R035
        var rig = new EmailRig();
        rig.Client.Crash.Add("hash-c2");

        var act = async () => await rig.SendAsync();

        await act.Should().ThrowAsync<InvalidOperationException>();
        rig.Reservations.Settled.Single().Accepted.Should().Be(1);
        (await rig.IntentOfAsync("c2"))!.State.Should().Be(PublicationStates.Dispatching);
    }

    [Fact]
    public async Task ARecipientThatCannotBeReadIsDroppedAndTheOthersGoOn()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R027
        var rig = new EmailRig();
        rig.Directory.People.Remove("c2");
        var broken = new EmailRig();
        broken.Directory.Throws = true;

        var result = await rig.SendAsync();
        var unreadable = await broken.SendAsync();

        EmailRig.Status(result, "c2").Should().Be(EmailRecipientStatuses.Dropped);
        EmailRig.Code(result, "c2").Should().Be(EmailCodes.RecipientUnavailable);
        result.Accepted.Should().Be(2);
        unreadable.Accepted.Should().Be(0);
        unreadable.Summary.Code.Should().Be(EmailCodes.RecipientUnavailable);
    }
}
