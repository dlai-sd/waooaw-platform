// Implements: architecture/reference/components/dma-executors-pack.md §6 (WC-218 package I: the real approved terms, payment-account readiness, outbound queue and owner alerts of the booking and payment executor)
// Constitutional basis: C-001, C-023, C-041, C-048, C-049, C-059, C-062, C-063

using System.Text.Json;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging.Abstractions;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Alerts;
using Waooaw.BusinessPlatform.Services.Booking;
using Waooaw.BusinessPlatform.Services.Connections;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Services.RealWork;
using Xunit;
using PolicyVerdict = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests;

public sealed class Wc218IBookingTests
{
    private static readonly Guid Tenant = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly Guid Relationship = Guid.Parse("22222222-2222-4222-8222-222222222222");
    private static readonly Guid Item = Guid.Parse("44444444-4444-4444-8444-444444444444");
    private static readonly Guid Booking = Guid.Parse("55555555-5555-4555-8555-555555555555");
    private static readonly DateTimeOffset Start = new(2026, 12, 11, 9, 0, 0, TimeSpan.Zero);
    private static readonly string Digest = new('a', 64);

    private sealed class Clock : TimeProvider
    {
        public DateTimeOffset Now { get; set; } = Start;

        public override DateTimeOffset GetUtcNow() => Now;
    }

    // ───────────────────────── the approved terms ─────────────────────────

    private sealed class TermsRig
    {
        public InMemoryRealWorkLedger Ledger { get; } = new();
        public InMemoryApprovedArtifactLinkStore Links { get; } = new();
        public InMemoryApprovedOfferStore Offers { get; } = new();
        public RealWorkArtifactService Artifacts { get; }
        public ApprovedOfferBookingTermsReader Reader { get; }

        public TermsRig()
        {
            Artifacts = new RealWorkArtifactService(Ledger, new Clock());
            Reader = new ApprovedOfferBookingTermsReader(
                new ApprovedArtifactLinks(Links),
                Artifacts,
                Offers
            );
        }

        public async Task<ArtifactView> ApproveAsync(
            object content,
            string kind = "BOOKING_REQUEST",
            bool lockIt = true
        )
        {
            var artifact = Artifacts.Propose(
                Tenant,
                Relationship,
                new ArtifactProposal(kind, JsonSerializer.SerializeToElement(content), "A booking")
            );
            if (lockIt)
                Artifacts.Lock(
                    Tenant,
                    Relationship,
                    artifact.ArtifactId,
                    artifact.Digest,
                    Guid.NewGuid()
                );
            await Links.RecordAsync(
                new ApprovedArtifactLinkRow(
                    Tenant,
                    Relationship,
                    Item,
                    1,
                    artifact.ArtifactId,
                    artifact.Digest,
                    kind,
                    Guid.NewGuid(),
                    Guid.NewGuid(),
                    Start
                ),
                default
            );
            return artifact;
        }

        public Task OfferAsync(Guid offerItem, int version, object terms) =>
            Offers.RecordAsync(
                new ApprovedOffer(
                    Tenant,
                    Relationship,
                    Guid.NewGuid(),
                    offerItem,
                    version,
                    Digest,
                    JsonSerializer.SerializeToElement(terms),
                    Guid.NewGuid(),
                    Guid.NewGuid(),
                    Start.AddMinutes(version)
                ),
                default
            );
    }

    private static Dictionary<string, object?> BookingContent() =>
        new()
        {
            ["contactRef"] = "contact_1",
            ["leadCaseRef"] = "lead_1",
            ["service"] = "svc_cut",
            ["slotStart"] = Start.AddDays(2).ToString("O"),
            ["slotEnd"] = Start.AddDays(2).AddHours(1).ToString("O"),
            ["priceRef"] = "price_cut",
            ["amountMinor"] = 50000,
            ["currency"] = "INR",
            ["payeeAccountRef"] = "acct_1",
            ["holdExpiresAt"] = Start.AddDays(1).ToString("O"),
        };

    private static object Prices(params (string Ref, long Amount, string Currency)[] prices) =>
        new
        {
            prices = prices.Select(p => new
            {
                priceRef = p.Ref,
                amountMinor = p.Amount,
                currency = p.Currency,
            }),
        };

    [Fact]
    public async Task TheTermsAreTheApprovedArtifactAndTheLatestApprovedPriceListOfTheOwner()
    {
        var rig = new TermsRig();
        var artifact = await rig.ApproveAsync(BookingContent());
        var offerItem = Guid.NewGuid();
        await rig.OfferAsync(offerItem, 1, Prices(("price_old", 40000, "INR")));
        await rig.OfferAsync(
            offerItem,
            2,
            Prices(("price_cut", 50000, "INR"), ("price_dye", 90000, "INR"))
        );
        await rig.OfferAsync(
            Guid.NewGuid(),
            1,
            new
            {
                prices = new object[]
                {
                    new { priceRef = "x" },
                    "text",
                    new
                    {
                        priceRef = "y",
                        amountMinor = "5",
                        currency = "INR",
                    },
                },
            }
        );
        await rig.OfferAsync(Guid.NewGuid(), 1, new { text = "no list" });

        var terms = await rig.Reader.ReadAsync(Tenant, Relationship, Item, 1, default);

        Assert.NotNull(terms);
        Assert.Equal(artifact.Digest, terms.ArtifactDigest);
        Assert.Equal(
            ("contact_1", "lead_1", "svc_cut", "acct_1"),
            (terms.ContactRef, terms.LeadCaseRef, terms.Service, terms.PayeeAccountRef)
        );
        Assert.Equal(new ApprovedPrice("price_cut", 50000, "INR"), terms.Price);
        Assert.Equal(Start.AddDays(2), terms.SlotStart);
        Assert.Equal(
            ["price_cut", "price_dye"],
            terms.OwnerPriceList.Select(p => p.PriceRef).Order()
        );
    }

    [Fact]
    public async Task NoApprovedBookingMeansNoTerms()
    {
        var unlocked = new TermsRig();
        await unlocked.ApproveAsync(BookingContent(), lockIt: false);
        var otherKind = new TermsRig();
        await otherKind.ApproveAsync(BookingContent(), kind: "CONTENT");
        var missingField = new TermsRig();
        var incomplete = BookingContent();
        incomplete.Remove("payeeAccountRef");
        await missingField.ApproveAsync(incomplete);
        var textOnly = new TermsRig();
        await textOnly.ApproveAsync(new { text = "Book me" });

        Assert.Null(await new TermsRig().Reader.ReadAsync(Tenant, Relationship, Item, 1, default));
        foreach (var rig in new[] { unlocked, otherKind, missingField, textOnly })
            Assert.Null(await rig.Reader.ReadAsync(Tenant, Relationship, Item, 1, default));
        Assert.Null(await unlocked.Reader.ReadAsync(Tenant, Relationship, Item, 2, default));
        Assert.Null(await unlocked.Reader.ReadAsync(Tenant, Guid.NewGuid(), Item, 1, default));
    }

    [Fact]
    public async Task AnApprovedBookingWithNoPriceListHasAnEmptyListSoThePriceIsRefusedNotGuessed()
    {
        var rig = new TermsRig();
        await rig.ApproveAsync(BookingContent());

        var terms = await rig.Reader.ReadAsync(Tenant, Relationship, Item, 1, default);

        Assert.NotNull(terms);
        Assert.Empty(terms.OwnerPriceList);
    }

    // ───────────────────────── the payment account ─────────────────────────

    private sealed class Connections(Func<IReadOnlyList<ConnectionFacts>> facts)
        : ICustomerConnectionInterface
    {
        public Task<IReadOnlyList<ConnectionFacts>> ListAsync(
            Guid tenantId,
            CancellationToken ct
        ) => Task.FromResult(facts());

        public Task<ConnectedPost> PublishAsync(
            Guid tenantId,
            Guid actorId,
            Guid connectionId,
            string message,
            string approvalNote,
            CancellationToken ct
        ) => throw new NotSupportedException();
    }

    private static ConnectionFacts Account(
        string status = "CONNECTED",
        string health = ConnectionHealth.Ok,
        string connector = ConnectedPaymentAccountReadiness.Connector,
        string accountId = "acct_1",
        params string[] scopes
    ) => new(Guid.NewGuid(), connector, status, accountId, "Shop", scopes, health);

    private static ConnectedPaymentAccountReadiness Readiness(
        Func<IReadOnlyList<ConnectionFacts>> facts,
        string? scope = "links.create"
    ) =>
        new(
            new Connections(facts),
            new ConfigurationBuilder()
                .AddInMemoryCollection(
                    new Dictionary<string, string?>
                    {
                        [ConnectedPaymentAccountReadiness.PaymentLinkScopeKey] = scope,
                    }
                )
                .Build()
        );

    private static Task<string> StateAsync(
        ConnectedPaymentAccountReadiness readiness,
        string operation = ExecutorOperations.PaymentLinkCreate,
        string payee = "acct_1"
    ) => readiness.GetStateAsync(Tenant, Relationship, payee, operation, default);

    [Fact]
    public async Task ThePaymentAccountIsReadyOnlyWhenConnectedHealthyAndHoldingTheScope()
    {
        Assert.Equal(
            PaymentAccountStates.Ready,
            await StateAsync(Readiness(() => [Account(scopes: "links.create")]))
        );
        Assert.Equal(
            PaymentAccountStates.Ready,
            await StateAsync(Readiness(() => [Account()]), ExecutorOperations.BookingHold)
        );
        Assert.Equal(
            PaymentAccountStates.ScopeMissing,
            await StateAsync(Readiness(() => [Account(scopes: "other")]))
        );
        Assert.Equal(
            PaymentAccountStates.ScopeMissing,
            await StateAsync(Readiness(() => [Account(scopes: "links.create")], scope: null))
        );
    }

    [Fact]
    public async Task AMissingOrUnhealthyOrAnotherAccountIsNeverReady()
    {
        Assert.Equal(PaymentAccountStates.NeedsConnection, await StateAsync(Readiness(() => [])));
        Assert.Equal(
            PaymentAccountStates.NeedsConnection,
            await StateAsync(Readiness(() => [Account(connector: "META_FACEBOOK")]))
        );
        Assert.Equal(
            PaymentAccountStates.NeedsConnection,
            await StateAsync(Readiness(() => [Account(accountId: "acct_2")]))
        );
        Assert.Equal(
            PaymentAccountStates.NeedsConnection,
            await StateAsync(Readiness(() => [Account(status: "REVOKED")]))
        );
        Assert.Equal(
            PaymentAccountStates.NeedsRepair,
            await StateAsync(Readiness(() => [Account(status: "NEEDS_REPAIR")]))
        );
        Assert.Equal(
            PaymentAccountStates.NeedsRepair,
            await StateAsync(
                Readiness(() =>
                    [Account(health: ConnectionHealth.Degraded, scopes: "links.create")]
                )
            )
        );
        Assert.Equal(
            PaymentAccountStates.NeedsConnection,
            await StateAsync(Readiness(() => throw new InvalidOperationException("down")))
        );
    }

    // ───────────────────────── the owner alerts ─────────────────────────

    private sealed class Declared : IOwnerAlertDeclarer
    {
        public List<(string Signal, string Period, string? Subject)> Calls { get; } = [];

        public Task DeclareAsync(
            Guid tenantId,
            Guid relationshipId,
            string signal,
            string period,
            string? subjectId,
            string? title,
            CancellationToken ct
        )
        {
            Calls.Add((signal, period, subjectId));
            return Task.CompletedTask;
        }
    }

    [Fact]
    public async Task ABookingThatNeedsTheOwnerIsDeclaredOncePerRuleAndBookingWithNoPaymentDetail()
    {
        var declared = new Declared();

        await new DeclaredBookingOwnerAlerts(declared).AlertAsync(
            new BookingAlert(
                Tenant,
                Relationship,
                BookingAlertCodes.CancelledWithCapturedPayment,
                Booking
            ),
            default
        );

        var call = Assert.Single(declared.Calls);
        Assert.Equal(AlertSignals.ExecutionSlipped, call.Signal);
        Assert.Equal($"{BookingAlertCodes.CancelledWithCapturedPayment}:{Booking:N}", call.Period);
        Assert.Equal(Booking.ToString("D"), call.Subject);
        Assert.InRange(call.Period.Length, 1, 64);
    }

    // ───────────────────────── the outbound queue ─────────────────────────

    private sealed class Policy(PolicyVerdict verdict = PolicyVerdict.Allow, bool enabled = true)
        : IPolicyCheckService
    {
        public bool Enabled { get; } = enabled;
        public bool Throws { get; set; }
        public List<PolicyCheckRequest> Rechecks { get; } = [];

        public Task<PolicyCheckResult> CheckAsync(
            PolicyCheckRequest request,
            CancellationToken ct
        ) => throw new NotSupportedException();

        public Task<PolicyCheckResult> RecheckAsync(
            PolicyCheckRequest request,
            CancellationToken ct
        )
        {
            Rechecks.Add(request);
            return Throws
                ? throw new PolicyArtifactNotFoundException()
                : Task.FromResult(
                    new PolicyCheckResult(
                        verdict,
                        "v1",
                        request.ArtifactDigest,
                        [],
                        [],
                        [],
                        null,
                        "id"
                    )
                );
        }
    }

    private sealed class FailingStore : IBookingNoticeStore
    {
        public bool FailRelease { get; set; }

        public Task<bool> AddAsync(QueuedBookingNotice notice, CancellationToken ct) =>
            throw new InvalidOperationException("down");

        public Task<QueuedBookingNotice?> GetAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid noticeId,
            CancellationToken ct
        ) =>
            Task.FromResult<QueuedBookingNotice?>(
                new QueuedBookingNotice(
                    noticeId,
                    tenantId,
                    relationshipId,
                    BookingNoticeKinds.Confirmation,
                    "c",
                    Booking,
                    null,
                    null,
                    Digest,
                    BookingNoticeStates.Pending,
                    Start,
                    null
                )
            );

        public Task<IReadOnlyList<QueuedBookingNotice>> ListPendingAsync(
            Guid tenantId,
            Guid relationshipId,
            CancellationToken ct
        ) => Task.FromResult<IReadOnlyList<QueuedBookingNotice>>([]);

        public Task<bool> TryReleaseAsync(
            Guid tenantId,
            Guid relationshipId,
            Guid noticeId,
            DateTimeOffset releasedAt,
            CancellationToken ct
        ) => FailRelease ? throw new InvalidOperationException("down") : Task.FromResult(false);
    }

    private static BookingOptions Options(bool enabled = true) =>
        new(enabled, "test", "TEST", TimeSpan.FromSeconds(60));

    private static DurableBookingOutboundQueue Queue(
        IBookingNoticeStore? store = null,
        Policy? policy = null,
        bool enabled = true,
        Clock? clock = null
    ) =>
        new(
            store ?? new InMemoryBookingNoticeStore(),
            policy ?? new Policy(),
            Options(enabled),
            clock ?? new Clock(),
            NullLogger<DurableBookingOutboundQueue>.Instance
        );

    private static BookingNotice Confirmation(string? digest = null, Guid? booking = null) =>
        new(
            Tenant,
            Relationship,
            BookingNoticeKinds.Confirmation,
            "contact_1",
            booking ?? Booking,
            null,
            null,
            digest ?? Digest
        );

    private static BookingNotice Link(Guid? booking = null, DateTimeOffset? expires = null) =>
        new(
            Tenant,
            Relationship,
            BookingNoticeKinds.PaymentLink,
            "contact_1",
            booking ?? Booking,
            "link_1",
            expires ?? Start.AddDays(1),
            Digest
        );

    [Fact]
    public async Task ANoticeIsQueuedOnceForABookingAndKindAndStoresNoTextOrAmount()
    {
        var queue = Queue();

        Assert.True(await queue.QueueAsync(Confirmation(), default));
        Assert.True(await queue.QueueAsync(Confirmation(), default));
        Assert.True(await queue.QueueAsync(Link(), default));

        var pending = await queue.ListPendingAsync(Tenant, Relationship, default);
        Assert.Equal(2, pending.Count);
        Assert.Equal(
            [BookingNoticeKinds.Confirmation, BookingNoticeKinds.PaymentLink],
            pending.Select(n => n.Kind).Order()
        );
        Assert.All(pending, notice => Assert.Equal(BookingNoticeStates.Pending, notice.State));
        Assert.Empty(await queue.ListPendingAsync(Tenant, Guid.NewGuid(), default));
    }

    [Fact]
    public async Task TheQueueIsClosedWhileTheExecutorIsOffAndForAnythingItCannotStore()
    {
        Assert.False(await Queue(enabled: false).QueueAsync(Confirmation(), default));
        Assert.Empty(await Queue(enabled: false).ListPendingAsync(Tenant, Relationship, default));
        var queue = Queue();
        foreach (
            var invalid in new[]
            {
                Confirmation() with
                {
                    Kind = "OTHER",
                },
                Confirmation() with
                {
                    ContactRef = " ",
                },
                Confirmation() with
                {
                    ContactRef = new string('c', 129),
                },
                Confirmation() with
                {
                    BookingRef = Guid.Empty,
                },
                Confirmation() with
                {
                    TenantId = Guid.Empty,
                },
                Confirmation() with
                {
                    RelationshipId = Guid.Empty,
                },
                Link() with
                {
                    LinkRef = null,
                },
                Link() with
                {
                    LinkRef = new string('l', 501),
                },
            }
        )
            Assert.False(await queue.QueueAsync(invalid, default));
        Assert.False(await Queue(store: new FailingStore()).QueueAsync(Confirmation(), default));
        Assert.Empty(await queue.ListPendingAsync(Tenant, Relationship, default));
    }

    [Fact]
    public async Task ANoticeIsReleasedOnceAfterThePolicyRecheckAllowsItForTheContactAndChannel()
    {
        var policy = new Policy();
        var queue = Queue(policy: policy);
        await queue.QueueAsync(Confirmation(), default);
        var notice = Assert.Single(await queue.ListPendingAsync(Tenant, Relationship, default));

        var released = await queue.ReleaseAsync(
            Tenant,
            Relationship,
            notice.NoticeId,
            "whatsapp",
            "en",
            default
        );
        var again = await queue.ReleaseAsync(
            Tenant,
            Relationship,
            notice.NoticeId,
            "whatsapp",
            "en",
            default
        );

        Assert.True(released.Released);
        Assert.Equal(BookingNoticeStates.Released, released.Notice!.State);
        Assert.Equal(PolicyVerdict.Allow.ToString(), released.Verdict);
        var request = Assert.Single(policy.Rechecks);
        Assert.Equal(
            ("whatsapp", "contact_1", "reply", Digest),
            (request.Channel, request.ContactId, request.Purpose, request.ArtifactDigest)
        );
        Assert.False(again.Released);
        Assert.Equal(BookingNoticeCodes.NotPending, again.Code);
        Assert.Empty(await queue.ListPendingAsync(Tenant, Relationship, default));
    }

    [Theory]
    [InlineData(PolicyVerdict.AllowWithChanges)]
    [InlineData(PolicyVerdict.HoldForOwner)]
    [InlineData(PolicyVerdict.Block)]
    public async Task AnythingButAnAllowKeepsTheNoticeInTheQueue(PolicyVerdict verdict)
    {
        var queue = Queue(policy: new Policy(verdict));
        await queue.QueueAsync(Confirmation(), default);
        var notice = Assert.Single(await queue.ListPendingAsync(Tenant, Relationship, default));

        var result = await queue.ReleaseAsync(
            Tenant,
            Relationship,
            notice.NoticeId,
            "whatsapp",
            "en",
            default
        );

        Assert.False(result.Released);
        Assert.Equal(BookingNoticeCodes.PolicyNotAllowed, result.Code);
        Assert.Equal(verdict.ToString(), result.Verdict);
        Assert.Single(await queue.ListPendingAsync(Tenant, Relationship, default));
    }

    [Fact]
    public async Task WhatCannotBeRecheckedIsNeverReleased()
    {
        var thrown = new Policy { Throws = true };
        var noDigest = Queue();
        await noDigest.QueueAsync(Confirmation(digest: "not-a-digest"), default);
        var cases = new (DurableBookingOutboundQueue Queue, string Channel, string Language)[]
        {
            (Queue(policy: new Policy(enabled: false)), "whatsapp", "en"),
            (Queue(policy: thrown), "whatsapp", "en"),
            (noDigest, "whatsapp", "en"),
            (Queue(), " ", "en"),
            (Queue(), "whatsapp", ""),
        };

        foreach (var (queue, channel, language) in cases)
        {
            await queue.QueueAsync(Confirmation(), default);
            var pending = await queue.ListPendingAsync(Tenant, Relationship, default);
            var notice = pending.Count > 0 ? pending[0] : null;
            if (notice is null)
                continue;
            var result = await queue.ReleaseAsync(
                Tenant,
                Relationship,
                notice.NoticeId,
                channel,
                language,
                default
            );
            Assert.False(result.Released);
            Assert.Equal(BookingNoticeCodes.PolicyUnavailable, result.Code);
        }
        Assert.Single(await noDigest.ListPendingAsync(Tenant, Relationship, default));
    }

    [Fact]
    public async Task AnExpiredLinkAnUnknownNoticeAndAClosedQueueAreNeverReleased()
    {
        var clock = new Clock();
        var queue = Queue(clock: clock);
        await queue.QueueAsync(Link(expires: Start.AddHours(1)), default);
        var notice = Assert.Single(await queue.ListPendingAsync(Tenant, Relationship, default));
        clock.Now = Start.AddHours(2);

        var expired = await queue.ReleaseAsync(
            Tenant,
            Relationship,
            notice.NoticeId,
            "whatsapp",
            "en",
            default
        );
        var unknown = await queue.ReleaseAsync(
            Tenant,
            Relationship,
            Guid.NewGuid(),
            "whatsapp",
            "en",
            default
        );
        var closed = await Queue(enabled: false)
            .ReleaseAsync(Tenant, Relationship, notice.NoticeId, "whatsapp", "en", default);

        Assert.Equal(BookingNoticeCodes.Expired, expired.Code);
        Assert.Equal(BookingNoticeCodes.NotFound, unknown.Code);
        Assert.Equal(BookingNoticeCodes.NotFound, closed.Code);
        Assert.False(expired.Released || unknown.Released || closed.Released);
    }

    [Fact]
    public async Task AReleaseThatLosesTheRaceOrWhoseStoreFailsIsNotAReleaseAndTheNoticeOfAnotherRelationshipIsNotFound()
    {
        var lost = Queue(store: new FailingStore());
        var failed = Queue(store: new FailingStore { FailRelease = true });
        var id = Guid.NewGuid();

        var raced = await lost.ReleaseAsync(Tenant, Relationship, id, "whatsapp", "en", default);
        var broken = await failed.ReleaseAsync(Tenant, Relationship, id, "whatsapp", "en", default);
        var store = new InMemoryBookingNoticeStore();
        var queue = Queue(store);
        await queue.QueueAsync(Confirmation(), default);
        var notice = Assert.Single(await queue.ListPendingAsync(Tenant, Relationship, default));
        var otherRelationship = await queue.ReleaseAsync(
            Tenant,
            Guid.NewGuid(),
            notice.NoticeId,
            "whatsapp",
            "en",
            default
        );

        Assert.Equal(BookingNoticeCodes.NotPending, raced.Code);
        Assert.Equal(BookingNoticeCodes.PolicyUnavailable, broken.Code);
        Assert.Equal(BookingNoticeCodes.NotFound, otherRelationship.Code);
        Assert.False(
            await store.TryReleaseAsync(Tenant, Guid.NewGuid(), notice.NoticeId, Start, default)
        );
    }

    // ───────────────────────── a payment never confirms ─────────────────────────

    [Fact]
    public void NoRealHelperOfThisPackageCanConfirmABookingOrSendAMessage()
    {
        var helpers = new[]
        {
            typeof(DurableBookingOutboundQueue),
            typeof(IBookingNoticeRelease),
            typeof(IBookingNoticeStore),
            typeof(ApprovedOfferBookingTermsReader),
            typeof(ConnectedPaymentAccountReadiness),
            typeof(DeclaredBookingOwnerAlerts),
        };
        var members = helpers.SelectMany(type =>
            type.GetMethods().Select(method => method.Name.ToUpperInvariant())
        );
        Assert.DoesNotContain(
            members,
            name => name.Contains("CONFIRMBOOKING") || name.Contains("SEND") || name.Contains("PAY")
        );
    }

    // ───────────────────────── the registration ─────────────────────────

    [Fact]
    public void TheRegistrationReplacesTheFailClosedDefaultsWhicheverOrderItRunsIn()
    {
        var configuration = new ConfigurationBuilder().Build();
        var services = new ServiceCollection();
        services.AddLogging();
        services.AddSingleton<IRealWorkLedger>(new InMemoryRealWorkLedger());
        services.AddSingleton<RealWorkArtifactService>();
        services.AddSingleton<ICustomerConnectionInterface>(new Connections(() => []));
        services.AddSingleton<IBookingNoticeStore>(new InMemoryBookingNoticeStore());
        services.AddSingleton<IApprovedArtifactLinks>(
            new ApprovedArtifactLinks(new InMemoryApprovedArtifactLinkStore())
        );
        services.AddSingleton<IApprovedOfferStore>(new InMemoryApprovedOfferStore());
        services.AddSingleton(TimeProvider.System);
        services.AddWc218Booking(configuration);
        services.AddWc217Booking(configuration);
        services.AddWc218Booking(configuration);
        using var provider = services.BuildServiceProvider();

        Assert.IsType<ApprovedOfferBookingTermsReader>(
            provider.GetRequiredService<IApprovedBookingTermsReader>()
        );
        Assert.IsType<ConnectedPaymentAccountReadiness>(
            provider.GetRequiredService<IPaymentAccountReadiness>()
        );
        Assert.IsType<DeclaredBookingOwnerAlerts>(
            provider.GetRequiredService<IBookingOwnerAlerts>()
        );
        var queue = Assert.IsType<DurableBookingOutboundQueue>(
            provider.GetRequiredService<IBookingOutboundQueue>()
        );
        Assert.Same(queue, provider.GetRequiredService<IBookingNoticeRelease>());
    }
}
