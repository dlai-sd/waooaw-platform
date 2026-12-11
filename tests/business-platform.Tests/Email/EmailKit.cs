// Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md WC219-R023 to WC219-R036 (shared fakes and the rig of the email executor tests)
// Constitutional basis: C-023, C-059, C-062, C-063

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Logging;
using Waooaw.BusinessPlatform.Services.Email;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;
using Waooaw.BusinessPlatform.Tests.Publication;
using PolicyVerdictKind = Waooaw.BusinessPlatform.Services.Policy.PolicyVerdict;

namespace Waooaw.BusinessPlatform.Tests.EmailSend;

internal sealed class EmailClock(DateTimeOffset now) : TimeProvider
{
    public DateTimeOffset Value { get; set; } = now;

    public override DateTimeOffset GetUtcNow() => Value;
}

internal static class EmailKit
{
    public static readonly DateTimeOffset Now = new(2026, 12, 11, 9, 0, 0, TimeSpan.Zero);
    public const string SenderRef = "sender-1";
    public const string From = "hello@clinic.example";
    public const string PilotDomain = "pilot.example";

    public static JsonElement Rendering(
        IEnumerable<string>? recipients = null,
        string subject = "Winter offer",
        string body = "Come in this week for a free check.",
        string from = From,
        string purpose = "marketing",
        DateTimeOffset? start = null,
        DateTimeOffset? end = null,
        string? offerRef = null,
        bool sequencePlan = false,
        string? recipientSetDigest = null
    )
    {
        var set = (recipients ?? ["c1", "c2", "c3"]).ToArray();
        return JsonSerializer.SerializeToElement(
            new Dictionary<string, object?>
            {
                ["subject"] = subject,
                ["body"] = body,
                ["media"] = new[] { new { @ref = "m1", digest = new string('d', 64) } },
                ["senderIdentityRef"] = SenderRef,
                ["from"] = from,
                ["purpose"] = purpose,
                ["recipients"] = set,
                ["recipientSetDigest"] = recipientSetDigest ?? EmailDigests.RecipientSet(set),
                ["sendWindow"] = new
                {
                    start = (start ?? Now.AddHours(-1)).ToString("o"),
                    end = (end ?? Now.AddHours(6)).ToString("o"),
                },
                ["offerRef"] = offerRef,
                ["sequencePlan"] = sequencePlan,
            }
        );
    }

    public static string DigestOf(JsonElement rendering) =>
        EmailRendering.Parse(rendering).Rendering!.ComputedArtifactDigest;

    public static ExecutorRequest Request(JsonElement? rendering = null, string? digest = null)
    {
        var body = rendering ?? Rendering();
        var artifact = digest ?? DigestOf(body);
        return new ExecutorRequest(
            PublicationKit.Tenant,
            PublicationKit.Relationship,
            Guid.Empty,
            PublicationKit.Item,
            1,
            SandboxFamilies.Email,
            ExecutorOperations.EmailSend,
            SandboxTargetKinds.AddressHash,
            "audience",
            artifact,
            "email-send-0001",
            artifact,
            Now.AddMinutes(10),
            body
        );
    }

    public static EmailRecipient Recipient(string contactId, string domain = PilotDomain) =>
        new(
            contactId,
            $"hash-{contactId}",
            domain,
            $"{contactId[..1]}***@{domain}",
            $"{contactId}.person@{domain}"
        );
}

internal sealed class FakeEmailClient(List<string> log) : IEmailProviderClient
{
    public bool SupportsLookup { get; set; } = true;
    public List<EmailSendCall> Sent { get; } = [];
    public Dictionary<string, EmailClientFailure> FailFor { get; } = [];
    public List<EmailStatusQuery> StatusQueries { get; } = [];
    public EmailLookupState Lookup { get; set; } = EmailLookupState.NotFoundUnproven;
    public string? LookupRef { get; set; }
    public bool LookupThrows { get; set; }
    public EmailSenderVerification Sender { get; set; } =
        new(EmailSenderStates.Ready, "clinic.example");
    public bool VerifyThrows { get; set; }
    public Func<EmailSendCall, Task>? OnSend { get; set; }
    public HashSet<string> Crash { get; } = [];

    public async Task<EmailSendReceipt> SendEmailAsync(EmailSendCall call, CancellationToken ct)
    {
        log.Add($"send:{call.AddressHash}");
        if (call.CeDecisionId == Guid.Empty)
            throw new InvalidOperationException("a send needs a decision id");
        if (Crash.Contains(call.AddressHash))
            throw new InvalidOperationException("the provider client crashed");
        if (FailFor.TryGetValue(call.AddressHash, out var failure))
            throw new EmailClientException(failure);
        Sent.Add(call);
        if (OnSend is not null)
            await OnSend(call);
        return new EmailSendReceipt($"msg-{Sent.Count}", EmailKit.Now);
    }

    public Task<EmailStatusReadback> GetEmailStatusAsync(
        EmailStatusQuery query,
        CancellationToken ct
    )
    {
        StatusQueries.Add(query);
        return LookupThrows
            ? Task.FromException<EmailStatusReadback>(
                new EmailClientException(EmailClientFailure.Unavailable)
            )
            : Task.FromResult(new EmailStatusReadback(Lookup, LookupRef));
    }

    public Task<EmailSenderVerification> VerifySenderIdentityAsync(
        Guid tenantId,
        string senderIdentityRef,
        CancellationToken ct
    ) =>
        VerifyThrows
            ? Task.FromException<EmailSenderVerification>(
                new EmailClientException(EmailClientFailure.Unavailable)
            )
            : Task.FromResult(Sender);
}

internal sealed class FakeDirectory : IEmailRecipientDirectory
{
    public Dictionary<string, EmailRecipient> People { get; } = [];
    public bool Throws { get; set; }

    public FakeDirectory()
    {
        foreach (var contact in new[] { "c1", "c2", "c3" })
            People[contact] = EmailKit.Recipient(contact);
        People["c4"] = EmailKit.Recipient("c4", "other.example");
    }

    public Task<EmailRecipient?> ResolveAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    ) =>
        Throws
            ? Task.FromException<EmailRecipient?>(new InvalidOperationException("unreadable"))
            : Task.FromResult(People.GetValueOrDefault(contactId));
}

internal sealed class FakeEmailApprovals : IEmailApprovalReader
{
    public EmailApproval? Approval { get; set; } =
        new(
            EmailKit.Now.AddHours(-1),
            EmailKit.Now.AddMinutes(-30),
            EmailKit.SenderRef,
            DateOnly.FromDateTime(EmailKit.Now.UtcDateTime),
            DateOnly.FromDateTime(EmailKit.Now.UtcDateTime)
        );
    public bool Throws { get; set; }

    public Task<EmailApproval?> ReadAsync(ExecutorRequest request, CancellationToken ct) =>
        Throws
            ? Task.FromException<EmailApproval?>(new InvalidOperationException("unreadable"))
            : Task.FromResult(Approval);
}

internal sealed class FakeUnits : IEmailThreadCatalogUnits
{
    public bool Registered { get; set; } = true;
    public bool Throws { get; set; }

    public Task<bool> IsRegisteredAsync(string unit, CancellationToken ct) =>
        Throws
            ? Task.FromException<bool>(new InvalidOperationException("unreadable"))
            : Task.FromResult(Registered && unit == EmailUnits.Message);
}

internal sealed class FakeReservations(List<string>? log = null) : IEmailSpendReservations
{
    public bool CanReserve { get; set; } = true;
    public string? Refusal { get; set; }
    public bool Held { get; private set; }
    public List<int> Reserved { get; } = [];
    public List<(string Id, int Accepted)> Settled { get; } = [];

    public Task<EmailReservation> ReserveAsync(
        ExecutorRequest request,
        int recipients,
        CancellationToken ct
    )
    {
        if (!CanReserve)
            return Task.FromResult(new EmailReservation(false, Refusal, null));
        Reserved.Add(recipients);
        log?.Add("reserve");
        Held = true;
        return Task.FromResult(new EmailReservation(true, null, "reservation-1"));
    }

    public Task<bool> IsReservedAsync(ExecutorRequest request, CancellationToken ct) =>
        Task.FromResult(Held);

    public Task SettleAsync(string reservationId, int accepted, CancellationToken ct)
    {
        Settled.Add((reservationId, accepted));
        return Task.CompletedTask;
    }
}

internal sealed class FakeOffers : IEmailOfferTerms
{
    public bool? Current { get; set; } = true;

    public Task<bool?> IsCurrentAsync(
        Guid tenantId,
        Guid relationshipId,
        string offerRef,
        CancellationToken ct
    ) => Task.FromResult(Current);
}

internal sealed class FakeLedger : IEmailConsentLedgerWriter
{
    public List<(string Contact, string Source)> Stops { get; } = [];
    public List<(string Contact, string Reason)> Suppressed { get; } = [];
    public bool Throws { get; set; }
    public Action<string>? OnStop { get; set; }

    public Task RecordStopAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        string source,
        CancellationToken ct
    )
    {
        if (Throws)
            throw new InvalidOperationException("ledger down");
        Stops.Add((contactId, source));
        OnStop?.Invoke(contactId);
        return Task.CompletedTask;
    }

    public Task SuppressAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        string reason,
        CancellationToken ct
    )
    {
        if (Throws)
            throw new InvalidOperationException("ledger down");
        Suppressed.Add((contactId, reason));
        return Task.CompletedTask;
    }
}

internal sealed class FakeConsent : IConsentReader
{
    public HashSet<string> Without { get; } = [];
    public HashSet<string> Unavailable { get; } = [];
    public Dictionary<string, string> SourceOf { get; } = [];

    public Task<IReadOnlyList<ConsentEntry>?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    )
    {
        if (Unavailable.Contains(contactId))
            return Task.FromResult<IReadOnlyList<ConsentEntry>?>(null);
        IReadOnlyList<ConsentEntry> entries = Without.Contains(contactId)
            ? []
            :
            [
                new ConsentEntry(
                    contactId,
                    "email",
                    "marketing",
                    SourceOf.GetValueOrDefault(contactId, ConsentSources.ContactOptIn),
                    true,
                    null,
                    EmailKit.Now.AddDays(-30)
                ),
            ];
        return Task.FromResult<IReadOnlyList<ConsentEntry>?>(entries);
    }
}

internal sealed class FakeThreads : IContactThreadReader
{
    public HashSet<string> Stopped { get; } = [];
    public HashSet<string> Unavailable { get; } = [];

    public Task<ContactThread?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    ) =>
        Task.FromResult<ContactThread?>(
            Unavailable.Contains(contactId)
                ? null
                : new ContactThread(null, false, false, Stopped.Contains(contactId), [], [])
        );
}

internal sealed class FakePolicyService : IPolicyCheckService
{
    public bool Enabled { get; set; } = true;
    public Func<PolicyCheckRequest, PolicyCheckResult>? Answer { get; set; }
    public List<PolicyCheckRequest> Rechecks { get; } = [];

    public Task<PolicyCheckResult> CheckAsync(PolicyCheckRequest request, CancellationToken ct) =>
        throw new InvalidOperationException("the static check is not used at dispatch");

    public Task<PolicyCheckResult> RecheckAsync(PolicyCheckRequest request, CancellationToken ct)
    {
        Rechecks.Add(request);
        return Task.FromResult(Answer?.Invoke(request) ?? Result(PolicyVerdictKind.Allow));
    }

    public static PolicyCheckResult Result(
        PolicyVerdictKind verdict,
        string? code = null,
        string? movedTo = null
    ) =>
        new(
            verdict,
            "v1",
            "digest",
            code is null ? [] : [new PolicyFinding("quiet_hours", "fail", "rule", null, code)],
            movedTo is null ? [] : [new RequiredChange("now", movedTo)],
            [],
            null,
            "stored"
        );
}

internal sealed class TestAllowLists : ISandboxAllowLists
{
    public List<string>? Emails { get; set; } = [EmailKit.PilotDomain];

    public IReadOnlyList<string>? For(string family) =>
        family == SandboxFamilies.Email ? Emails : [];
}

/// <summary>Signs with a key made for the run; nothing here is a credential.</summary>
internal sealed class TestSigner : IEmailLinkSigner
{
    private readonly byte[] _key = RandomNumberGenerator.GetBytes(32);
    public bool Absent { get; set; }

    public string? Sign(string payload) =>
        Absent
            ? null
            : Convert.ToHexStringLower(HMACSHA256.HashData(_key, Encoding.UTF8.GetBytes(payload)));

    public bool Verify(string payload, string? signature) => Sign(payload) == signature;
}

internal sealed class CapturingLog<T> : ILogger<T>
{
    public List<string> Lines { get; } = [];

    public IDisposable? BeginScope<TState>(TState state)
        where TState : notnull => null;

    public bool IsEnabled(LogLevel logLevel) => true;

    public void Log<TState>(
        LogLevel logLevel,
        EventId eventId,
        TState state,
        Exception? exception,
        Func<TState, Exception?, string> formatter
    ) => Lines.Add(formatter(state, exception));
}

/// <summary>
/// The whole email executor over fakes: the real seven-check chain with the real family part and ports of the email family, the real
/// shared sandbox guard, the in-memory intent store and the real executor and reconciler.
/// </summary>
internal sealed class EmailRig
{
    public List<string> Log { get; } = [];
    public EmailClock Clock { get; } = new(EmailKit.Now);
    public IPublicationIntentStore Store { get; }
    public InMemoryPublicationIntentStore Memory => (InMemoryPublicationIntentStore)Store;
    public FakeEmailClient Client { get; }
    public FakeDirectory Directory { get; } = new();
    public FakeEmailApprovals Approvals { get; } = new();
    public FakeUnits Units { get; } = new();
    public FakeReservations Reservations { get; }
    public FakeOffers Offers { get; } = new();
    public FakeConsent Consent { get; } = new();
    public FakeThreads Threads { get; } = new();
    public FakePolicyService PolicyService { get; } = new();
    public FakeApprovals ItemApprovals { get; } = new();
    public FakeGuard Evidence { get; }
    public FakeStop Stop { get; }
    public FakeAuthority Authority { get; }
    public TestAllowLists AllowLists { get; } = new();
    public FakeMetaSandbox MetaSandbox { get; } = new();
    public TestSigner Signer { get; } = new();
    public EmailRecheckNotes Notes { get; } = new();
    public EmailOptions Options { get; }
    public EmailUnsubscribeTokens Tokens { get; }
    public EmailUnsubscribeLinks Links { get; }
    public CapturingLog<EmailExecutor> Logger { get; } = new();
    public PreflightChain Chain { get; }
    public SandboxGuard Guard { get; }
    public EmailExecutor Executor { get; }
    public EmailReconciler Reconciler { get; }
    public ExecutorRequest Request { get; }

    public EmailRig(
        bool enabled = true,
        JsonElement? rendering = null,
        IPublicationIntentStore? store = null,
        ISandboxGuard? guard = null,
        string? unsubscribeBaseUrl = "https://unsubscribe.example/u"
    )
    {
        Options = new EmailOptions(
            enabled,
            TimeSpan.FromHours(24),
            TimeSpan.FromHours(24),
            TimeSpan.FromMinutes(1),
            unsubscribeBaseUrl
        );
        Store = store ?? new InMemoryPublicationIntentStore(Clock);
        Client = new FakeEmailClient(Log);
        Reservations = new FakeReservations(Log);
        Evidence = new FakeGuard(Log);
        Stop = new FakeStop(Log);
        Authority = new FakeAuthority(Log);
        Request = EmailKit.Request(rendering);
        ItemApprovals.Facts = new PublicationApprovalFacts(
            true,
            1,
            PublicationKit.Artifact,
            Request.ArtifactDigest
        );
        Tokens = new EmailUnsubscribeTokens(Signer);
        Links = new EmailUnsubscribeLinks(Options, Tokens);
        Guard = new SandboxGuard(MetaSandbox, AllowLists, new ClosedSandboxLift());
        var sandbox = guard ?? new LoggingSandbox(Guard, Log);
        var families = new FamilyPreflights([
            new EmailFamilyPreflight(
                new ProviderEmailSenderVerifier(Client),
                Approvals,
                sandbox,
                Options,
                Clock
            ),
        ]);
        var policy = new EmailPolicyPort(
            new FakePolicy(Log),
            Consent,
            Threads,
            ItemApprovals,
            Notes,
            Clock,
            PolicyService
        );
        var cost = new EmailCostReservationPort(new FakeCost(Log), Reservations);
        Chain = new PreflightChain([
            new ApprovalEvidenceCheck(ItemApprovals, Evidence),
            new PolicyVerdictCheck(policy),
            new CostReservationCheck(cost),
            new ConnectionReadinessCheck(families),
            new TargetAndAuthorityCheck(families, Authority),
            new StopCheck(Stop),
            new IdempotencyCheck(Store),
        ]);
        Executor = new EmailExecutor(
            Chain,
            Store,
            sandbox,
            Client,
            Directory,
            Approvals,
            Units,
            Reservations,
            Offers,
            Links,
            Notes,
            Options,
            Clock,
            Logger
        );
        Reconciler = new EmailReconciler(Store, Client, Options, Clock);
    }

    public Task<EmailSendResult> SendAsync(
        IReadOnlyList<string>? dispatch = null,
        Guid? decision = null,
        ExecutorRequest? request = null
    ) =>
        Executor.ExecuteAsync(
            new EmailExecuteCommand(
                request ?? Request,
                decision ?? PublicationKit.Decision,
                dispatch
            ),
            CancellationToken.None
        );

    /// <summary>Two owner acts made a little before the moment the clock shows now, for the day it shows.</summary>
    public void RefreshApproval()
    {
        var day = DateOnly.FromDateTime(Clock.Value.UtcDateTime);
        Approvals.Approval = new EmailApproval(
            Clock.Value.AddMinutes(-30),
            Clock.Value.AddMinutes(-10),
            EmailKit.SenderRef,
            day,
            day
        );
    }

    public string KeyOf(string contactId) =>
        EmailDigests.IdempotencyKey(Request.ArtifactDigest, $"hash-{contactId}");

    public async Task<PublicationIntent?> IntentOfAsync(string contactId) =>
        await Store.FindAsync(PublicationKit.Tenant, KeyOf(contactId), CancellationToken.None);

    public static string Status(EmailSendResult result, string contactId) =>
        result.Recipients.Single(item => item.ContactId == contactId).Status;

    public static string? Code(EmailSendResult result, string contactId) =>
        result.Recipients.Single(item => item.ContactId == contactId).Code;
}
