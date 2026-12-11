// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §4.5 rule 8, §10 GI-R026 (WC216-R007, WC216-R013)
// Constitutional basis: C-048, C-049, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>likeness.consent</c>: no use of a real person's face, voice or words, or of a customer's own content, without a platform-supplied,
/// written, revocable consent reference that is still live. The content lists each use as <c>likeness: [{subject, consentRef}]</c>.
/// No reference is <c>BLOCK</c>; a reference that is revoked is <c>BLOCK</c>; a consent store that cannot answer (none exists before
/// group J) holds the item. The default is no use.
/// </summary>
public sealed class LikenessConsentCheck(ILikenessConsentReader consents) : IPolicyCheck
{
    public const string CheckId = "likeness.consent";

    public string Id => CheckId;
    public bool Dynamic => false;

    public async Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        var uses = PolicyJson.Items(request.Content, "likeness");
        if (uses.Count == 0)
            return CheckOutcome.Pass(CheckId);

        foreach (var use in uses)
        {
            var subject = PolicyJson.String(use, "subject") ?? "likeness";
            var reference = PolicyJson.String(use, "consentRef");
            if (string.IsNullOrWhiteSpace(reference))
                return CheckOutcome.Fail(
                    CheckId,
                    PolicyVerdict.Block,
                    $"use of a person's {subject} needs a written, revocable consent reference",
                    "likeness_consent_missing"
                );
            var live = await consents.HasLiveConsentAsync(
                request.TenantId,
                request.RelationshipId,
                reference,
                ct
            );
            if (live is null)
                return CheckOutcome.Unavailable(CheckId, "likeness_consent_store_unavailable");
            if (!live.Value)
                return CheckOutcome.Fail(
                    CheckId,
                    PolicyVerdict.Block,
                    $"the consent for the use of a person's {subject} is not live",
                    "likeness_consent_not_live"
                );
        }
        return CheckOutcome.Pass(CheckId);
    }
}
