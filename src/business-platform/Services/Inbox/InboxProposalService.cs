// Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md §5.2 (proposal routes HANDOVER, LEAD_TRANSITION, CONTACT_FACT; ADR-071) (WC219-R005, WC219-R006, WC219-R007)
// Constitutional basis: C-001, C-023, C-041, C-059, C-063, ADR-068, ADR-071

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Inbox;

public sealed record ProposalResult(string Kind, string Applied, Guid? ThreadId, Guid? ContactId);

/// <summary>
/// Applies the three proposal kinds this group owns. None of them sends anything: HANDOVER mutes the thread and raises an owner item, LEAD_TRANSITION
/// is validated by <see cref="LeadCaseService"/> against contract 7.5 and writes internal state only, CONTACT_FACT is written into the contact
/// field by <see cref="ContactAggregate"/> with its provenance. Any other kind is refused: an unknown one with
/// <c>DMA_PROPOSAL_KIND_UNKNOWN</c>, and every kind while the inbox switch is off with <c>KIND_NOT_ENABLED</c>.
/// </summary>
public sealed class InboxProposalService(
    IConfiguration configuration,
    ThreadService threads,
    LeadCaseService leads,
    ContactAggregate contacts
)
{
    public const string Handover = "HANDOVER";
    public const string LeadTransition = "LEAD_TRANSITION";
    public const string ContactFact = "CONTACT_FACT";

    private static readonly IReadOnlySet<string> Kinds = new HashSet<string>
    {
        Handover,
        LeadTransition,
        ContactFact,
    };

    public async Task<ProposalResult> ApplyAsync(
        InboxScope scope,
        string kind,
        JsonElement payload,
        string writtenBy,
        CancellationToken ct
    )
    {
        if (!Kinds.Contains(kind))
            throw new InboxException(InboxCodes.ProposalKindUnknown);
        if (!InboxSettings.On(configuration))
            throw new InboxException(InboxCodes.KindNotEnabled);
        if (payload.ValueKind != JsonValueKind.Object)
            throw new InboxException(InboxCodes.RequestInvalid);
        try
        {
            return kind switch
            {
                Handover => await HandoverAsync(scope, payload, ct),
                LeadTransition => await TransitionAsync(scope, payload, ct),
                _ => await FactAsync(scope, payload, writtenBy, ct),
            };
        }
        catch (Exception error)
            when (error is KeyNotFoundException or InvalidOperationException or FormatException)
        {
            throw new InboxException(InboxCodes.RequestInvalid);
        }
    }

    private async Task<ProposalResult> HandoverAsync(
        InboxScope scope,
        JsonElement payload,
        CancellationToken ct
    )
    {
        Expect(payload, "LEAD_HANDOVER");
        var threadId = Guid.Parse(Text(payload, "threadRef"));
        var takeoverClass = Text(payload, "takeoverClass");
        var commitment =
            payload.TryGetProperty("commitment", out var c) && c.ValueKind == JsonValueKind.String
                ? c.GetString()
                : null;
        var summary = new List<string> { $"class {takeoverClass.ToLowerInvariant()}" };
        if (commitment is not null)
            summary.Add($"asked for {commitment.ToLowerInvariant()}");
        summary.AddRange(Codes(payload, "understood", "understood"));
        summary.AddRange(Codes(payload, "undecided", "undecided"));
        if (
            payload.TryGetProperty("quotedWords", out var quoted)
            && quoted.ValueKind == JsonValueKind.Object
        )
            summary.Add($"said (untrusted): {InboxText.Scrub(Text(quoted, "text"), 300)}");
        var thread = await threads.HandoverAsync(
            scope,
            threadId,
            string.Join("; ", summary),
            takeoverClass,
            ct
        );
        return new ProposalResult(Handover, thread.State, thread.ThreadId, thread.ContactId);
    }

    private async Task<ProposalResult> TransitionAsync(
        InboxScope scope,
        JsonElement payload,
        CancellationToken ct
    )
    {
        Expect(payload, "LEAD_STATE_MOVE");
        var leadId = Guid.Parse(Text(payload, "leadId"));
        var from = Text(payload, "fromState");
        var to = Text(payload, "toState");
        // The proposal names the lead only; the platform finds the contact it belongs to, inside this relationship only.
        var lead = await leads.GetByIdAsync(scope, leadId, ct);
        if ((await leads.RequireAsync(scope, lead.ContactId, ct)).LeadId != leadId)
            throw new InboxException(InboxCodes.IllegalTransition);
        var next = await leads.TransitionAsync(scope, lead.ContactId, to, from, ct);
        return new ProposalResult(LeadTransition, next.State, next.ThreadId, lead.ContactId);
    }

    private async Task<ProposalResult> FactAsync(
        InboxScope scope,
        JsonElement payload,
        string writtenBy,
        CancellationToken ct
    )
    {
        Expect(payload, "LEAD_CONTACT_FACT");
        var contactId = Guid.Parse(Text(payload, "contactRef"));
        var evidence = payload.GetProperty("evidence");
        if (evidence.ValueKind != JsonValueKind.Array || evidence.GetArrayLength() == 0)
            throw new InboxException(InboxCodes.RequestInvalid);
        await contacts.WriteFactAsync(
            scope,
            contactId,
            Text(payload, "key"),
            Text(payload, "value"),
            Text(payload, "provenance"),
            Text(evidence[0], "id"),
            writtenBy,
            ct
        );
        return new ProposalResult(ContactFact, "written", null, contactId);
    }

    private static void Expect(JsonElement payload, string type)
    {
        if (Text(payload, "type") != type)
            throw new InboxException(InboxCodes.RequestInvalid);
    }

    private static string Text(JsonElement element, string name) =>
        element.GetProperty(name).GetString() is { Length: > 0 } value
            ? value
            : throw new InboxException(InboxCodes.RequestInvalid);

    private static IEnumerable<string> Codes(JsonElement payload, string name, string label) =>
        payload.TryGetProperty(name, out var list) && list.ValueKind == JsonValueKind.Array
            ? list.EnumerateArray()
                .Where(e => e.ValueKind == JsonValueKind.String)
                .Select(e => $"{label} {e.GetString()}")
            : [];
}
