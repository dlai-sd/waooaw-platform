// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §4.5 rule 7 (WC216-R013)
// Constitutional basis: C-048, C-049, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>ai.disclosure</c>: the first message to a customer says it is an assistant, with a way to reach the owner. The thread says whether the
/// assistant has introduced itself; if not, the text must hold one of <c>voice.disclosureMarkers</c> of the rule set, otherwise the outcome is
/// <c>ALLOW_WITH_CHANGES</c> with <c>voice.disclosureLine</c> as the wording to add.
/// </summary>
public sealed class AiDisclosureCheck(IContactThreadReader threads) : IPolicyCheck
{
    public const string CheckId = "ai.disclosure";

    public string Id => CheckId;
    public bool Dynamic => false;

    public async Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        if (!PolicyRequests.IsCustomerMessage(request))
            return CheckOutcome.Pass(CheckId);
        if (string.IsNullOrWhiteSpace(request.ContactId))
            return CheckOutcome.Unavailable(CheckId, "contact_missing");

        var thread = await threads.ReadAsync(
            request.TenantId,
            request.RelationshipId,
            request.ContactId,
            ct
        );
        if (thread is null)
            return CheckOutcome.Unavailable(CheckId, "contact_thread_unavailable");
        if (thread.AssistantIntroduced)
            return CheckOutcome.Pass(CheckId);

        var voice = PolicyJson.Section(ruleSet.Body, "voice");
        var markers = PolicyJson.Strings(voice, "disclosureMarkers");
        var line = PolicyJson.String(voice, "disclosureLine");
        if (markers.Count == 0 || string.IsNullOrWhiteSpace(line))
            return CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet);
        if (PolicyRequests.ContainsAny(request.Text, markers, out _))
            return CheckOutcome.Pass(CheckId);

        return CheckOutcome.Fail(
            CheckId,
            PolicyVerdict.AllowWithChanges,
            "the first message to a customer says it is an assistant and how to reach the owner",
            "ai_disclosure_missing",
            line,
            changes: [new RequiredChange(string.Empty, line)]
        );
    }
}
