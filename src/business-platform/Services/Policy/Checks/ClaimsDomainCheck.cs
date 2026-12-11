// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §10 GI-R005 (WC216-R013, WC216-R017)
// Constitutional basis: C-048, C-049, C-059, C-062

using System.Text.Json;

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>claims.domain</c>, the pattern stage: the rule set's <c>claims.&lt;domain&gt;</c> holds <c>prohibited</c> entries (a string, or
/// <c>{phrase, rule, suggestion}</c>) that are <c>BLOCK</c>, and <c>rewrites</c> entries <c>{from, to, rule, suggestion}</c> that are
/// <c>ALLOW_WITH_CHANGES</c> with the compliant wording. The advisory model stage is added by the service and can only raise this verdict.
/// A missing domain or a domain the rule set does not hold is unavailable, never allowed.
/// </summary>
public sealed class ClaimsDomainCheck : IPolicyCheck
{
    public const string CheckId = "claims.domain";

    public string Id => CheckId;
    public bool Dynamic => false;

    public Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        if (string.IsNullOrWhiteSpace(request.Domain))
            return Task.FromResult(CheckOutcome.Unavailable(CheckId, "domain_missing"));
        var claims = PolicyJson.Section(ruleSet.Body, "claims");
        if (!PolicyJson.TryObject(claims, request.Domain, out var domain))
            return Task.FromResult(
                CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet)
            );

        var findings = new List<PolicyFinding>();
        var changes = new List<RequiredChange>();
        var blocked = false;
        foreach (var entry in PolicyJson.Items(domain, "prohibited"))
        {
            var phrase =
                entry.ValueKind == JsonValueKind.String
                    ? entry.GetString()
                    : PolicyJson.String(entry, "phrase");
            if (string.IsNullOrEmpty(phrase) || !Contains(request.Text, phrase))
                continue;
            blocked = true;
            findings.Add(
                new PolicyFinding(
                    CheckId,
                    "fail",
                    PolicyJson.String(entry, "rule") ?? $"prohibited claim: {phrase}",
                    PolicyJson.String(entry, "suggestion"),
                    "claim_prohibited"
                )
            );
        }

        foreach (var rewrite in PolicyJson.Items(domain, "rewrites"))
        {
            var from = PolicyJson.String(rewrite, "from");
            var to = PolicyJson.String(rewrite, "to");
            if (string.IsNullOrEmpty(from) || to is null || !Contains(request.Text, from))
                continue;
            changes.Add(new RequiredChange(from, to));
            findings.Add(
                new PolicyFinding(
                    CheckId,
                    "fail",
                    PolicyJson.String(rewrite, "rule") ?? $"claim needs other wording: {from}",
                    PolicyJson.String(rewrite, "suggestion"),
                    "claim_needs_rewording"
                )
            );
        }

        if (findings.Count == 0)
            return Task.FromResult(CheckOutcome.Pass(CheckId));
        return Task.FromResult(
            new CheckOutcome(
                CheckId,
                blocked ? PolicyVerdict.Block : PolicyVerdict.AllowWithChanges,
                findings,
                blocked ? [] : changes,
                []
            )
        );
    }

    private static bool Contains(string text, string phrase) =>
        text.Contains(phrase, StringComparison.OrdinalIgnoreCase);
}
