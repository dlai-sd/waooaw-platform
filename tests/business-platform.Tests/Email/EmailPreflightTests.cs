// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R029, WC219-R033, WC219-R035, WC219-R036
// Constitutional basis: C-023, C-041, C-059, C-062, C-063

using System.Text.Json;
using FluentAssertions;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.Email;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.EmailSend;

public sealed class EmailPreflightTests
{
    private sealed class ThrowingGuard : ISandboxGuard
    {
        public Task<SandboxVerdict> CheckAsync(
            string family,
            string targetKind,
            string targetRef,
            CancellationToken ct
        ) => Task.FromException<SandboxVerdict>(new InvalidOperationException("unreadable"));
    }

    private static ExecutorRequest ChildOf(
        EmailRig rig,
        string contact = "c1",
        string domain = EmailKit.PilotDomain
    ) =>
        rig.Request with
        {
            TargetKind = SandboxTargetKinds.AddressHash,
            TargetRef = $"hash-{contact}",
            Rendering = EmailRendering.WithRecipient(
                rig.Request.Rendering,
                EmailKit.Recipient(contact, domain).Reference
            ),
        };

    private static JsonElement WithOutsider() =>
        EmailKit.Rendering(recipients: ["c1", "c2", "c3", "c4"]);

    private static EmailFamilyPreflight Family(EmailRig rig, ISandboxGuard? guard = null) =>
        new(
            new ProviderEmailSenderVerifier(rig.Client),
            rig.Approvals,
            guard ?? rig.Guard,
            rig.Options,
            rig.Clock
        );

    [Theory]
    [InlineData(EmailSenderStates.NeedsOwnerAction, "clinic.example")]
    [InlineData(EmailSenderStates.Failed, "clinic.example")]
    [InlineData(EmailSenderStates.Ready, null)]
    [InlineData(EmailSenderStates.Ready, "other.example")]
    [InlineData(EmailSenderStates.Ready, "mail.waooaw.com")]
    public async Task ASenderThatIsNotAuthenticatedForItsDomainIsRefusedBeforeAnyCall(
        string state,
        string? domain
    )
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R029
        var rig = new EmailRig();
        rig.Client.Sender = new EmailSenderVerification(state, domain);

        var result = await rig.SendAsync();

        result.Summary.Code.Should().Be(EmailCodes.SenderNotAuthenticated);
        result.Accepted.Should().Be(0);
        rig.Client.Sent.Should().BeEmpty();
        // The whole send stopped at the first recipient: the others were never started.
        rig.Memory.Events.Select(item => item.IntentId).Distinct().Should().HaveCount(1);
    }

    [Theory]
    [InlineData("owner@waooaw.com")]
    [InlineData("owner@mail.WAOOAW.example")]
    public async Task AWaooawDomainIsNeverACustomersSenderEvenWhenTheProviderSaysReady(string from)
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R029
        var rendering = EmailKit.Rendering(from: from);
        var rig = new EmailRig(rendering: rendering);
        rig.Client.Sender = new EmailSenderVerification(
            EmailSenderStates.Ready,
            from[(from.IndexOf('@') + 1)..]
        );
        var verifierCalls = 0;
        var family = new EmailFamilyPreflight(
            new CountingVerifier(() => verifierCalls++),
            rig.Approvals,
            rig.Guard,
            rig.Options,
            rig.Clock
        );

        var result = await rig.SendAsync();
        var direct = await family.CheckConnectionAsync(
            ChildOf(rig) with
            {
                Rendering = EmailRendering.WithRecipient(
                    rendering,
                    EmailKit.Recipient("c1").Reference
                ),
            },
            CancellationToken.None
        );

        result.Summary.Code.Should().Be(EmailCodes.SenderNotAuthenticated);
        direct.Code.Should().Be(EmailCodes.SenderNotAuthenticated);
        verifierCalls.Should().Be(0);
        rig.Client.Sent.Should().BeEmpty();
    }

    private sealed class CountingVerifier(Action called) : IEmailSenderVerifier
    {
        public Task<EmailSenderVerification> VerifyAsync(
            Guid tenantId,
            string senderIdentityRef,
            CancellationToken ct
        )
        {
            called();
            return Task.FromResult(
                new EmailSenderVerification(EmailSenderStates.Ready, "x.example")
            );
        }
    }

    [Fact]
    public async Task AnAuthenticatedOwnerSenderPassesAndTheVerifierFailuresRefuse()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R029
        var rig = new EmailRig();
        var ok = await Family(rig).CheckConnectionAsync(ChildOf(rig), CancellationToken.None);
        rig.Client.VerifyThrows = true;
        var down = await Family(rig).CheckConnectionAsync(ChildOf(rig), CancellationToken.None);
        var unconfigured = await new EmailFamilyPreflight(
            new ProviderEmailSenderVerifier(new UnconfiguredEmailProviderClient()),
            rig.Approvals,
            rig.Guard,
            rig.Options,
            rig.Clock
        ).CheckConnectionAsync(ChildOf(rig), CancellationToken.None);
        var crash = await new EmailFamilyPreflight(
            new ThrowingVerifier(),
            rig.Approvals,
            rig.Guard,
            rig.Options,
            rig.Clock
        ).CheckConnectionAsync(ChildOf(rig), CancellationToken.None);

        ok.Passed.Should().BeTrue();
        down.Code.Should().Be(PublicationCodes.NeedsConnection);
        unconfigured.Code.Should().Be(PublicationCodes.NotConfigured);
        crash.Code.Should().Be(PublicationCodes.NeedsConnection);
    }

    private sealed class ThrowingVerifier : IEmailSenderVerifier
    {
        public Task<EmailSenderVerification> VerifyAsync(
            Guid tenantId,
            string senderIdentityRef,
            CancellationToken ct
        ) => Task.FromException<EmailSenderVerification>(new InvalidOperationException("down"));
    }

    [Fact]
    public async Task TheFamilyPartRefusesWhenOffForAnotherOperationOrAnUnreadableRendering()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R029
        var off = new EmailRig(enabled: false);
        var rig = new EmailRig();

        (await Family(off).CheckConnectionAsync(ChildOf(off), CancellationToken.None))
            .Code.Should()
            .Be(PublicationCodes.NotConfigured);
        (
            await Family(rig)
                .CheckConnectionAsync(
                    ChildOf(rig) with
                    {
                        Operation = ExecutorOperations.InstagramPostContent,
                    },
                    CancellationToken.None
                )
        )
            .Code.Should()
            .Be(PublicationCodes.OperationNotAdmitted);
        var broken = ChildOf(rig) with { Rendering = EmailKit.Rendering(recipients: []) };
        (await Family(rig).CheckConnectionAsync(broken, CancellationToken.None))
            .Code.Should()
            .Be(PublicationCodes.InvalidRequest);
        (await Family(rig).CheckTargetAsync(broken, CancellationToken.None))
            .Code.Should()
            .Be(PublicationCodes.InvalidRequest);
        // A target that is not the recipient of the rendering is invalid.
        (
            await Family(rig)
                .CheckTargetAsync(
                    ChildOf(rig) with
                    {
                        TargetRef = "hash-other",
                    },
                    CancellationToken.None
                )
        )
            .Code.Should()
            .Be(PublicationCodes.InvalidRequest);
        (
            await Family(rig)
                .CheckTargetAsync(
                    ChildOf(rig) with
                    {
                        TargetKind = SandboxTargetKinds.Account,
                    },
                    CancellationToken.None
                )
        )
            .Code.Should()
            .Be(PublicationCodes.InvalidRequest);
    }

    [Fact]
    public async Task OnlyAllowListedRecipientsReceiveMailAndOthersAreRefusedAsSandboxOnly()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R033
        var rig = new EmailRig(rendering: WithOutsider());

        var result = await rig.SendAsync(["c1", "c4"]);

        EmailRig.Status(result, "c1").Should().Be(EmailRecipientStatuses.Sent);
        EmailRig.Status(result, "c4").Should().Be(EmailRecipientStatuses.Dropped);
        EmailRig.Code(result, "c4").Should().Be(PublicationCodes.SandboxOnly);
        rig.Client.Sent.Select(call => call.AddressHash).Should().Equal("hash-c1");
        (await rig.IntentOfAsync("c4")).Should().BeNull();
        // The guard answered before any call to the provider.
        var firstSend = rig.Log.IndexOf("send:hash-c1");
        rig.Log.Take(firstSend).Should().Contain("sandbox");
    }

    [Fact]
    public async Task TheGuardIsOnByDefaultAnAbsentListAndAnUnreadableListAllowNobody()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R033
        foreach (var list in new List<string>?[] { [], null, ["nobody.example"] })
        {
            var rig = new EmailRig();
            rig.AllowLists.Emails = list;

            var result = await rig.SendAsync();

            result.Accepted.Should().Be(0);
            result
                .Recipients.Should()
                .OnlyContain(item => item.Code == PublicationCodes.SandboxOnly);
            rig.Client.Sent.Should().BeEmpty();
        }
    }

    [Fact]
    public async Task AnAddressHashOnTheListAllowsThatContactEvenOnAnotherDomain()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R033
        var rig = new EmailRig(rendering: WithOutsider());
        rig.AllowLists.Emails = ["hash-c4"];

        var result = await rig.SendAsync(["c1", "c4"]);

        EmailRig.Status(result, "c4").Should().Be(EmailRecipientStatuses.Sent);
        EmailRig.Code(result, "c1").Should().Be(PublicationCodes.SandboxOnly);
    }

    [Fact]
    public async Task AGuardThatCannotAnswerRefusesAtTheExecutorAndAtThePreFlight()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R033
        var guard = new ThrowingGuard();
        var rig = new EmailRig(guard: guard);

        var result = await rig.SendAsync();
        var target = await Family(rig, guard)
            .CheckTargetAsync(ChildOf(rig), CancellationToken.None);

        result.Recipients.Should().OnlyContain(item => item.Code == PublicationCodes.SandboxOnly);
        target.Code.Should().Be(PublicationCodes.SandboxOnly);
        rig.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task TheSandboxIsCheckedBeforeTheApprovalIsRead()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R033
        var rig = new EmailRig();
        rig.Approvals.Throws = true;

        var refused = await Family(rig)
            .CheckTargetAsync(ChildOf(rig, "c4", "other.example"), CancellationToken.None);

        refused.Code.Should().Be(PublicationCodes.SandboxOnly);
    }

    [Fact]
    public void TheAllowListIsReadFromSandboxAllowEmailAndAbsentMeansEmpty()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R033
        var set = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { ["Sandbox:AllowEmail"] = "pilot.example, hash-x" }
            )
            .Build();
        var indexed = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?> { ["Sandbox:AllowEmail:0"] = "a.example" }
            )
            .Build();

        ConfigurationSandboxAllowLists
            .KeyFor(SandboxFamilies.Email)
            .Should()
            .Be("Sandbox:AllowEmail");
        new ConfigurationSandboxAllowLists(set)
            .For(SandboxFamilies.Email)
            .Should()
            .Equal("pilot.example", "hash-x");
        new ConfigurationSandboxAllowLists(indexed)
            .For(SandboxFamilies.Email)
            .Should()
            .Equal("a.example");
        new ConfigurationSandboxAllowLists(new ConfigurationBuilder().Build())
            .For(SandboxFamilies.Email)
            .Should()
            .BeEmpty();
    }

    [Fact]
    public async Task TheSharedGuardKnowsTheEmailTargetKinds()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R033
        var rig = new EmailRig();

        (
            await rig.Guard.CheckAsync(
                SandboxFamilies.Email,
                SandboxTargetKinds.RecipientDomain,
                "pilot.example",
                default
            )
        )
            .Allowed.Should()
            .BeTrue();
        (
            await rig.Guard.CheckAsync(
                SandboxFamilies.Email,
                SandboxTargetKinds.AddressHash,
                "hash-c1",
                default
            )
        )
            .Allowed.Should()
            .BeFalse();
        (
            await rig.Guard.CheckAsync(
                SandboxFamilies.Email,
                SandboxTargetKinds.Account,
                "pilot.example",
                default
            )
        )
            .Allowed.Should()
            .BeFalse();
    }

    [Fact]
    public async Task ASendWithNoRegisteredUnitIsPriceUnknownWithNoRunAndNoHold()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R035
        foreach (var throws in new[] { false, true })
        {
            var rig = new EmailRig();
            rig.Units.Registered = false;
            rig.Units.Throws = throws;

            var result = await rig.SendAsync();

            result.Summary.Code.Should().Be(EmailCodes.PriceUnknown);
            rig.Reservations.Reserved.Should().BeEmpty();
            rig.Reservations.Held.Should().BeFalse();
            rig.Memory.Events.Should().BeEmpty();
            rig.Client.Sent.Should().BeEmpty();
        }
    }

    [Fact]
    public async Task ARefusedReservationStopsTheSendBeforeTheFanOut()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R035
        var rig = new EmailRig();
        rig.Reservations.CanReserve = false;
        rig.Reservations.Refusal = MetaPublishCodes.AllowanceReached;
        var unknown = new EmailRig();
        unknown.Reservations.CanReserve = false;

        (await rig.SendAsync()).Summary.Code.Should().Be(MetaPublishCodes.AllowanceReached);
        (await unknown.SendAsync()).Summary.Code.Should().Be(EmailCodes.PriceUnknown);
        rig.Client.Sent.Should().BeEmpty();
        rig.Memory.Events.Should().BeEmpty();
    }

    [Fact]
    public async Task ACostedSendReservesBeforeTheFanOutAndSettlesFromTheAcceptedCount()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R035
        var rig = new EmailRig();
        rig.Consent.Without.Add("c2");

        var result = await rig.SendAsync();

        rig.Reservations.Reserved.Should().Equal(3);
        rig.Log.IndexOf("reserve").Should().BeLessThan(rig.Log.IndexOf("send:hash-c1"));
        rig.Reservations.Settled.Should().Equal(("reservation-1", 2));
        result.Accepted.Should().Be(2);
    }

    [Fact]
    public async Task TheCostPortChargesTheEmailFamilyOnlyAndLeavesEveryOtherFamilyToItsOwnPort()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R035
        var log = new List<string>();
        var reservations = new FakeReservations();
        var port = new EmailCostReservationPort(new FakeCost(log), reservations);
        var email = EmailKit.Request();
        var other = PublicationKit.Request();

        (await port.CheckAsync(email, default)).Code.Should().Be(EmailCodes.PriceUnknown);
        await reservations.ReserveAsync(email, 1, default);
        (await port.CheckAsync(email, default)).Passed.Should().BeTrue();
        (await port.CheckAsync(other, default)).Passed.Should().BeTrue();
        log.Should().Equal("cost");
        (await new UnconfiguredEmailSpendReservations().ReserveAsync(email, 1, default))
            .Code.Should()
            .Be(EmailCodes.PriceUnknown);
        await new UnconfiguredEmailSpendReservations().SettleAsync("x", 0, default);
        (
            await new UnregisteredEmailThreadCatalogUnits().IsRegisteredAsync(
                EmailUnits.Message,
                default
            )
        )
            .Should()
            .BeFalse();
    }

    [Fact]
    public async Task ASendIsRefusedOnceTheApprovalIsOlderThan24Hours()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R036
        var rig = new EmailRig(rendering: EmailKit.Rendering(end: EmailKit.Now.AddDays(5)));
        var approvedAt = EmailKit.Now.AddHours(-1);
        var day = DateOnly.FromDateTime(EmailKit.Now.UtcDateTime);
        EmailApproval At(DateTimeOffset approved, DateTimeOffset scope) =>
            new(approved, scope, EmailKit.SenderRef, day, day.AddDays(5));

        // Exactly 24 hours still stands; a minute more does not.
        rig.Approvals.Approval = At(EmailKit.Now.AddHours(-24), EmailKit.Now.AddHours(-1));
        (await rig.SendAsync(["c1"])).Accepted.Should().Be(1);
        var expired = new EmailRig(rendering: EmailKit.Rendering(end: EmailKit.Now.AddDays(5)));
        expired.Approvals.Approval = At(EmailKit.Now.AddHours(-24).AddMinutes(-1), approvedAt);
        var scopeExpired = new EmailRig(
            rendering: EmailKit.Rendering(end: EmailKit.Now.AddDays(5))
        );
        scopeExpired.Approvals.Approval = At(approvedAt, EmailKit.Now.AddHours(-25));

        var one = await expired.SendAsync();
        var two = await scopeExpired.SendAsync();

        one.Summary.Code.Should().Be(EmailCodes.ApprovalExpired);
        two.Summary.Code.Should().Be(EmailCodes.ApprovalExpired);
        expired.Client.Sent.Should().BeEmpty();
        expired.Memory.Events.Should().BeEmpty();
        scopeExpired.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task ASequencePlanKeepsItsPlanWindowButEachSendNeedsItsOwnApprovalWithinTwentyFourHours()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R036
        var rendering = EmailKit.Rendering(sequencePlan: true, offerRef: "offer-1");
        var rig = new EmailRig(rendering: rendering);
        // The plan was approved 30 hours ago (inside its 72 hours); this send's own acts were not made within 24 hours.
        rig.Approvals.Approval = new EmailApproval(
            EmailKit.Now.AddHours(-30),
            EmailKit.Now.AddHours(-30),
            EmailKit.SenderRef,
            DateOnly.FromDateTime(EmailKit.Now.UtcDateTime),
            DateOnly.FromDateTime(EmailKit.Now.UtcDateTime)
        );

        var result = await rig.SendAsync();
        rig.Approvals.Approval = null;
        var unapproved = await rig.SendAsync();

        result.Summary.Code.Should().Be(EmailCodes.ApprovalExpired);
        unapproved.Summary.Code.Should().Be(PublicationCodes.NotApproved);
        rig.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task TheOfferIsReadAgainAtDispatchForASequenceSend()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R036
        var rendering = EmailKit.Rendering(sequencePlan: true, offerRef: "offer-1");
        var current = new EmailRig(rendering: rendering);
        var changed = new EmailRig(rendering: rendering);
        changed.Offers.Current = false;
        var unreadable = new EmailRig(rendering: rendering);
        unreadable.Offers.Current = null;
        var noOffer = new EmailRig(rendering: EmailKit.Rendering(sequencePlan: true));
        var plain = new EmailRig();
        plain.Offers.Current = false;

        (await current.SendAsync()).Accepted.Should().Be(3);
        (await changed.SendAsync()).Summary.Code.Should().Be(EmailCodes.OfferTermsChanged);
        (await unreadable.SendAsync()).Summary.Code.Should().Be(EmailCodes.OfferTermsChanged);
        (await noOffer.SendAsync()).Summary.Code.Should().Be(EmailCodes.OfferTermsChanged);
        // A send that names no offer and is no sequence has nothing to recheck.
        (await plain.SendAsync())
            .Accepted.Should()
            .Be(3);
        changed.Client.Sent.Should().BeEmpty();
    }

    [Fact]
    public async Task AnApprovalThatCannotBeReadAndAClosedSendWindowRefuseBeforeAnyCall()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R036
        var throwing = new EmailRig();
        throwing.Approvals.Throws = true;
        var closed = new EmailRig();
        closed.Clock.Value = EmailKit.Now.AddHours(7);
        closed.RefreshApproval();
        var early = new EmailRig();
        early.Clock.Value = EmailKit.Now.AddHours(-2);

        (await throwing.SendAsync()).Summary.Code.Should().Be(PublicationCodes.NotApproved);
        (await closed.SendAsync()).Summary.Code.Should().Be(EmailCodes.WindowClosed);
        (await early.SendAsync()).Summary.Code.Should().Be(EmailCodes.WindowClosed);
        // The family part says the same at pre-flight 5 for a recipient whose turn comes after the window closed.
        var target = await Family(closed).CheckTargetAsync(ChildOf(closed), CancellationToken.None);
        target.Code.Should().Be(EmailCodes.WindowClosed);
    }

    [Fact]
    public async Task TheConfirmedSenderAndDaysAreTheOnesSentWith()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R036
        var otherSender = new EmailRig();
        otherSender.Approvals.Approval = otherSender.Approvals.Approval! with
        {
            SenderIdentityRef = "sender-9",
        };
        var otherDay = new EmailRig();
        var tomorrow = DateOnly.FromDateTime(EmailKit.Now.UtcDateTime).AddDays(1);
        otherDay.Approvals.Approval = otherDay.Approvals.Approval! with
        {
            WindowStart = tomorrow,
            WindowEnd = tomorrow,
        };
        var missing = new EmailRig();
        missing.Approvals.Approval = null;

        var one = await Family(otherSender).CheckTargetAsync(ChildOf(otherSender), default);
        var two = await Family(otherDay).CheckTargetAsync(ChildOf(otherDay), default);
        var three = await Family(missing).CheckTargetAsync(ChildOf(missing), default);

        one.Code.Should().Be(PublicationCodes.ScopeTargetChanged);
        two.Code.Should().Be(PublicationCodes.ScopeTargetChanged);
        three.Code.Should().Be(PublicationCodes.NotApproved);
    }

    [Fact]
    public async Task AnUnsubscribeLinkIsRequiredAndTheSendIsBlockedWithoutOne()
    {
        // Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R028
        var noBase = new EmailRig(unsubscribeBaseUrl: null);
        var http = new EmailRig(unsubscribeBaseUrl: "http://plain.example/u");
        var noSecret = new EmailRig();
        noSecret.Signer.Absent = true;

        (await noBase.SendAsync()).Summary.Code.Should().Be(PublicationCodes.NotConfigured);
        (await http.SendAsync()).Summary.Code.Should().Be(PublicationCodes.NotConfigured);
        (await noSecret.SendAsync()).Summary.Code.Should().Be(PublicationCodes.NotConfigured);
        noBase.Client.Sent.Should().BeEmpty();
        noSecret.Client.Sent.Should().BeEmpty();
        noSecret.Memory.Events.Should().BeEmpty();
    }
}
