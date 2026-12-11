// Implements: work-contracts/WC-216-rules-and-scheduler.md WC216-R013 (GI-R001)
// Constitutional basis: C-048, C-049, C-059, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Policy;

namespace Waooaw.BusinessPlatform.Tests.Policy.Checks;

/// <summary>A reader of group J that holds a list; a <c>null</c> list makes it unavailable.</summary>
internal sealed class FakeConsentReader(IReadOnlyList<ConsentEntry>? entries) : IConsentReader
{
    public static FakeConsentReader Of(params ConsentEntry[] entries) => new(entries);

    public static FakeConsentReader Unavailable() => new((IReadOnlyList<ConsentEntry>?)null);

    public Task<IReadOnlyList<ConsentEntry>?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    ) => Task.FromResult(entries);
}

internal sealed class FakeContactThreadReader(ContactThread? thread) : IContactThreadReader
{
    public int Reads { get; private set; }

    public Task<ContactThread?> ReadAsync(
        Guid tenantId,
        Guid relationshipId,
        string contactId,
        CancellationToken ct
    )
    {
        Reads++;
        return Task.FromResult(thread);
    }
}

/// <summary>Holds the grant and revoke evidence of an operation in order; the latest one decides.</summary>
internal sealed class FakeActionPermissionReader(bool available = true) : IActionPermissionReader
{
    private readonly List<(string Operation, bool Granted)> _evidence = [];

    public void Grant(string operation) => _evidence.Add((operation, true));

    public void Revoke(string operation) => _evidence.Add((operation, false));

    public Task<bool?> IsGrantedAsync(
        Guid tenantId,
        Guid relationshipId,
        string operation,
        CancellationToken ct
    )
    {
        if (!available)
            return Task.FromResult<bool?>(null);
        var matching = _evidence.Where(item => item.Operation == operation).ToArray();
        return Task.FromResult<bool?>(matching.Length > 0 && matching[^1].Granted);
    }
}

internal sealed class FakeLikenessConsentReader(
    IReadOnlyDictionary<string, bool>? references,
    bool available = true
) : ILikenessConsentReader
{
    public Task<bool?> HasLiveConsentAsync(
        Guid tenantId,
        Guid relationshipId,
        string consentRef,
        CancellationToken ct
    ) =>
        Task.FromResult<bool?>(
            available
                ? references is not null && references.TryGetValue(consentRef, out var live) && live
                : null
        );
}

internal static class PolicyFixtures
{
    public static readonly Guid Tenant = Guid.Parse("11111111-1111-1111-1111-111111111111");
    public static readonly Guid Relationship = Guid.Parse("22222222-2222-2222-2222-222222222222");

    /// <summary>14:08 on 9 December 2026 in IST, a time inside every send window.</summary>
    public static readonly DateTimeOffset Noon = Ist(9, 14, 8);

    public static DateTimeOffset Ist(int day, int hour, int minute = 0) =>
        new(2026, 12, day, hour, minute, 0, TimeSpan.FromHours(5.5));

    public static JsonElement Json(string json) => JsonDocument.Parse(json).RootElement.Clone();

    public static PolicyRuleSet RuleSet(
        bool reviewed = true,
        int whatsappHours = 24,
        int marketingPer7Days = 1,
        int marketingPer30Days = 4
    ) =>
        new(
            "fixture",
            "2026-12-09.1",
            reviewed ? "REVIEWED" : "NOT_REVIEWED",
            Json(
                $$"""
                {
                  "channelWindows": {
                    "whatsappHours": {{whatsappHours}},
                    "instagramPrivateReplyHours": 168,
                    "approvedTemplateId": "trial_followup_v2"
                  },
                  "sendWindows": {
                    "marketing": { "start": "10:00", "end": "21:00" },
                    "reminder": { "start": "08:00", "end": "21:00" },
                    "timeZone": "Asia/Kolkata"
                  },
                  "frequencyCaps": {
                    "marketingPer7Days": {{marketingPer7Days}},
                    "marketingPer30Days": {{marketingPer30Days}},
                    "remindersPerBooking": 2,
                    "reviewAsksPerService": 1,
                    "reviewRemindersPerService": 1
                  },
                  "pilotAllowList": ["c_pilot"],
                  "claims": {
                    "beauty_artist": {
                      "prohibited": [
                        { "phrase": "before and after", "rule": "no skin before-and-after" },
                        "cures acne"
                      ],
                      "rewrites": [
                        {
                          "from": "Guaranteed glow",
                          "to": "A look made for your day",
                          "rule": "no guaranteed results",
                          "suggestion": "Show the look you will be creating and invite a trial"
                        }
                      ]
                    }
                  },
                  "aiLabel": {
                    "requiredFor": ["video", "audio"],
                    "labelText": "Made with AI",
                    "metadataText": "Set the AI-generated flag",
                    "spokenPrefixText": "This voice is made with AI"
                  },
                  "voice": {
                    "pressurePhrases": ["hurry", "last chance", "only today"],
                    "disclosureMarkers": ["AI assistant"],
                    "disclosureLine": "I am Rupali's AI assistant; you can reach Rupali any time."
                  },
                  "email": { "ownAuthenticatedDomains": ["rupali.example"] },
                  "reviewFairAsk": {
                    "gatingFields": ["sentiment", "survey", "rating", "guess"],
                    "incentivePhrases": ["coupon", "free gift", "discount"],
                    "ratingPhrases": ["5 star", "five star"],
                    "pressurePhrases": ["before you leave", "right now"]
                  }
                }
                """
            )
        );

    public static PolicyRuleSet EmptyRuleSet(bool reviewed = true) =>
        new("empty", "1", reviewed ? "REVIEWED" : "NOT_REVIEWED", Json("{}"));

    public static PolicyCheckRequest Request(
        string channel = "whatsapp",
        string purpose = "reply",
        string text = "Hello, how can I help?",
        string? contactId = "c_meera",
        DateTimeOffset? when = null,
        string content = "{}",
        string kind = "MESSAGE_REPLY",
        string? domain = "beauty_artist",
        string? operation = null
    ) =>
        new(
            Tenant,
            Relationship,
            Guid.Parse("33333333-3333-3333-3333-333333333333"),
            "abc123",
            "req-1",
            kind,
            channel,
            contactId,
            "en-IN",
            text,
            domain,
            purpose,
            operation,
            when ?? Noon,
            Json(content)
        );

    public static ConsentEntry Entry(
        string channel = "whatsapp",
        string purpose = "reply",
        string source = ConsentSources.ContactOptIn,
        bool live = true,
        string? enquiryRef = null
    ) => new("c_meera", channel, purpose, source, live, enquiryRef, Noon.AddDays(-30));

    public static ContactThread Thread(
        DateTimeOffset? lastInbound = null,
        bool introduced = true,
        bool handover = false,
        bool stop = false,
        IReadOnlyList<DateTimeOffset>? marketing = null,
        IReadOnlyList<DateTimeOffset>? reminders = null
    ) => new(lastInbound, introduced, handover, stop, marketing ?? [], reminders ?? []);
}
