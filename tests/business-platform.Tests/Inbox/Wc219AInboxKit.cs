// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §10 (shared test support for WC219-R001 to WC219-R022)
// Constitutional basis: C-023, C-048, C-059, C-063, ADR-068

using Microsoft.Extensions.Configuration;
using Waooaw.BusinessPlatform.Services.Inbox;

namespace Waooaw.BusinessPlatform.Tests.Inbox;

internal sealed class InboxClock(DateTimeOffset now) : TimeProvider
{
    private DateTimeOffset _now = now;

    public override DateTimeOffset GetUtcNow() => _now;

    public void Advance(TimeSpan by) => _now += by;
}

internal sealed class RecordingNotifier : IInboxOwnerNotifier
{
    public List<Guid> Opened { get; } = [];

    public List<Guid> Closed { get; } = [];

    public Task HandoverOpenedAsync(InboxScope scope, ThreadRecord thread, CancellationToken ct)
    {
        Opened.Add(thread.ThreadId);
        return Task.CompletedTask;
    }

    public Task HandoverClosedAsync(InboxScope scope, ThreadRecord thread, CancellationToken ct)
    {
        Closed.Add(thread.ThreadId);
        return Task.CompletedTask;
    }
}

internal sealed class RecordingQueue : IMarketingQueueCanceller
{
    public int ToCancel { get; set; } = 2;

    public List<Guid> Cancelled { get; } = [];

    public Task<int> CancelAsync(InboxScope scope, Guid contactId, CancellationToken ct)
    {
        Cancelled.Add(contactId);
        return Task.FromResult(ToCancel);
    }
}

/// <summary>The whole inbox in memory with a fake channel: no network, no real number, no provider.</summary>
internal sealed class InboxRig
{
    public const string IdentityKey = "test-identity-root-key-0123456789";
    public const string ChannelSecret = "test-fake-channel-secret";

    public static readonly Guid Tenant = Guid.Parse("11111111-1111-1111-1111-111111111111");
    public static readonly Guid Relationship = Guid.Parse("22222222-2222-2222-2222-222222222222");
    public static readonly Guid OtherRelationship = Guid.Parse(
        "33333333-3333-3333-3333-333333333333"
    );
    public static readonly InboxScope Scope = new(Tenant, Relationship);
    public static readonly InboxScope OtherScope = new(Tenant, OtherRelationship);
    public static readonly DateTimeOffset Start = new(2026, 12, 14, 9, 0, 0, TimeSpan.Zero);

    public InboxRig(
        IInboxStore? store = null,
        bool enabled = true,
        string? identityKey = IdentityKey
    )
    {
        var settings = new Dictionary<string, string?>
        {
            [InboxSettings.Enabled] = enabled ? "true" : "false",
            [InboxSettings.IdentityKey] = identityKey,
            [$"{InboxSettings.ChannelSecretPrefix}fake:SigningSecret"] = ChannelSecret,
        };
        Configuration = new ConfigurationBuilder().AddInMemoryCollection(settings).Build();
        Clock = new InboxClock(Start);
        Store = store ?? new InMemoryInboxStore();
        Hasher = new IdentityHasher(Configuration);
        Events = new InboxEventPublisher(Store, Clock);
        Leads = new LeadCaseService(Store, Clock);
        Consent = new ConsentLedger(Store, Queue, [Channel], Events, Clock);
        Threads = new ThreadService(Store, Leads, Notifier, Events, Clock);
        Contacts = new ContactAggregate(Store, Clock);
        Merges = new MergeProposalService(Store, Hasher, Clock);
        Inbox = new InboxService(Store, Hasher, Leads, Consent, Merges, Events, Clock);
        Receiver = new ChannelWebhookReceiver(Configuration, Store, Inbox, Clock);
        Proposals = new InboxProposalService(Configuration, Threads, Leads, Contacts);
    }

    public IConfiguration Configuration { get; }

    public InboxClock Clock { get; }

    public IInboxStore Store { get; }

    public FakeChannel Channel { get; } = new();

    public RecordingNotifier Notifier { get; } = new();

    public RecordingQueue Queue { get; } = new();

    public IdentityHasher Hasher { get; }

    public InboxEventPublisher Events { get; }

    public LeadCaseService Leads { get; }

    public ConsentLedger Consent { get; }

    public ThreadService Threads { get; }

    public ContactAggregate Contacts { get; }

    public MergeProposalService Merges { get; }

    public InboxService Inbox { get; }

    public ChannelWebhookReceiver Receiver { get; }

    public InboxProposalService Proposals { get; }

    public async Task<InboundResult> MessageAsync(
        string identity,
        string text = "Hi, do you do bridal makeup?",
        string channel = InboxChannels.Fake,
        string? sourceType = "ad",
        string? campaign = "cmp_trial_look",
        InboxScope? scope = null,
        string? typedChannel = null,
        string? typedIdentity = null
    )
    {
        var result = await Inbox.ReceiveAsync(
            new InboundMessage(
                scope ?? Scope,
                channel,
                identity,
                text,
                sourceType,
                campaign,
                typedChannel,
                typedIdentity
            ),
            default
        );
        // Each message lands a second after the one before, so "the older contact" is always well defined.
        Clock.Advance(TimeSpan.FromSeconds(1));
        return result;
    }

    /// <summary>Moves a fresh contact's lead through the contract to <paramref name="target"/> by the legal route.</summary>
    public async Task WalkAsync(Guid contactId, params string[] states)
    {
        foreach (var state in states)
            await Leads.TransitionAsync(Scope, contactId, state, null, default);
    }
}
