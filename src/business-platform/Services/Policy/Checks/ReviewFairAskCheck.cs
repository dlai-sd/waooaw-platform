// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §10 GI-R028 (WC216-R009, WC216-R013)
// Constitutional basis: C-048, C-049, C-059, C-063

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>review.fair_ask</c>: a review request goes identically to every eligible customer. <c>BLOCK</c> for a gating field in the ask list
/// (<c>content.askList</c>, matched against <c>reviewFairAsk.gatingFields</c>: a sentiment pre-screen, survey, rating or guess), for an
/// incentive, a requested rating or content, or pressure in the text (<c>reviewFairAsk.incentivePhrases</c>, <c>ratingPhrases</c>,
/// <c>pressurePhrases</c>), for a selection of customers other than <c>ALL_ELIGIBLE</c> (<c>content.audience</c>), and for private feedback
/// without the public link (<c>content.privateFeedbackLink</c> with no <c>content.publicReviewLink</c>). <c>HOLD_FOR_OWNER</c>, never a
/// silent drop, while the thread is in an owner hand-over. The phrase lists are rule-set data, never code.
/// </summary>
public sealed class ReviewFairAskCheck(IContactThreadReader threads) : IPolicyCheck
{
    public const string CheckId = "review.fair_ask";

    public string Id => CheckId;
    public bool Dynamic => false;

    public async Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        if (
            !PolicyRequests.Is(request.Purpose, PolicyRequests.ReviewAsk)
            && !request.Kind.StartsWith("REVIEW_ASK", StringComparison.OrdinalIgnoreCase)
        )
            return CheckOutcome.Pass(CheckId);
        if (!PolicyJson.TryObject(ruleSet.Body, "reviewFairAsk", out var rules))
            return CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet);

        var findings = new List<PolicyFinding>();
        var gating = PolicyJson.Strings(rules, "gatingFields");
        foreach (var field in AskFields(request.Content))
            if (PolicyRequests.ContainsAny(field, gating, out _))
                findings.Add(Finding("no gating field in the ask list", "review_ask_gating_field"));
        if (
            PolicyRequests.ContainsAny(
                request.Text,
                PolicyJson.Strings(rules, "incentivePhrases"),
                out _
            )
        )
            findings.Add(Finding("no incentive for a review", "review_ask_incentive"));
        if (
            PolicyRequests.ContainsAny(
                request.Text,
                PolicyJson.Strings(rules, "ratingPhrases"),
                out _
            )
        )
            findings.Add(Finding("no requested rating or content", "review_ask_requested_rating"));
        if (
            PolicyRequests.ContainsAny(
                request.Text,
                PolicyJson.Strings(rules, "pressurePhrases"),
                out _
            )
        )
            findings.Add(Finding("no pressure to review", "review_ask_pressure"));

        var audience = PolicyJson.String(request.Content, "audience");
        if (audience is not null && !PolicyRequests.Is(audience, "ALL_ELIGIBLE"))
            findings.Add(
                Finding(
                    "the ask goes identically to every eligible customer",
                    "review_ask_selective"
                )
            );
        if (
            !string.IsNullOrWhiteSpace(PolicyJson.String(request.Content, "privateFeedbackLink"))
            && string.IsNullOrWhiteSpace(PolicyJson.String(request.Content, "publicReviewLink"))
        )
            findings.Add(
                Finding(
                    "private feedback only alongside the public link",
                    "review_ask_private_only"
                )
            );

        if (findings.Count > 0)
            return new CheckOutcome(CheckId, PolicyVerdict.Block, findings, [], []);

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
        if (thread.InOwnerHandover)
            return CheckOutcome.Fail(
                CheckId,
                PolicyVerdict.HoldForOwner,
                "the owner has this thread: the ask waits until it closes",
                "thread_muted",
                handover: new PolicyHandover(
                    "You are talking with this customer now. The review request is kept and is sent after the conversation closes.",
                    ["SEND_AFTER_THREAD_CLOSES", "DROP_THE_ASK"]
                )
            );
        return CheckOutcome.Pass(CheckId);
    }

    private static PolicyFinding Finding(string rule, string code) =>
        new(CheckId, "fail", rule, null, code);

    /// <summary>Every string of the ask list: an entry is a field name or an object whose string values name the field.</summary>
    private static IEnumerable<string> AskFields(JsonElement content)
    {
        foreach (var entry in PolicyJson.Items(content, "askList"))
        {
            if (entry.ValueKind == JsonValueKind.String)
                yield return entry.GetString() ?? string.Empty;
            else if (entry.ValueKind == JsonValueKind.Object)
                foreach (var property in entry.EnumerateObject())
                    if (property.Value.ValueKind == JsonValueKind.String)
                        yield return property.Value.GetString() ?? string.Empty;
        }
    }
}
