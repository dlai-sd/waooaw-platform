// Implements: architecture/reference/components/dma-executors-pack.md §7.11 (shared test support for WC219-R037 to WC219-R050)
// Constitutional basis: C-023, C-041, C-048, C-049, C-059, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Messaging;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;

namespace Waooaw.BusinessPlatform.Tests.Messaging;

internal sealed class MsgClock(DateTimeOffset now) : TimeProvider
{
    private DateTimeOffset _now = now;

    public override DateTimeOffset GetUtcNow() => _now;

    public void Advance(TimeSpan by) => _now += by;
}

internal static class MsgKit
{
    public static readonly DateTimeOffset Now = new(2026, 12, 11, 10, 0, 0, TimeSpan.Zero);
    public const string InstagramAccount = "ig-account-1";
    public const string FacebookAccount = "fb-page-1";
    public const string Number = "wa-number-1";
    public const string EnvironmentNumber = "env-number-1";
    public const string Contact = "contact-1";
    public const string Thread = "thread-1";
    public const string Comment = "comment-1";
    public const string Text = "Thanks for asking, we open at nine.";

    public static string TextDigest(string text) =>
        Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes($"text|{text}")));

    public static string TemplateDigest(MessagingTemplateRef template) =>
        new MessagingRendering(
            null,
            null,
            null,
            null,
            null,
            null,
            null,
            null,
            template
        ).ContentDigest();

    public static MessagingTemplateRef Booking(
        string name = "booking_confirm",
        string time = "10:00",
        string? optIn = "optin-evidence-1"
    ) =>
        new(
            name,
            "en",
            new Dictionary<string, string> { ["name"] = "Asha", ["time"] = time },
            optIn
        );

    public static ApprovedMessagingTemplate ApprovedBooking(
        string name = "booking_confirm",
        string category = TemplateCategories.Utility,
        bool promotes = false
    ) => new(name, "en", ["name", "time"], MessagingPurposes.Reply, category, promotes, true);

    public sealed record Case(ExecutorRequest Request, MessagingApproval Approval);

    public static Case Build(
        string operation,
        string channel,
        string account,
        string? contact,
        string? thread,
        string? comment,
        string? text,
        string purpose = MessagingPurposes.Reply,
        string? enquiry = null,
        string? tag = null,
        MessagingTemplateRef? template = null,
        string? digest = null,
        bool ownerActs = true,
        bool standingRule = false,
        bool systemActor = false
    )
    {
        var rendering = MessagingRenderings.Render(
            channel,
            contact,
            thread,
            comment,
            text,
            purpose,
            enquiry,
            tag,
            template
        );
        var parsed = MessagingRendering.TryParse(rendering)!;
        var target = parsed.TargetOf(operation)!;
        var artifact = digest ?? PublicationKit.Digest;
        var request = new ExecutorRequest(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            Guid.Empty,
            PublicationKit.Item,
            1,
            SandboxFamilies.Messaging,
            operation,
            MessagingOperations.TargetKindOf(operation),
            account,
            artifact,
            MessagingIdempotency.KeyFor(operation, target, artifact),
            Convert.ToHexStringLower(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes($"canon|{operation}|{target}|{parsed.ContentDigest()}")
                )
            ),
            Now.AddMinutes(10),
            rendering
        );
        return new Case(
            request,
            new MessagingApproval(
                artifact,
                operation,
                channel,
                account,
                target,
                text,
                template,
                ownerActs,
                standingRule,
                systemActor
            )
        );
    }

    public static Case CommentReply(
        string text = Text,
        string comment = Comment,
        string channel = MessagingChannels.Instagram,
        string? digest = null
    ) =>
        Build(
            channel == MessagingChannels.Instagram
                ? ExecutorOperations.InstagramCommentReply
                : ExecutorOperations.FacebookCommentReply,
            channel,
            channel == MessagingChannels.Instagram ? InstagramAccount : FacebookAccount,
            null,
            null,
            comment,
            text,
            digest: digest
        );

    public static Case PrivateReply(
        string text = Text,
        string comment = Comment,
        string channel = MessagingChannels.Instagram,
        string? digest = null
    ) =>
        Build(
            ExecutorOperations.MetaPrivateReplySend,
            channel,
            channel == MessagingChannels.Instagram ? InstagramAccount : FacebookAccount,
            Contact,
            null,
            comment,
            text,
            enquiry: "enquiry-1",
            digest: digest
        );

    public static Case DirectReply(
        string text = Text,
        string channel = MessagingChannels.Instagram,
        string thread = Thread,
        string? digest = null,
        string? tag = null,
        string purpose = MessagingPurposes.Reply
    ) =>
        Build(
            channel == MessagingChannels.Instagram
                ? ExecutorOperations.InstagramDmReply
                : ExecutorOperations.FacebookMessengerReply,
            channel,
            channel == MessagingChannels.Instagram ? InstagramAccount : FacebookAccount,
            Contact,
            thread,
            null,
            text,
            purpose,
            "enquiry-1",
            tag,
            digest: digest
        );

    public static Case Session(
        string text = Text,
        string thread = Thread,
        string? digest = null,
        bool ownerActs = true
    ) =>
        Build(
            ExecutorOperations.WhatsAppSessionReply,
            MessagingChannels.WhatsApp,
            Number,
            Contact,
            thread,
            null,
            text,
            enquiry: "enquiry-1",
            digest: digest,
            ownerActs: ownerActs
        );

    public static Case TemplateSend(
        MessagingTemplateRef? template = null,
        string purpose = MessagingPurposes.Reply,
        string contact = Contact,
        string? digest = null
    ) =>
        Build(
            ExecutorOperations.WhatsAppTemplateSend,
            MessagingChannels.WhatsApp,
            Number,
            contact,
            null,
            null,
            null,
            purpose,
            "enquiry-1",
            template: template ?? Booking(),
            digest: digest
        );

    public static Case CaseFor(string operation) =>
        operation switch
        {
            ExecutorOperations.InstagramCommentReply => CommentReply(),
            ExecutorOperations.FacebookCommentReply => CommentReply(
                channel: MessagingChannels.Facebook
            ),
            ExecutorOperations.MetaPrivateReplySend => PrivateReply(),
            ExecutorOperations.InstagramDmReply => DirectReply(),
            ExecutorOperations.FacebookMessengerReply => DirectReply(
                channel: MessagingChannels.Facebook
            ),
            ExecutorOperations.WhatsAppSessionReply => Session(),
            _ => TemplateSend(),
        };

    public static string RuleSetBody(
        int whatsappHours = 24,
        int privateReplyHours = 168,
        int? directHours = 24
    ) =>
        JsonSerializer.Serialize(
            new
            {
                channelWindows = directHours is { } direct
                    ? (object)
                        new
                        {
                            whatsappHours,
                            instagramPrivateReplyHours = privateReplyHours,
                            directMessageHours = direct,
                        }
                    : new { whatsappHours, instagramPrivateReplyHours = privateReplyHours },
                sendWindows = new
                {
                    timeZone = "UTC",
                    marketing = new { start = "09:00", end = "20:00" },
                    reminder = new { start = "09:00", end = "20:00" },
                },
                frequencyCaps = new
                {
                    marketingPer7Days = 2,
                    marketingPer30Days = 4,
                    remindersPerBooking = 2,
                },
                voice = new
                {
                    disclosureMarkers = new[] { "assistant" },
                    disclosureLine = "I am an assistant; reply HUMAN to reach the owner.",
                },
                pilotAllowList = new[] { Contact },
            }
        );
}

internal sealed class PassAllPreflight : IExecutorPreflight
{
    public Task<PreflightResult> RunAsync(ExecutorRequest request, CancellationToken ct) =>
        Task.FromResult(PreflightResult.Pass);
}

/// <summary>A scripted Meta messaging client. It counts every call, keeps our replies per target, and has no member that returns a credential.</summary>
internal sealed class FakeMetaMessaging(List<string> log) : IMetaMessagingClient
{
    private readonly object _gate = new();

    public string Mode { get; set; } = "TEST";

    public List<(
        string Operation,
        MessagingSendCall Call,
        ExecutorClearance Clearance
    )> Sends { get; } = [];

    public Dictionary<string, MessagingProviderMessage> Replies { get; } = [];

    public Queue<Exception> Failures { get; } = new();

    public bool TimeoutAfterSending { get; set; }

    public bool ReturnFailedState { get; set; }

    public bool ThrowOnFind { get; set; }

    public bool HideReplies { get; set; }

    public Action<string>? OnSend { get; set; }

    public int Finds { get; private set; }

    public int Calls => Sends.Count;

    public Task<MessagingProviderMessage> ReplyToCommentAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    ) => Send("comment", clearance, call);

    public Task<MessagingProviderMessage> SendPrivateReplyAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    ) => Send("private", clearance, call);

    public Task<MessagingProviderMessage> ReplyToMessageAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    ) => Send("dm", clearance, call);

    private Task<MessagingProviderMessage> Send(
        string kind,
        ExecutorClearance clearance,
        MessagingSendCall call
    )
    {
        lock (_gate)
        {
            log.Add($"client.{kind}");
            Sends.Add((clearance.Operation, call, clearance));
        }
        OnSend?.Invoke(kind);
        if (Failures.TryDequeue(out var failure))
            return Task.FromException<MessagingProviderMessage>(failure);
        var message = new MessagingProviderMessage(
            $"m_{Sends.Count}",
            ReturnFailedState ? ProviderMessageStates.Failed : ProviderMessageStates.Accepted,
            MsgKit.TextDigest(call.Text),
            MsgKit.Now
        );
        lock (_gate)
            Replies[Key(kind, call.TargetRef)] = message;
        return TimeoutAfterSending
            ? Task.FromException<MessagingProviderMessage>(new MessagingProviderTimeoutException())
            : Task.FromResult(message);
    }

    /// <summary>A public reply, a private reply and a direct message on the same id are different things at the provider.</summary>
    public static string Key(string kind, string target) => $"{kind}|{target}";

    public Task<MessagingProviderMessage?> FindOurReplyAsync(
        ExecutorClearance clearance,
        MessagingFindCall call,
        CancellationToken ct
    )
    {
        lock (_gate)
        {
            Finds++;
            log.Add("client.find");
        }
        if (ThrowOnFind)
            return Task.FromException<MessagingProviderMessage?>(
                new InvalidOperationException("unreadable")
            );
        var kind = call.Operation switch
        {
            ExecutorOperations.MetaPrivateReplySend => "private",
            ExecutorOperations.InstagramCommentReply or ExecutorOperations.FacebookCommentReply =>
                "comment",
            _ => "dm",
        };
        return Task.FromResult(
            HideReplies ? null : Replies.GetValueOrDefault(Key(kind, call.TargetRef))
        );
    }
}

internal sealed class FakeWhatsAppBusiness(List<string> log) : IWhatsAppBusinessClient
{
    public string Mode { get; set; } = "TEST";

    public List<MessagingSendCall> SessionSends { get; } = [];

    public List<WhatsAppTemplateCall> TemplateSends { get; } = [];

    public Dictionary<string, MessagingProviderMessage> Replies { get; } = [];

    public Queue<Exception> Failures { get; } = new();

    public bool TimeoutAfterSending { get; set; }

    public bool ReturnFailedState { get; set; }

    public bool ThrowOnFind { get; set; }

    public int Finds { get; private set; }

    public int Calls => SessionSends.Count + TemplateSends.Count;

    public Task<MessagingProviderMessage> SendSessionReplyAsync(
        ExecutorClearance clearance,
        MessagingSendCall call,
        CancellationToken ct
    )
    {
        log.Add("client.session");
        SessionSends.Add(call);
        return Finish(call.TargetRef, MsgKit.TextDigest(call.Text));
    }

    public Task<MessagingProviderMessage> SendTemplateAsync(
        ExecutorClearance clearance,
        WhatsAppTemplateCall call,
        CancellationToken ct
    )
    {
        log.Add("client.template");
        TemplateSends.Add(call);
        return Finish(
            call.ContactRef,
            MsgKit.TemplateDigest(
                new MessagingTemplateRef(call.TemplateName, call.Locale, call.Variables, null)
            )
        );
    }

    private Task<MessagingProviderMessage> Finish(string target, string digest)
    {
        if (Failures.TryDequeue(out var failure))
            return Task.FromException<MessagingProviderMessage>(failure);
        var message = new MessagingProviderMessage(
            $"w_{Calls}",
            ReturnFailedState ? ProviderMessageStates.Failed : ProviderMessageStates.Accepted,
            digest,
            MsgKit.Now
        );
        Replies[target] = message;
        return TimeoutAfterSending
            ? Task.FromException<MessagingProviderMessage>(new MessagingProviderTimeoutException())
            : Task.FromResult(message);
    }

    public Task<MessagingProviderMessage?> FindOurReplyAsync(
        ExecutorClearance clearance,
        MessagingFindCall call,
        CancellationToken ct
    )
    {
        Finds++;
        log.Add("client.find");
        return ThrowOnFind
            ? Task.FromException<MessagingProviderMessage?>(
                new InvalidOperationException("unreadable")
            )
            : Task.FromResult(Replies.GetValueOrDefault(call.TargetRef));
    }
}

internal sealed class FakeThreads : IContactThreadReader
{
    public ContactThread? Thread { get; set; } =
        new(MsgKit.Now.AddHours(-1), true, false, false, [], []);

    public int Reads { get; private set; }

    /// <summary>Called with the read count before the answer is returned, so a test can change the thread between two reads.</summary>
    public Action<int>? OnRead { get; set; }

    public Task<ContactThread?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    )
    {
        Reads++;
        OnRead?.Invoke(Reads);
        return Task.FromResult(Thread);
    }
}

internal sealed class FakeConsent : IConsentReader
{
    public IReadOnlyList<ConsentEntry>? Entries { get; set; } =
    [
        .. new[] { "whatsapp", "instagram", "facebook" }.SelectMany(channel =>
            new[] { "reply", "marketing", "reminder" }.Select(purpose => new ConsentEntry(
                MsgKit.Contact,
                channel,
                purpose,
                ConsentSources.ContactOptIn,
                true,
                null,
                MsgKit.Now.AddDays(-30)
            ))
        ),
    ];

    public Task<IReadOnlyList<ConsentEntry>?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    ) => Task.FromResult(Entries);
}

internal sealed class FakeTargets : IMessagingTargetReader
{
    public MessagingTargetFacts? Facts { get; set; } =
        new(true, MsgKit.Now.AddHours(-1), false, false, null, false, MsgKit.Contact);

    public int Reads { get; private set; }

    public Action<int>? OnRead { get; set; }

    public Task<MessagingTargetFacts?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string channel,
        string operation,
        string targetRef,
        CancellationToken ct
    )
    {
        Reads++;
        OnRead?.Invoke(Reads);
        return Task.FromResult(Facts);
    }
}

internal sealed class FakeRules : IMessagingRuleSetSource
{
    public PolicyRuleSet? RuleSet { get; set; } =
        new(
            "platform.policy",
            "1",
            CounselStatuses.Reviewed,
            JsonSerializer.Deserialize<JsonElement>(MsgKit.RuleSetBody())
        );

    public Task<PolicyRuleSet?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        CancellationToken ct
    ) => Task.FromResult(RuleSet);
}

internal sealed class FakeMsgApprovals : IMessagingApprovalReader
{
    public MessagingApproval? Approval { get; set; }

    public bool Throws { get; set; }

    public Task<MessagingApproval?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        Guid itemId,
        int itemVersion,
        CancellationToken ct
    ) =>
        Throws
            ? Task.FromException<MessagingApproval?>(new InvalidOperationException("unreadable"))
            : Task.FromResult(Approval);
}

internal sealed class FakeMsgReadiness : IMessagingConnectionReadiness
{
    public string State { get; set; } = MessagingConnectionStates.Ready;

    public bool BusinessOwned { get; set; } = true;

    public string? SenderNumber { get; set; } = MsgKit.Number;

    public bool Throws { get; set; }

    public Task<MessagingConnectionFacts> GetFactsAsync(
        Guid tenantId,
        Guid relationshipId,
        string channel,
        string accountRef,
        string operation,
        CancellationToken ct
    ) =>
        Throws
            ? Task.FromException<MessagingConnectionFacts>(
                new InvalidOperationException("unreadable")
            )
            : Task.FromResult(new MessagingConnectionFacts(State, BusinessOwned, SenderNumber));
}

internal sealed class FakeNumbers : IEnvironmentNumberDirectory
{
    public HashSet<string> Own { get; } = [MsgKit.EnvironmentNumber];

    public bool Unknown { get; set; }

    public Task<bool?> IsEnvironmentNumberAsync(string numberRef, CancellationToken ct) =>
        Task.FromResult<bool?>(Unknown ? null : Own.Contains(numberRef));
}

internal sealed class FakeCatalog : IMessagingThreadCatalogUnits
{
    public HashSet<string> Registered { get; } =
    [MessagingUnits.TemplateUtility, MessagingUnits.TemplateMarketing, MessagingUnits.ServiceReply];

    public Task<bool> IsRegisteredAsync(string unit, CancellationToken ct) =>
        Task.FromResult(Registered.Contains(unit));
}

internal sealed class FakeTemplates : IMessagingTemplateRegistry
{
    public Dictionary<string, ApprovedMessagingTemplate> Approved { get; } =
        new() { ["booking_confirm"] = MsgKit.ApprovedBooking() };

    public Task<ApprovedMessagingTemplate?> FindAsync(
        Guid tenantId,
        Guid relationshipId,
        string name,
        string locale,
        CancellationToken ct
    ) => Task.FromResult(Approved.GetValueOrDefault(name));
}

/// <summary>Keeps one reservation per request key: reserve is idempotent, settle and release only act on a held one.</summary>
internal sealed class FakeReservations(List<string> log) : IMessagingUnitReservations
{
    public Dictionary<string, string> State { get; } = [];

    public List<string> Units { get; } = [];

    public bool Refuse { get; set; }

    public bool ThrowsOnSettle { get; set; }

    public bool ThrowsOnRelease { get; set; }

    public Task<MessagingReservationDecision> ReserveAsync(
        MessagingReservationRequest request,
        CancellationToken ct
    )
    {
        log.Add("reserve");
        if (Refuse)
            return Task.FromResult(MessagingReservationDecision.Refuse("cap_exceeded"));
        if (State.TryAdd(request.ReservationRef, "HELD"))
            Units.Add(request.Unit);
        return Task.FromResult(new MessagingReservationDecision(true, null));
    }

    public Task SettleAsync(
        Guid tenantId,
        Guid relationshipId,
        string reservationRef,
        CancellationToken ct
    )
    {
        log.Add("settle");
        if (ThrowsOnSettle)
            return Task.FromException(new InvalidOperationException("ledger unreachable"));
        if (State.GetValueOrDefault(reservationRef) == "HELD")
            State[reservationRef] = "SETTLED";
        return Task.CompletedTask;
    }

    public Task ReleaseAsync(
        Guid tenantId,
        Guid relationshipId,
        string reservationRef,
        CancellationToken ct
    )
    {
        log.Add("release");
        if (ThrowsOnRelease)
            return Task.FromException(new InvalidOperationException("ledger unreachable"));
        if (State.GetValueOrDefault(reservationRef) == "HELD")
            State[reservationRef] = "RELEASED";
        return Task.CompletedTask;
    }
}

internal sealed class FakeCanceller : IQueuedMessageCanceller
{
    public List<string> Contacts { get; } = [];

    public bool Throws { get; set; }

    public Task<int> CancelMarketingAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactRef,
        CancellationToken ct
    )
    {
        Contacts.Add(contactRef);
        return Throws
            ? Task.FromException<int>(new InvalidOperationException("queue unreachable"))
            : Task.FromResult(2);
    }
}

/// <summary>A pre-flight that mints the engine clearance itself, so a test can act in the middle of the pass or make it fail.</summary>
internal sealed class ClearingPreflight(
    Func<ExecutorRequest, Task>? onRun = null,
    bool throws = false
) : IClearingPreflight
{
    public async Task<PreflightResult> RunAsync(ExecutorRequest request, CancellationToken ct) =>
        (await RunWithClearanceAsync(request, ct)).Result;

    public async Task<PreflightOutcome> RunWithClearanceAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        if (throws)
            throw new InvalidOperationException("the pre-flight cannot answer");
        if (onRun is not null)
            await onRun(request);
        return new PreflightOutcome(
            PreflightResult.Pass,
            new ExecutorClearance(PublicationKit.Decision, request.Operation)
        );
    }
}

internal sealed class ThrowingNumbers : IEnvironmentNumberDirectory
{
    public Task<bool?> IsEnvironmentNumberAsync(string numberRef, CancellationToken ct) =>
        Task.FromException<bool?>(new InvalidOperationException("vault unreachable"));
}

internal sealed class MsgAllowLists(params string[] refs) : ISandboxAllowLists
{
    public IReadOnlyList<string>? For(string family) =>
        family == SandboxFamilies.Messaging ? refs : [];
}

/// <summary>The whole messaging executor over fakes: the real chain with the real family part, dispatch gate, unit reservation, executor and reconciler.</summary>
internal sealed class MsgRig
{
    public List<string> Log { get; } = [];
    public MsgClock Clock { get; } = new(MsgKit.Now);
    public IPublicationIntentStore Intents { get; }
    public FakeMetaMessaging Meta { get; }
    public FakeWhatsAppBusiness WhatsApp { get; }
    public FakeThreads Threads { get; } = new();
    public FakeConsent Consent { get; } = new();
    public FakeTargets Targets { get; } = new();
    public FakeRules Rules { get; } = new();
    public FakeMsgApprovals MsgApprovals { get; } = new();
    public FakeMsgReadiness Readiness { get; } = new();
    public FakeNumbers Numbers { get; } = new();
    public FakeCatalog Catalog { get; } = new();
    public FakeTemplates Templates { get; } = new();
    public FakeReservations Reservations { get; }
    public FakeCanceller Canceller { get; } = new();
    public FakeApprovals Approvals { get; } = new();
    public FakeGuard Guard { get; }
    public FakeStop Stop { get; }
    public FakeAuthority Authority { get; }
    public MessagingOptions Options { get; }
    public MessagingDispatchGate Gate { get; }
    public PreflightChain Chain { get; }
    public MessagingExecutor Executor { get; }
    public MessagingReconciler Reconciler { get; }

    public MsgRig(
        MessagingOptions? options = null,
        IPolicyCheckService? policy = null,
        IPublicationIntentStore? intents = null,
        IExecutorPreflight? preflight = null,
        string[]? allowed = null
    )
    {
        Options =
            options
            ?? new MessagingOptions(
                true,
                "development",
                TimeSpan.FromMinutes(1),
                TimeSpan.FromHours(24),
                TimeSpan.Zero,
                TimeSpan.FromMinutes(5)
            );
        Intents = intents ?? new InMemoryPublicationIntentStore(Clock);
        Meta = new FakeMetaMessaging(Log);
        WhatsApp = new FakeWhatsAppBusiness(Log);
        Reservations = new FakeReservations(Log);
        Guard = new FakeGuard(Log);
        Stop = new FakeStop(Log);
        Authority = new FakeAuthority(Log);
        Gate = new MessagingDispatchGate(Consent, Threads, Targets, Rules, Templates, Clock);
        var sandbox = new LoggingSandbox(
            new SandboxGuard(
                new FakeMetaSandbox(),
                new MsgAllowLists(
                    allowed ?? [MsgKit.InstagramAccount, MsgKit.FacebookAccount, MsgKit.Number]
                ),
                new ClosedSandboxLift()
            ),
            Log
        );
        var families = new FamilyPreflights([
            new MessagingFamilyPreflight(
                sandbox,
                Readiness,
                Numbers,
                MsgApprovals,
                Meta,
                WhatsApp,
                Options
            ),
        ]);
        Chain = new PreflightChain([
            new ApprovalEvidenceCheck(Approvals, Guard),
            new PolicyVerdictCheck(
                new MessagingPolicyPort(new FakePolicy(Log), Gate, policy, Approvals)
            ),
            new CostReservationCheck(
                new MessagingCostReservationPort(
                    new FakeCost(Log),
                    Reservations,
                    Catalog,
                    Templates
                )
            ),
            new ConnectionReadinessCheck(families),
            new TargetAndAuthorityCheck(families, Authority),
            new StopCheck(Stop),
            new IdempotencyCheck(Intents),
        ]);
        Executor = new MessagingExecutor(
            preflight ?? Chain,
            Intents,
            Meta,
            WhatsApp,
            Gate,
            Templates,
            Reservations,
            Canceller,
            Options,
            Clock
        );
        Reconciler = new MessagingReconciler(Intents, Meta, WhatsApp, Reservations, Options, Clock);
    }

    /// <summary>Makes the owner's two acts and the item version say what the case says, then runs it through the executor.</summary>
    public Task<MessagingExecutorResult> RunAsync(MsgKit.Case item)
    {
        Use(item);
        return Executor.ExecuteAsync(item.Request, default);
    }

    public void Use(MsgKit.Case item)
    {
        MsgApprovals.Approval = item.Approval;
        Approvals.Facts = new PublicationApprovalFacts(
            true,
            1,
            PublicationKit.Artifact,
            item.Request.ArtifactDigest
        );
    }

    public int Sends => Meta.Calls + WhatsApp.Calls;

    public Task<PublicationIntent?> IntentAsync(ExecutorRequest request) =>
        Intents.FindAsync(request.TenantId, request.IdempotencyKey, default);
}
