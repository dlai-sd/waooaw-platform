// Implements: architecture/reference/components/dma-executors-pack.md §6.11 GX-BKP-R005 to GX-BKP-R007, GX-BKP-R010, GX-BKP-R011, GX-BKP-R012 (WC217-R050 to WC217-R052, WC217-R055 to WC217-R057)
// Constitutional basis: C-023, C-041, C-059, C-063

using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Controllers;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Booking;

public sealed class BookingWebhookTests
{
    private const string Paid = NeutralPaymentEventParser.Paid;

    private static async Task<BookingHold> HoldAsync(BookingRig rig, Guid booking) =>
        (await rig.Holds.GetAsync(BookingRig.Tenant, BookingRig.Relationship, booking, default))!;

    [Fact]
    public async Task R050_ABadSignatureIsRefusedBeforeTheBodyIsParsedAndChangesNothing()
    {
        var rig = new BookingRig();
        var before = await rig.HeldWithLinkAsync();
        var intents = rig.Intents.All.Count;
        var parser = new SpyParser();
        var receiver = rig.Receiver(parser: parser);

        var forged = await receiver.ReceiveAsync(
            BookingRig.Event("evt-1", Paid, "pay_1"),
            "forged",
            default
        );
        var absent = await receiver.ReceiveAsync(
            BookingRig.Event("evt-1", Paid, "pay_1"),
            null,
            default
        );
        var garbage = await receiver.ReceiveAsync("not json"u8.ToArray(), "forged", default);

        Assert.All(
            new[] { forged, absent, garbage },
            outcome =>
            {
                Assert.Equal(WebhookStatuses.Refused, outcome.Status);
                Assert.Equal(BookingCodes.AuthorityDenied, outcome.Code);
            }
        );
        Assert.Equal(0, parser.Parses);
        Assert.Equal(intents, rig.Intents.All.Count);
        Assert.Equal(before, await HoldAsync(rig, before.HoldId));
    }

    [Fact]
    public void R050_ASignatureIsAnHmacOverTheRawBodyAndNoSettingSkipsIt()
    {
        const string signing = "unit-test-signing-material";
        var body = BookingRig.Event("evt-1", Paid, "pay_1");
        var configured = new ConfigurationBuilder()
            .AddInMemoryCollection(
                new Dictionary<string, string?>
                {
                    [ConfiguredPaymentWebhookVerifier.SigningSetting] = signing,
                }
            )
            .Build();
        var verifier = new ConfiguredPaymentWebhookVerifier(configured);
        var good = Convert.ToHexStringLower(
            HMACSHA256.HashData(Encoding.UTF8.GetBytes(signing), body)
        );

        Assert.True(verifier.Verify(body, good));
        Assert.False(verifier.Verify([.. body, (byte)' '], good));
        Assert.False(verifier.Verify(body, good[..^1] + (good[^1] == '0' ? '1' : '0')));
        Assert.False(verifier.Verify(body, ""));
        Assert.False(verifier.Verify(body, null));

        var unset = new ConfiguredPaymentWebhookVerifier(new ConfigurationBuilder().Build());
        Assert.False(unset.Verify(body, good));
        Assert.False(unset.Verify(body, ""));

        var bypass = new Regex("bypass|skip|insecure|disable|unsigned", RegexOptions.IgnoreCase);
        foreach (
            var type in new[]
            {
                typeof(BookingOptions),
                typeof(ConfiguredPaymentWebhookVerifier),
                typeof(PaymentWebhookReceiver),
            }
        )
            Assert.DoesNotContain(
                type.GetMembers(
                    BindingFlags.Public
                        | BindingFlags.Instance
                        | BindingFlags.Static
                        | BindingFlags.DeclaredOnly
                ),
                member => bypass.IsMatch(member.Name)
            );
    }

    [Theory]
    [InlineData("demo")]
    [InlineData("uat")]
    [InlineData("production")]
    [InlineData("development")]
    public async Task R050_NoEnvironmentAcceptsAnUnsignedEventAndTheRouteAnswersUnauthorized(
        string environment
    )
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();
        var options = new BookingOptions(true, environment, "TEST", TimeSpan.FromSeconds(60));
        var receiver = new PaymentWebhookReceiver(
            new ConfiguredPaymentWebhookVerifier(new ConfigurationBuilder().Build()),
            new NeutralPaymentEventParser(),
            rig.Holds,
            rig.Intents,
            rig.Settlement,
            options,
            rig.Clock
        );
        var controller = new PaymentWebhookController(receiver)
        {
            ControllerContext = new ControllerContext { HttpContext = new DefaultHttpContext() },
        };
        controller.Request.Body = new MemoryStream(BookingRig.Event("evt-9", Paid, "pay_1"));
        controller.Request.Headers[PaymentWebhookController.SignatureHeader] = "";

        var result = await controller.ReceiveAsync(default);

        Assert.IsType<UnauthorizedObjectResult>(result);
        Assert.Equal(held, await HoldAsync(rig, held.HoldId));
    }

    [Fact]
    public async Task R051_ADuplicateEventIsIgnoredAndTheSameIdWithAnotherDigestIsAConflict()
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();
        var receiver = rig.Receiver();
        var body = BookingRig.Event("evt-1", Paid, "pay_1");

        var first = await receiver.ReceiveAsync(body, "valid", default);
        var afterFirst = await HoldAsync(rig, held.HoldId);
        var repeat = await receiver.ReceiveAsync(body, "valid", default);
        var changed = await receiver.ReceiveAsync(
            BookingRig.Event("evt-1", Paid, "pay_1", amount: 1),
            "valid",
            default
        );

        Assert.Equal(WebhookStatuses.Applied, first.Status);
        Assert.Equal(WebhookStatuses.Duplicate, repeat.Status);
        Assert.Equal(WebhookStatuses.Conflict, changed.Status);
        Assert.Equal(PublicationCodes.IdempotencyConflict, changed.Code);
        Assert.Equal(PaymentStatuses.Paid, afterFirst.PaymentStatus);
        Assert.Equal(afterFirst, await HoldAsync(rig, held.HoldId));
    }

    [Fact]
    public async Task R051_ShuffledAndDuplicatedEventSequencesEndInTheSameState()
    {
        var events = new[]
        {
            BookingRig.Event("evt-a", Paid, "pay_1"),
            BookingRig.Event("evt-b", NeutralPaymentEventParser.Failed, "pay_1", null, null),
            BookingRig.Event("evt-c", NeutralPaymentEventParser.Expired, "pay_1", null, null),
        };
        var random = new Random(217);
        var ends = new HashSet<string>();
        for (var run = 0; run < 24; run++)
        {
            var rig = new BookingRig();
            var held = await rig.HeldWithLinkAsync();
            var receiver = rig.Receiver();
            foreach (var body in events.Concat(events).OrderBy(_ => random.Next()))
                await receiver.ReceiveAsync(body, "valid", default);
            var end = await HoldAsync(rig, held.HoldId);
            ends.Add($"{end.State}|{end.PaymentStatus}");
        }

        Assert.Equal($"{BookingStates.Held}|{PaymentStatuses.Paid}", Assert.Single(ends));
    }

    [Fact]
    public async Task R051_AnEventForAPaymentNotYetRecordedIsHeldAndTheSweepSettlesItOnceRecorded()
    {
        var rig = new BookingRig();
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        rig.Payments.TimeoutAfterCreating = true;
        await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(held.BookingRef!.Value), default);
        rig.Payments.TimeoutAfterCreating = false;
        var intents = rig.Intents.All.Count;

        var early = await rig.Receiver()
            .ReceiveAsync(BookingRig.Event("evt-1", Paid, "pay_1"), "valid", default);
        rig.Payments.Statuses["pay_1"] = new PaymentStatusResult(
            ProviderPaymentStatuses.Paid,
            BookingRig.Amount,
            BookingRig.Currency,
            BookingRig.Start.AddMinutes(10)
        );
        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(WebhookStatuses.Held, early.Status);
        Assert.Equal(intents, rig.Intents.All.Count);
        var settled = await HoldAsync(rig, held.BookingRef!.Value);
        Assert.Equal(PaymentStatuses.Paid, settled.PaymentStatus);
        Assert.Equal(BookingStates.Held, settled.State);
    }

    [Theory]
    [InlineData(1L, BookingRig.Currency)]
    [InlineData(BookingRig.Amount, "XXX")]
    [InlineData(null, BookingRig.Currency)]
    public async Task R052_ACapturedAmountOrCurrencyThatDiffersLeavesTheBookingUnconfirmedAndAlertsTheOwner(
        long? amount,
        string currency
    )
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();

        var outcome = await rig.Receiver()
            .ReceiveAsync(
                BookingRig.Event("evt-1", Paid, "pay_1", amount, currency),
                "valid",
                default
            );
        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(WebhookStatuses.Applied, outcome.Status);
        var hold = await HoldAsync(rig, held.HoldId);
        Assert.Equal(PaymentStatuses.Reconciling, hold.PaymentStatus);
        Assert.Equal(BookingStates.Held, hold.State);
        var alert = Assert.Single(rig.Alerts.Sent);
        Assert.Equal(BookingAlertCodes.AmountMismatch, alert.Code);
        Assert.Equal(held.HoldId, alert.BookingRef);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.Contains("refund", StringComparison.OrdinalIgnoreCase)
        );
    }

    [Fact]
    public void R052_NothingIsRefundedAutomaticallyBecauseTheProviderPortHasNoRefundOrChargeMember()
    {
        var money = new Regex("refund|reverse|charge|capture|payout", RegexOptions.IgnoreCase);

        Assert.DoesNotContain(
            typeof(IPaymentProviderClient).GetMethods(),
            method => money.IsMatch(method.Name)
        );
        Assert.DoesNotContain(
            typeof(IBookingPaymentConnection).GetMethods(),
            method => money.IsMatch(method.Name)
        );
    }

    [Fact]
    public async Task R055_AnUnpaidHoldIsReleasedAtExpiryAndTheSlotCanBeHeldAgain()
    {
        var rig = new BookingRig();
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        var early = await rig.Executor.HoldBookingAsync(rig.HoldRequest(key: "early"), default);
        await rig.Reconciler.SweepAsync(default);
        Assert.Equal(BookingStates.Held, (await HoldAsync(rig, held.BookingRef!.Value)).State);

        rig.Clock.Advance(TimeSpan.FromHours(2));
        await rig.Reconciler.SweepAsync(default);
        rig.Terms.Terms = BookingRig.DefaultTerms() with
        {
            HoldExpiresAt = BookingRig.Start.AddHours(5),
        };
        var again = await rig.Executor.HoldBookingAsync(rig.HoldRequest(key: "again"), default);

        Assert.Equal(BookingCodes.SlotUnavailable, early.Code);
        Assert.Equal(BookingStates.Expired, (await HoldAsync(rig, held.BookingRef!.Value)).State);
        Assert.True(again.Succeeded, again.Code);
        Assert.NotEqual(held.BookingRef, again.BookingRef);
    }

    [Fact]
    public async Task R055_APaymentAfterExpiryIsReconcilingForTheOwnerAndNeverDoubleBooks()
    {
        var rig = new BookingRig();
        var first = await rig.HeldWithLinkAsync();
        rig.Clock.Advance(TimeSpan.FromHours(2));
        await rig.Reconciler.SweepAsync(default);
        rig.Terms.Terms = BookingRig.DefaultTerms() with
        {
            HoldExpiresAt = BookingRig.Start.AddHours(5),
        };
        var second = await rig.Executor.HoldBookingAsync(rig.HoldRequest(key: "second"), default);

        var late = await rig.Receiver()
            .ReceiveAsync(
                BookingRig.Event("evt-1", Paid, "pay_1", at: BookingRig.Start.AddMinutes(30)),
                "valid",
                default
            );

        Assert.Equal(WebhookStatuses.Applied, late.Status);
        var expired = await HoldAsync(rig, first.HoldId);
        Assert.Equal(BookingStates.Expired, expired.State);
        Assert.Equal(PaymentStatuses.Reconciling, expired.PaymentStatus);
        var current = await HoldAsync(rig, second.BookingRef!.Value);
        Assert.Equal(BookingStates.Held, current.State);
        Assert.Null(current.PaymentStatus);
        Assert.Contains(
            rig.Alerts.Sent,
            alert => alert.Code == BookingAlertCodes.PaymentAfterExpiry
        );
    }

    [Fact]
    public async Task R055_ACaptureStampedAfterTheExpiryIsReconcilingEvenBeforeTheSweepRuns()
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();

        await rig.Receiver()
            .ReceiveAsync(
                BookingRig.Event("evt-1", Paid, "pay_1", at: BookingRig.Start.AddHours(2)),
                "valid",
                default
            );
        rig.Clock.Advance(TimeSpan.FromHours(3));
        await rig.Reconciler.SweepAsync(default);

        var hold = await HoldAsync(rig, held.HoldId);
        Assert.Equal(PaymentStatuses.Reconciling, hold.PaymentStatus);
        Assert.Equal(BookingStates.Held, hold.State);
    }

    [Fact]
    public async Task R055_APaidHoldIsNotReleasedAtExpiry()
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();
        await rig.Receiver()
            .ReceiveAsync(BookingRig.Event("evt-1", Paid, "pay_1"), "valid", default);

        rig.Clock.Advance(TimeSpan.FromHours(2));
        await rig.Reconciler.SweepAsync(default);

        var hold = await HoldAsync(rig, held.HoldId);
        Assert.Equal(BookingStates.Held, hold.State);
        Assert.Equal(PaymentStatuses.Paid, hold.PaymentStatus);
    }

    [Fact]
    public async Task R056_TheSweepFetchesEveryOpenPaymentAndSettlesTheOnesWhoseWebhookWasLost()
    {
        var rig = new BookingRig();
        var paid = await rig.HeldWithLinkAsync();
        rig.Payments.Statuses["pay_1"] = new PaymentStatusResult(
            ProviderPaymentStatuses.Paid,
            BookingRig.Amount,
            BookingRig.Currency,
            BookingRig.Start.AddMinutes(5)
        );

        await rig.Reconciler.SweepAsync(default);
        var calls = rig.Payments.ProviderCalls;
        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(PaymentStatuses.Paid, (await HoldAsync(rig, paid.HoldId)).PaymentStatus);
        Assert.Contains("client.status", rig.Log);
        Assert.Equal(calls, rig.Payments.ProviderCalls);
    }

    [Fact]
    public async Task R056_TheSweepSettlesAFailedAndAnExpiredLinkToo()
    {
        var failedRig = new BookingRig();
        var failed = await failedRig.HeldWithLinkAsync();
        failedRig.Payments.Statuses["pay_1"] = new PaymentStatusResult(
            ProviderPaymentStatuses.Failed,
            null,
            null,
            null
        );
        var expiredRig = new BookingRig();
        var expired = await expiredRig.HeldWithLinkAsync();
        expiredRig.Payments.Statuses["pay_1"] = new PaymentStatusResult(
            ProviderPaymentStatuses.Expired,
            null,
            null,
            null
        );

        await failedRig.Reconciler.SweepAsync(default);
        await expiredRig.Reconciler.SweepAsync(default);

        Assert.Equal(
            PaymentStatuses.Failed,
            (await HoldAsync(failedRig, failed.HoldId)).PaymentStatus
        );
        Assert.Equal(
            PaymentStatuses.Expired,
            (await HoldAsync(expiredRig, expired.HoldId)).PaymentStatus
        );
    }

    [Fact]
    public async Task R057_ACapturedPaymentIsRecordedAsEvidenceWhileStoppedAndNeverReversed()
    {
        var rig = new BookingRig();
        var held = await rig.HeldWithLinkAsync();
        rig.Chain.EmergencyStop = true;

        var outcome = await rig.Receiver()
            .ReceiveAsync(BookingRig.Event("evt-1", Paid, "pay_1"), "valid", default);
        var confirm = await rig.Executor.ConfirmBookingAsync(
            rig.ConfirmRequest(held.HoldId, 2),
            default
        );

        Assert.Equal(WebhookStatuses.Applied, outcome.Status);
        var hold = await HoldAsync(rig, held.HoldId);
        Assert.Equal(PaymentStatuses.Paid, hold.PaymentStatus);
        Assert.Equal(BookingStates.Held, hold.State);
        Assert.NotEqual(BookingStates.Confirmed, hold.State);
        Assert.False(confirm.Succeeded);
        Assert.Equal(PublicationCodes.Stopped, confirm.Code);
        Assert.DoesNotContain(
            rig.Log,
            entry => entry.Contains("refund", StringComparison.OrdinalIgnoreCase)
        );
    }
}
