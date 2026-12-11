// Implements: architecture/reference/components/dma-executors-pack.md §6.11 (shared test support for WC217-R046 to WC217-R060)
// Constitutional basis: C-023, C-041, C-059, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Publication;
using Xunit;

namespace Waooaw.BusinessPlatform.Tests.Booking;

internal sealed class BookingClock(DateTimeOffset now) : TimeProvider
{
    private DateTimeOffset _now = now;

    public override DateTimeOffset GetUtcNow() => _now;

    public void Advance(TimeSpan by) => _now += by;
}

internal sealed class FakeIntents : IPublicationIntentStore
{
    private readonly object _gate = new();
    private readonly Dictionary<(Guid, string), PublicationIntent> _rows = [];

    public IReadOnlyList<PublicationIntent> All
    {
        get
        {
            lock (_gate)
                return [.. _rows.Values];
        }
    }

    public Task<(PublicationIntent Intent, bool Created)> BeginAsync(
        Guid tenantId,
        Guid relationshipId,
        string family,
        string operation,
        string idempotencyKey,
        string requestDigest,
        CancellationToken ct
    )
    {
        lock (_gate)
        {
            if (_rows.TryGetValue((tenantId, idempotencyKey), out var existing))
            {
                if (existing.RequestDigest != requestDigest)
                    throw new IdempotencyConflictException();
                return Task.FromResult((existing, false));
            }
            var now = DateTimeOffset.UtcNow;
            var created = new PublicationIntent(
                Guid.NewGuid(),
                tenantId,
                relationshipId,
                family,
                operation,
                idempotencyKey,
                requestDigest,
                PublicationStates.Requested,
                null,
                null,
                null,
                null,
                null,
                now,
                now
            );
            _rows[(tenantId, idempotencyKey)] = created;
            return Task.FromResult((created, true));
        }
    }

    public Task SaveAsync(PublicationIntent intent, CancellationToken ct)
    {
        lock (_gate)
            _rows[(intent.TenantId, intent.IdempotencyKey)] = intent;
        return Task.CompletedTask;
    }

    public Task<PublicationIntent?> FindAsync(
        Guid tenantId,
        string idempotencyKey,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult(
                _rows.TryGetValue((tenantId, idempotencyKey), out var row) ? row : null
            );
    }

    public Task<IReadOnlyList<PublicationIntent>> ListReconcilingAsync(
        string family,
        CancellationToken ct
    )
    {
        lock (_gate)
            return Task.FromResult<IReadOnlyList<PublicationIntent>>(
                _rows
                    .Values.Where(row =>
                        row.Family == family && row.State == PublicationStates.Reconciling
                    )
                    .ToList()
            );
    }
}

internal sealed class FakeGuard(List<string> log, params string[] allowed) : ISandboxGuard
{
    public int Checks { get; private set; }

    public bool Throws { get; set; }

    public Task<SandboxVerdict> CheckAsync(
        string family,
        string targetKind,
        string targetRef,
        CancellationToken ct
    )
    {
        Checks++;
        lock (log)
            log.Add($"guard:{family}:{targetKind}:{targetRef}");
        if (Throws)
            throw new InvalidOperationException("the allow-list is unreadable");
        return Task.FromResult(
            family == SandboxFamilies.Payment
            && targetKind == SandboxTargetKinds.PayeeAccount
            && allowed.Contains(targetRef)
                ? new SandboxVerdict(true, null)
                : new SandboxVerdict(false, PublicationCodes.SandboxOnly)
        );
    }
}

internal sealed class FakeReadiness(string state = PaymentAccountStates.Ready)
    : IPaymentAccountReadiness
{
    public string State { get; set; } = state;

    public Task<string> GetStateAsync(
        Guid tenantId,
        Guid relationshipId,
        string payeeAccountRef,
        string operation,
        CancellationToken ct
    ) => Task.FromResult(State);
}

/// <summary>A scripted payment provider. It counts every call, keeps one order per intent reference and has no refund member to call.</summary>
internal sealed class FakePayments(List<string> log) : IPaymentProviderClient
{
    public string Mode { get; set; } = "TEST";

    public int CreateCalls { get; private set; }

    public int ProviderCalls { get; private set; }

    public bool TimeoutAfterCreating { get; set; }

    public string? RejectWith { get; set; }

    public long? CreatedAmountOverride { get; set; }

    public bool ThrowOnLookup { get; set; }

    public Dictionary<string, PaymentLinkResult> Orders { get; } = [];

    public List<PaymentLinkRequest> Requests { get; } = [];

    public Dictionary<string, PaymentStatusResult> Statuses { get; } = [];

    public Task<PaymentLinkResult> CreatePaymentLinkAsync(
        PaymentLinkRequest request,
        CancellationToken ct
    )
    {
        ProviderCalls++;
        CreateCalls++;
        lock (log)
            log.Add("client.create");
        Requests.Add(request);
        if (RejectWith is not null)
            throw new PaymentProviderRejectedException(RejectWith);
        if (!Orders.TryGetValue(request.IntentReference, out var order))
        {
            order = new PaymentLinkResult(
                $"pay_{Orders.Count + 1}",
                $"link_{Orders.Count + 1}",
                request.ExpiresAt,
                CreatedAmountOverride ?? request.AmountMinor,
                request.Currency
            );
            Orders[request.IntentReference] = order;
        }
        if (TimeoutAfterCreating)
            throw new PaymentProviderTimeoutException();
        return Task.FromResult(order);
    }

    public Task<PaymentLinkResult?> FindPaymentLinkByIntentAsync(
        Guid tenantId,
        Guid relationshipId,
        string intentReference,
        CancellationToken ct
    )
    {
        ProviderCalls++;
        lock (log)
            log.Add("client.find");
        if (ThrowOnLookup)
            throw new InvalidOperationException("the provider is down");
        return Task.FromResult(Orders.TryGetValue(intentReference, out var order) ? order : null);
    }

    public Task<PaymentStatusResult> GetPaymentStatusAsync(
        Guid tenantId,
        Guid relationshipId,
        string paymentRef,
        CancellationToken ct
    )
    {
        ProviderCalls++;
        lock (log)
            log.Add("client.status");
        if (ThrowOnLookup)
            throw new InvalidOperationException("the provider is down");
        return Task.FromResult(
            Statuses.TryGetValue(paymentRef, out var status)
                ? status
                : new PaymentStatusResult(ProviderPaymentStatuses.Pending, null, null, null)
        );
    }
}

internal sealed class FakeTerms : IApprovedBookingTermsReader
{
    public ApprovedBookingTerms? Terms { get; set; }

    public Task<ApprovedBookingTerms?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    ) => Task.FromResult(Terms);
}

/// <summary>Stands in for E5 or E2: a notice is delivered only when consent holds, and otherwise it is held back by that executor's own check.</summary>
internal sealed class FakeOutbound : IBookingOutboundQueue
{
    public bool ConsentGranted { get; set; } = true;

    public List<BookingNotice> Queued { get; } = [];

    public List<BookingNotice> Delivered { get; } = [];

    public Task<bool> QueueAsync(BookingNotice notice, CancellationToken ct)
    {
        Queued.Add(notice);
        if (ConsentGranted)
            Delivered.Add(notice);
        return Task.FromResult(true);
    }
}

internal sealed class FakeAlerts : IBookingOwnerAlerts
{
    public List<BookingAlert> Sent { get; } = [];

    public Task AlertAsync(BookingAlert alert, CancellationToken ct)
    {
        Sent.Add(alert);
        return Task.CompletedTask;
    }
}

/// <summary>The pre-flight as the publish pipeline runs it, in its order: the engine decision, then the family's checks 4 and 5, then the stop reads and idempotency.</summary>
internal sealed class FakeChain(
    IFamilyPreflight family,
    IPublicationIntentStore intents,
    List<string> log
) : IClearingPreflight
{
    public bool DecisionPresent { get; set; } = true;

    public bool KillSwitchHeld { get; set; }

    public bool KillSwitchUnknown { get; set; }

    public bool EmergencyStop { get; set; }

    public int Runs { get; private set; }

    public async Task<PreflightResult> RunAsync(ExecutorRequest request, CancellationToken ct) =>
        (await RunWithClearanceAsync(request, ct)).Result;

    public async Task<PreflightOutcome> RunWithClearanceAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        Runs++;
        if (!DecisionPresent)
            return new PreflightOutcome(PreflightResult.Refuse(PublicationCodes.NotApproved), null);
        var connection = await family.CheckConnectionAsync(request, ct);
        if (!connection.Passed)
            return new PreflightOutcome(connection, null);
        var target = await family.CheckTargetAsync(request, ct);
        if (!target.Passed)
            return new PreflightOutcome(target, null);
        if (KillSwitchUnknown)
            throw new InvalidOperationException("the kill switch cannot be read");
        if (KillSwitchHeld)
            return new PreflightOutcome(PreflightResult.Refuse(PublicationCodes.KillSwitch), null);
        if (EmergencyStop)
            return new PreflightOutcome(PreflightResult.Refuse(PublicationCodes.Stopped), null);
        var held = await intents.FindAsync(request.TenantId, request.IdempotencyKey, ct);
        if (held is not null && held.RequestDigest != request.CanonicalRequestDigest)
            return new PreflightOutcome(
                PreflightResult.Refuse(PublicationCodes.IdempotencyConflict),
                null
            );
        lock (log)
            log.Add("preflight.passed");
        return new PreflightOutcome(
            PreflightResult.Pass,
            new ExecutorClearance(Guid.NewGuid(), request.Operation)
        );
    }
}

internal sealed class CollectingLogger<T> : Microsoft.Extensions.Logging.ILogger<T>
{
    public List<string> Messages { get; } = [];

    public IDisposable? BeginScope<TState>(TState state)
        where TState : notnull => null;

    public bool IsEnabled(Microsoft.Extensions.Logging.LogLevel logLevel) => true;

    public void Log<TState>(
        Microsoft.Extensions.Logging.LogLevel logLevel,
        Microsoft.Extensions.Logging.EventId eventId,
        TState state,
        Exception? exception,
        Func<TState, Exception?, string> formatter
    ) => Messages.Add(formatter(state, exception));
}

/// <summary>One wired executor, receiver and reconciler over fakes. Nothing here reaches a network or a real provider.</summary>
internal sealed class BookingRig
{
    public static readonly Guid Tenant = Guid.Parse("11111111-1111-1111-1111-111111111111");
    public static readonly Guid OtherTenant = Guid.Parse("22222222-2222-2222-2222-222222222222");
    public static readonly Guid Relationship = Guid.Parse("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
    public static readonly Guid OtherRelationship = Guid.Parse(
        "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
    );
    public static readonly Guid Item = Guid.Parse("cccccccc-cccc-cccc-cccc-cccccccccccc");
    public static readonly DateTimeOffset Start = new(2026, 12, 11, 8, 0, 0, TimeSpan.Zero);
    public const string Payee = "payee_test_1";
    public const string Digest = "artifact-digest-1";
    public const string Currency = "XTS";
    public const long Amount = 1234;

    public List<string> Log { get; } = [];

    public BookingClock Clock { get; } = new(Start);

    public FakeIntents Intents { get; } = new();

    public FakeGuard Guard { get; }

    public FakePayments Payments { get; }

    public FakeReadiness Readiness { get; } = new();

    public FakeTerms Terms { get; } = new();

    public FakeOutbound Outbound { get; } = new();

    public FakeAlerts Alerts { get; } = new();

    public IBookingHoldStore Holds { get; }

    public BookingOptions Options { get; }

    public PaymentFamilyPreflight Family { get; }

    public FakeChain Chain { get; }

    public CollectingLogger<BookingExecutor> ExecutorLog { get; } = new();

    public BookingExecutor Executor { get; }

    public BookingSettlement Settlement { get; }

    public BookingReconciler Reconciler { get; }

    public BookingRig(
        IBookingHoldStore? holds = null,
        string environment = "demo",
        string mode = "TEST",
        bool enabled = true
    )
    {
        Guard = new FakeGuard(Log, Payee);
        Payments = new FakePayments(Log) { Mode = mode };
        Holds = holds ?? new InMemoryBookingHoldStore();
        Options = new BookingOptions(enabled, environment, mode, TimeSpan.FromSeconds(60));
        Family = new PaymentFamilyPreflight(Guard, Readiness, Payments, Holds, Options);
        Chain = new FakeChain(Family, Intents, Log);
        Terms.Terms = DefaultTerms();
        Executor = new BookingExecutor(
            Chain,
            Intents,
            Holds,
            Payments,
            Terms,
            Outbound,
            Alerts,
            Options,
            Clock,
            ExecutorLog
        );
        Settlement = new BookingSettlement(Holds, Alerts, Clock);
        Reconciler = new BookingReconciler(
            Intents,
            Holds,
            Payments,
            Settlement,
            Outbound,
            Alerts,
            Options,
            Clock
        );
    }

    public static ApprovedBookingTerms DefaultTerms(
        DateTimeOffset? slot = null,
        string service = "svc_cut"
    )
    {
        var start = slot ?? Start.AddDays(2);
        var price = new ApprovedPrice("price_std", Amount, Currency);
        return new ApprovedBookingTerms(
            "contact_1",
            "lead_1",
            service,
            start,
            start.AddHours(1),
            price,
            Payee,
            Start.AddHours(1),
            Digest,
            [price, new ApprovedPrice("price_long", Amount * 2, Currency)]
        );
    }

    public ExecutorRequest Request(
        string operation,
        object rendering,
        string? key = null,
        string payee = Payee,
        string digest = Digest
    )
    {
        var element = JsonSerializer.SerializeToElement(rendering);
        return new ExecutorRequest(
            Tenant,
            Relationship,
            Guid.NewGuid(),
            Item,
            1,
            SandboxFamilies.Payment,
            operation,
            SandboxTargetKinds.PayeeAccount,
            payee,
            digest,
            key ?? $"key-{operation}",
            Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(element.GetRawText()))),
            Clock.GetUtcNow().AddMinutes(5),
            element
        );
    }

    public ExecutorRequest HoldRequest(
        ApprovedBookingTerms? terms = null,
        string? key = null,
        Action<Dictionary<string, object?>>? change = null
    )
    {
        var approved = terms ?? Terms.Terms!;
        var body = new Dictionary<string, object?>
        {
            ["contactRef"] = approved.ContactRef,
            ["leadCaseRef"] = approved.LeadCaseRef,
            ["service"] = approved.Service,
            ["slotStart"] = approved.SlotStart.ToString("O"),
            ["slotEnd"] = approved.SlotEnd.ToString("O"),
            ["priceRef"] = approved.Price.PriceRef,
            ["amountMinor"] = approved.Price.AmountMinor,
            ["currency"] = approved.Price.Currency,
            ["payeeAccountRef"] = approved.PayeeAccountRef,
            ["holdExpiresAt"] = approved.HoldExpiresAt.ToString("O"),
        };
        change?.Invoke(body);
        return Request(
            ExecutorOperations.BookingHold,
            body,
            key ?? "key-hold",
            approved.PayeeAccountRef
        );
    }

    public ExecutorRequest LinkRequest(
        Guid booking,
        string? key = null,
        Action<Dictionary<string, object?>>? change = null
    )
    {
        var approved = Terms.Terms!;
        var body = new Dictionary<string, object?>
        {
            ["bookingRef"] = booking.ToString("D"),
            ["priceRef"] = approved.Price.PriceRef,
            ["amountMinor"] = approved.Price.AmountMinor,
            ["currency"] = approved.Price.Currency,
            ["payeeAccountRef"] = approved.PayeeAccountRef,
        };
        change?.Invoke(body);
        return Request(
            ExecutorOperations.PaymentLinkCreate,
            body,
            key ?? "key-link",
            approved.PayeeAccountRef
        );
    }

    public ExecutorRequest ConfirmRequest(Guid booking, int version, string? key = null) =>
        Request(
            ExecutorOperations.BookingConfirm,
            new { bookingRef = booking.ToString("D"), version },
            key ?? "key-confirm"
        );

    public ExecutorRequest CancelRequest(Guid booking, string? key = null) =>
        Request(
            ExecutorOperations.BookingCancel,
            new { bookingRef = booking.ToString("D"), reason = "owner_cancelled" },
            key ?? "key-cancel"
        );

    /// <summary>Holds the default slot and issues its payment link, so a webhook has a payment to land on.</summary>
    public async Task<BookingHold> HeldWithLinkAsync()
    {
        var held = await Executor.HoldBookingAsync(HoldRequest(), default);
        Assert.True(held.Succeeded, held.Code);
        var link = await Executor.CreatePaymentLinkAsync(
            LinkRequest(held.BookingRef!.Value),
            default
        );
        Assert.True(link.Succeeded, link.Code);
        return (await Holds.GetAsync(Tenant, Relationship, held.BookingRef!.Value, default))!;
    }

    public PaymentWebhookReceiver Receiver(
        IPaymentWebhookVerifier? verifier = null,
        IPaymentEventParser? parser = null
    ) =>
        new(
            verifier ?? new AcceptingVerifier(),
            parser ?? new NeutralPaymentEventParser(),
            Holds,
            Intents,
            Settlement,
            Options,
            Clock
        );

    public static byte[] Event(
        string id,
        string type,
        string paymentRef,
        long? amount = Amount,
        string? currency = Currency,
        DateTimeOffset? at = null
    ) =>
        JsonSerializer.SerializeToUtf8Bytes(
            new
            {
                id,
                type,
                paymentRef,
                amountMinor = amount,
                currency,
                occurredAt = (at ?? Start.AddMinutes(10)).ToString("O"),
            }
        );
}

internal sealed class AcceptingVerifier : IPaymentWebhookVerifier
{
    public bool Verify(byte[] rawBody, string? signature) => signature == "valid";
}

internal sealed class SpyParser : IPaymentEventParser
{
    private readonly NeutralPaymentEventParser _inner = new();

    public int Parses { get; private set; }

    public PaymentEvent? TryParse(byte[] rawBody)
    {
        Parses++;
        return _inner.TryParse(rawBody);
    }
}
