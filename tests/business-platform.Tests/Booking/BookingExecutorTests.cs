// Implements: architecture/reference/components/dma-executors-pack.md §6.11 GX-BKP-R001 to GX-BKP-R004, GX-BKP-R012 to GX-BKP-R014 (WC217-R046 to WC217-R049, WC217-R057 to WC217-R059)
// Constitutional basis: C-023, C-041, C-059, C-063

using System.Reflection;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Booking;

public sealed class BookingExecutorTests
{
    private static string Iso(DateTimeOffset value) => value.ToString("O");

    [Fact]
    public async Task R046_NoProviderCallAndNoBookingChangeRunsWithoutACeDecision()
    {
        var rig = new BookingRig();
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        Assert.True(held.Succeeded, held.Code);
        var booking = held.BookingRef!.Value;
        var before = await rig.Holds.GetAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            booking,
            default
        );

        rig.Chain.DecisionPresent = false;
        var link = await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(booking), default);
        var confirm = await rig.Executor.ConfirmBookingAsync(
            rig.ConfirmRequest(booking, before!.Version),
            default
        );
        var cancel = await rig.Executor.CancelBookingAsync(rig.CancelRequest(booking), default);
        var secondHold = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest(
                BookingRig.DefaultTerms(BookingRig.Start.AddDays(3)),
                key: "key-hold-2"
            ),
            default
        );

        Assert.All(
            new[] { link, confirm, cancel, secondHold },
            result => Assert.Equal(PublicationCodes.NotApproved, result.Code)
        );
        Assert.Equal(0, rig.Payments.ProviderCalls);
        var after = await rig.Holds.GetAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            booking,
            default
        );
        Assert.Equal(before, after);
        Assert.True(
            await rig.Holds.IsSlotFreeAsync(
                BookingRig.Tenant,
                BookingRig.Relationship,
                BookingRig.Start.AddDays(3),
                default
            )
        );
    }

    [Theory]
    [InlineData("")]
    [InlineData("gbp.post.create")]
    [InlineData("booking.delete")]
    [InlineData("payment.refund")]
    [InlineData("instagram.post_content")]
    public async Task R046_AMissingOrUnlistedOperationIsDeniedBeforeAnyCall(string operation)
    {
        var rig = new BookingRig();
        var request = rig.Request(operation, new { bookingRef = Guid.NewGuid().ToString("D") });

        var result = await rig.Executor.ExecuteAsync(request, default);

        Assert.Equal(PublicationCodes.OperationNotAdmitted, result.Code);
        Assert.Equal(0, rig.Chain.Runs);
        Assert.Equal(0, rig.Payments.ProviderCalls);
    }

    [Fact]
    public async Task R046_AnOperationThatDoesNotMatchTheMethodIsDenied()
    {
        var rig = new BookingRig();
        var request = rig.LinkRequest(Guid.NewGuid());

        var result = await rig.Executor.HoldBookingAsync(request, default);

        Assert.Equal(PublicationCodes.OperationNotAdmitted, result.Code);
        Assert.Equal(0, rig.Chain.Runs);
    }

    [Fact]
    public void R046_TheFourOperationsAreAdmittedByNameAndEffectClass()
    {
        Assert.Equal(
            new[]
            {
                ExecutorOperations.BookingHold,
                ExecutorOperations.BookingConfirm,
                ExecutorOperations.BookingCancel,
                ExecutorOperations.PaymentLinkCreate,
            },
            BookingOperations.All
        );
        Assert.All(
            BookingOperations.All.Where(name => name != ExecutorOperations.PaymentLinkCreate),
            name => Assert.Equal(EffectClasses.Reservation, ExecutorOperations.EffectClassOf[name])
        );
        Assert.Equal(
            EffectClasses.MoneyRequest,
            ExecutorOperations.EffectClassOf[ExecutorOperations.PaymentLinkCreate]
        );
    }

    [Fact]
    public async Task R046_AHoldConfirmationAndCancellationRunThroughTheSamePass()
    {
        var rig = new BookingRig();
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        var booking = held.BookingRef!.Value;
        var stale = await rig.Executor.ConfirmBookingAsync(
            rig.ConfirmRequest(booking, 99, "confirm-stale"),
            default
        );
        var confirmed = await rig.Executor.ConfirmBookingAsync(
            rig.ConfirmRequest(booking, 1, "confirm-current"),
            default
        );
        var cancelled = await rig.Executor.CancelBookingAsync(rig.CancelRequest(booking), default);

        Assert.Equal(BookingStates.Held, held.BookingState);
        Assert.Equal(BookingCodes.VersionConflict, stale.Code);
        Assert.Equal(BookingStates.Confirmed, confirmed.BookingState);
        Assert.Equal(BookingStates.Cancelled, cancelled.BookingState);
        Assert.True(
            await rig.Holds.IsSlotFreeAsync(
                BookingRig.Tenant,
                BookingRig.Relationship,
                rig.Terms.Terms!.SlotStart,
                default
            )
        );
    }

    [Fact]
    public async Task R047_OnlyTheExactApprovedSlotPriceAmountCurrencyAndPayeeAreUsed()
    {
        var rig = new BookingRig();
        var approved = rig.Terms.Terms!;

        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        var link = await rig.Executor.CreatePaymentLinkAsync(
            rig.LinkRequest(held.BookingRef!.Value),
            default
        );

        var hold = await rig.Holds.GetAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            held.BookingRef!.Value,
            default
        );
        Assert.Equal(approved.Service, hold!.Service);
        Assert.Equal(approved.SlotStart, hold.SlotStart);
        Assert.Equal(approved.SlotEnd, hold.SlotEnd);
        Assert.Equal(approved.ContactRef, hold.ContactRef);
        Assert.Equal(approved.Price.AmountMinor, hold.ApprovedAmountMinor);
        Assert.Equal(approved.Price.Currency, hold.ApprovedCurrency);
        var sent = Assert.Single(rig.Payments.Requests);
        Assert.Equal(approved.Price.AmountMinor, sent.AmountMinor);
        Assert.Equal(approved.Price.Currency, sent.Currency);
        Assert.Equal(approved.PayeeAccountRef, sent.PayeeAccountRef);
        Assert.Equal(approved.HoldExpiresAt, sent.ExpiresAt);
        Assert.True(link.Succeeded, link.Code);
        Assert.NotNull(sent.DecisionRef);
    }

    [Fact]
    public async Task R047_APriceOutsideTheOwnersApprovedListIsRefusedBeforeAnyCall()
    {
        var rig = new BookingRig();

        var outside = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest(change: body => body["amountMinor"] = 999L),
            default
        );
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        var linkOutside = await rig.Executor.CreatePaymentLinkAsync(
            rig.LinkRequest(held.BookingRef!.Value, change: body => body["amountMinor"] = 999L),
            default
        );

        Assert.Equal(BookingCodes.OfferTerms, outside.Code);
        Assert.Equal(BookingCodes.OfferTerms, linkOutside.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
    }

    [Theory]
    [InlineData("service", "svc_other")]
    [InlineData("contactRef", "contact_9")]
    [InlineData("leadCaseRef", "lead_9")]
    [InlineData("slotStart", "2026-12-13T08:30:00.0000000+00:00")]
    [InlineData("holdExpiresAt", "2026-12-11T08:30:00.0000000+00:00")]
    public async Task R047_AChangedFieldIsRefusedBeforeAnyCall(string field, string value)
    {
        var rig = new BookingRig();

        var result = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest(change: body => body[field] = value),
            default
        );

        Assert.Equal(PublicationCodes.DigestMismatch, result.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
        Assert.True(
            await rig.Holds.IsSlotFreeAsync(
                BookingRig.Tenant,
                BookingRig.Relationship,
                rig.Terms.Terms!.SlotStart,
                default
            )
        );
    }

    [Fact]
    public async Task R047_APayeeAccountOrDigestThatDiffersFromTheApprovalIsRefused()
    {
        var rig = new BookingRig();

        var payee = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest(change: body => body["payeeAccountRef"] = "payee_other"),
            default
        );
        var digest = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest() with
            {
                ArtifactDigest = "another-digest",
            },
            default
        );
        rig.Terms.Terms = null;
        var unapproved = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest(BookingRig.DefaultTerms()),
            default
        );

        Assert.Equal(PublicationCodes.ScopeTargetChanged, payee.Code);
        Assert.Equal(PublicationCodes.DigestMismatch, digest.Code);
        Assert.Equal(PublicationCodes.NotApproved, unapproved.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
    }

    [Fact]
    public async Task R047_ALinkWhoseAmountIsNotTheHeldAmountIsRefused()
    {
        var rig = new BookingRig();
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);

        var result = await rig.Executor.CreatePaymentLinkAsync(
            rig.LinkRequest(
                held.BookingRef!.Value,
                change: body =>
                {
                    body["priceRef"] = "price_long";
                    body["amountMinor"] = BookingRig.Amount * 2;
                }
            ),
            default
        );

        Assert.Equal(PublicationCodes.DigestMismatch, result.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
    }

    [Fact]
    public async Task R048_TheSameRequestTwiceMakesOneBookingAndOneHold()
    {
        var rig = new BookingRig();
        var request = rig.HoldRequest();

        var first = await rig.Executor.HoldBookingAsync(request, default);
        var second = await rig.Executor.HoldBookingAsync(request, default);

        Assert.True(first.Succeeded, first.Code);
        Assert.True(second.Succeeded, second.Code);
        Assert.Equal(first.BookingRef, second.BookingRef);
        Assert.Single(rig.Intents.All);
        Assert.False(
            await rig.Holds.IsSlotFreeAsync(
                BookingRig.Tenant,
                BookingRig.Relationship,
                rig.Terms.Terms!.SlotStart,
                default
            )
        );

        var link = rig.LinkRequest(first.BookingRef!.Value);
        await rig.Executor.CreatePaymentLinkAsync(link, default);
        await rig.Executor.CreatePaymentLinkAsync(link, default);
        Assert.Equal(1, rig.Payments.CreateCalls);
    }

    [Fact]
    public async Task R048_TheSameKeyWithAnotherRequestIsAnIdempotencyConflict()
    {
        var rig = new BookingRig();
        await rig.Executor.HoldBookingAsync(rig.HoldRequest(key: "shared"), default);

        var conflict = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest(BookingRig.DefaultTerms(BookingRig.Start.AddDays(3)), key: "shared"),
            default
        );

        Assert.Equal(PublicationCodes.IdempotencyConflict, conflict.Code);
    }

    [Fact]
    public async Task R048_TwoConcurrentHoldsOnOneSlotLeaveOneWinner()
    {
        var rig = new BookingRig();

        var results = await Task.WhenAll(
            Enumerable
                .Range(0, 8)
                .Select(index =>
                    Task.Run(() =>
                        rig.Executor.HoldBookingAsync(
                            rig.HoldRequest(key: $"racer-{index}"),
                            default
                        )
                    )
                )
        );

        Assert.Single(results, result => result.Succeeded);
        Assert.All(
            results.Where(result => !result.Succeeded),
            result => Assert.Equal(BookingCodes.SlotUnavailable, result.Code)
        );
    }

    [Fact]
    public async Task R049_ATimeoutOnLinkCreationEntersReconcilingAndTheProviderIsLookedUpByTheIntentReference()
    {
        var rig = new BookingRig();
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        rig.Payments.TimeoutAfterCreating = true;

        var timedOut = await rig.Executor.CreatePaymentLinkAsync(
            rig.LinkRequest(held.BookingRef!.Value),
            default
        );
        rig.Payments.TimeoutAfterCreating = false;
        await rig.Reconciler.SweepAsync(default);
        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(PublicationStates.Reconciling, timedOut.Receipt.State);
        Assert.Equal(1, rig.Payments.CreateCalls);
        Assert.Single(rig.Payments.Orders);
        var hold = await rig.Holds.GetAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            held.BookingRef!.Value,
            default
        );
        Assert.Equal("pay_1", hold!.PaymentRef);
        Assert.Equal(PaymentStatuses.LinkIssued, hold.PaymentStatus);
        Assert.Contains(
            rig.Intents.All,
            intent =>
                intent.Operation == ExecutorOperations.PaymentLinkCreate
                && intent.State == PublicationStates.Published
        );
        var notice = Assert.Single(rig.Outbound.Queued);
        Assert.Equal("link_1", notice.LinkRef);
    }

    [Fact]
    public async Task R049_ALinkTheProviderCannotFindIsNeverCreatedAgainAndTheOutcomeIsUnknownOnlyOnceTheHoldEnds()
    {
        var rig = new BookingRig();
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        rig.Payments.TimeoutAfterCreating = true;
        await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(held.BookingRef!.Value), default);
        rig.Payments.Orders.Clear();

        await rig.Reconciler.SweepAsync(default);
        Assert.Contains(rig.Intents.All, intent => intent.State == PublicationStates.Reconciling);

        rig.Clock.Advance(TimeSpan.FromHours(2));
        await rig.Reconciler.SweepAsync(default);

        Assert.Equal(1, rig.Payments.CreateCalls);
        Assert.Contains(
            rig.Intents.All,
            intent => intent.State == PublicationStates.OutcomeUnknown
        );
        Assert.Contains(
            rig.Alerts.Sent,
            alert => alert.Code == BookingAlertCodes.LinkOutcomeUnknown
        );
        var hold = await rig.Holds.GetAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            held.BookingRef!.Value,
            default
        );
        Assert.Equal(BookingStates.Expired, hold!.State);
    }

    [Theory]
    [InlineData("held", ExecutorOperations.BookingHold)]
    [InlineData("held", ExecutorOperations.BookingConfirm)]
    [InlineData("held", ExecutorOperations.BookingCancel)]
    [InlineData("held", ExecutorOperations.PaymentLinkCreate)]
    [InlineData("unknown", ExecutorOperations.BookingHold)]
    [InlineData("unknown", ExecutorOperations.PaymentLinkCreate)]
    [InlineData("stop", ExecutorOperations.BookingConfirm)]
    [InlineData("stop", ExecutorOperations.PaymentLinkCreate)]
    public async Task R057_TheKillSwitchAnEmergencyStopAndAnUnreadableSwitchBlockNewWork(
        string condition,
        string operation
    )
    {
        var rig = new BookingRig();
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        var booking = held.BookingRef!.Value;
        var before = await rig.Holds.GetAsync(
            BookingRig.Tenant,
            BookingRig.Relationship,
            booking,
            default
        );
        rig.Chain.KillSwitchHeld = condition == "held";
        rig.Chain.KillSwitchUnknown = condition == "unknown";
        rig.Chain.EmergencyStop = condition == "stop";
        var request = operation switch
        {
            ExecutorOperations.BookingHold => rig.HoldRequest(
                BookingRig.DefaultTerms(BookingRig.Start.AddDays(4)),
                key: "second"
            ),
            ExecutorOperations.BookingConfirm => rig.ConfirmRequest(booking, 1),
            ExecutorOperations.BookingCancel => rig.CancelRequest(booking),
            _ => rig.LinkRequest(booking),
        };

        var result = await rig.Executor.ExecuteAsync(request, default);

        var expected = condition switch
        {
            "held" => PublicationCodes.KillSwitch,
            "unknown" => PublicationCodes.KillSwitchUnknown,
            _ => PublicationCodes.Stopped,
        };
        Assert.Equal(expected, result.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
        Assert.Equal(
            before,
            await rig.Holds.GetAsync(BookingRig.Tenant, BookingRig.Relationship, booking, default)
        );
        Assert.True(
            await rig.Holds.IsSlotFreeAsync(
                BookingRig.Tenant,
                BookingRig.Relationship,
                BookingRig.Start.AddDays(4),
                default
            )
        );
    }

    [Fact]
    public async Task R058_TheSandboxGuardRunsAtCheckFiveBeforeAnyProviderCall()
    {
        var rig = new BookingRig();
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);

        await rig.Executor.CreatePaymentLinkAsync(rig.LinkRequest(held.BookingRef!.Value), default);

        var guard = rig.Log.FindLastIndex(entry =>
            entry == "guard:PAYMENT:PAYEE_ACCOUNT:payee_test_1"
        );
        var create = rig.Log.IndexOf("client.create");
        Assert.True(guard >= 0 && create > guard, string.Join(", ", rig.Log));
    }

    [Fact]
    public async Task R058_OnlyAllowListedPayeeAccountsInTestModeAreAccepted()
    {
        var rig = new BookingRig();
        rig.Terms.Terms = BookingRig.DefaultTerms() with { PayeeAccountRef = "payee_other" };

        var refused = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        rig.Terms.Terms = BookingRig.DefaultTerms();
        var accepted = await rig.Executor.HoldBookingAsync(rig.HoldRequest(key: "again"), default);
        rig.Guard.Throws = true;
        var unreadable = await rig.Executor.HoldBookingAsync(
            rig.HoldRequest(BookingRig.DefaultTerms(BookingRig.Start.AddDays(3)), key: "third"),
            default
        );

        Assert.Equal(PublicationCodes.SandboxOnly, refused.Code);
        Assert.True(accepted.Succeeded, accepted.Code);
        Assert.Equal(PublicationCodes.SandboxOnly, unreadable.Code);
        Assert.Equal(0, rig.Payments.ProviderCalls);
    }

    [Fact]
    public async Task R058_TheGuardCallsOnlyThePaymentFamilyAndThePayeeAccountKind()
    {
        var rig = new BookingRig();

        await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);

        Assert.All(
            rig.Log.Where(entry => entry.StartsWith("guard:")),
            entry => Assert.Equal("guard:PAYMENT:PAYEE_ACCOUNT:payee_test_1", entry)
        );
        Assert.Equal(1, rig.Guard.Checks);
    }

    [Fact]
    public void R059_TheExecutorHasNoMessageSendingPath()
    {
        var sending = new Regex(
            "send|whatsapp|email|sms|smtp|messag|social|meta",
            RegexOptions.IgnoreCase | RegexOptions.CultureInvariant
        );
        var types = new[]
        {
            typeof(BookingExecutor),
            typeof(IBookingPaymentConnection),
            typeof(PaymentWebhookReceiver),
            typeof(BookingReconciler),
            typeof(BookingSettlement),
        };

        foreach (var type in types)
        {
            Assert.DoesNotContain(
                type.GetMethods(
                    BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly
                ),
                method => sending.IsMatch(method.Name)
            );
            foreach (var constructor in type.GetConstructors())
                Assert.DoesNotContain(
                    constructor.GetParameters(),
                    parameter => sending.IsMatch(parameter.ParameterType.Name)
                );
        }

        var queue = Assert.Single(typeof(IBookingOutboundQueue).GetMethods());
        Assert.Equal("QueueAsync", queue.Name);
        Assert.Equal(typeof(BookingNotice), queue.GetParameters()[0].ParameterType);
        Assert.DoesNotContain(
            typeof(BookingNotice).GetProperties(),
            property => property.PropertyType == typeof(string) && sending.IsMatch(property.Name)
        );
    }

    [Fact]
    public async Task R059_TheConfirmationAndTheLinkAreQueuedAndDeliveredOnlyWhenTheirOwnConsentCheckPasses()
    {
        var rig = new BookingRig();
        rig.Outbound.ConsentGranted = false;
        var held = await rig.Executor.HoldBookingAsync(rig.HoldRequest(), default);
        var link = await rig.Executor.CreatePaymentLinkAsync(
            rig.LinkRequest(held.BookingRef!.Value),
            default
        );
        Assert.True(link.NoticeQueued);
        Assert.Single(rig.Outbound.Queued);
        Assert.Empty(rig.Outbound.Delivered);

        rig.Outbound.ConsentGranted = true;
        var confirmed = await rig.Executor.ConfirmBookingAsync(
            rig.ConfirmRequest(held.BookingRef!.Value, 2),
            default
        );

        Assert.True(confirmed.NoticeQueued, confirmed.Code);
        var delivered = Assert.Single(rig.Outbound.Delivered);
        Assert.Equal(BookingNoticeKinds.Confirmation, delivered.Kind);
        Assert.Equal(2, rig.Outbound.Queued.Count);
        Assert.Equal(BookingNoticeKinds.PaymentLink, rig.Outbound.Queued[0].Kind);
        Assert.Equal("link_1", rig.Outbound.Queued[0].LinkRef);
    }
}
