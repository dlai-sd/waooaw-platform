// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §10 GI-R007 (WC216-R013, WC216-R019)
// Constitutional basis: C-048, C-049, C-059, C-062

using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>voice.conduct</c>, the pattern stage: one question at a time, nothing already observed asked again, no pressure.
/// The owner-facing composer of the Professional Runtime holds the same rules in <c>VoiceConductLinter</c> (Python), which a .NET check
/// cannot call, so the rules are implemented here from rule-set data: <c>voice.pressurePhrases</c> and the facts the platform already holds
/// for the contact (<c>content.knownTopics</c>). The result is <c>ALLOW_WITH_CHANGES</c>; the advisory model stage can only raise it.
/// </summary>
public sealed partial class VoiceConductCheck : IPolicyCheck
{
    public const string CheckId = "voice.conduct";

    public string Id => CheckId;
    public bool Dynamic => false;

    [GeneratedRegex(@"[?？]")]
    private static partial Regex Question();

    [GeneratedRegex(@"(?<=[.!?।？])\s+|\n+")]
    private static partial Regex SentenceEnd();

    public Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        if (!PolicyRequests.IsCustomerMessage(request))
            return Task.FromResult(CheckOutcome.Pass(CheckId));
        if (!PolicyJson.TryObject(ruleSet.Body, "voice", out var voice))
            return Task.FromResult(
                CheckOutcome.Unavailable(CheckId, PolicyRequests.IncompleteRuleSet)
            );

        var findings = new List<PolicyFinding>();
        if (Question().Matches(request.Text).Count > 1)
            findings.Add(
                Finding(
                    "ask one question at a time",
                    "more_than_one_question",
                    "Keep one question and move the other to a later message"
                )
            );

        var knownTopics = PolicyJson.Strings(request.Content, "knownTopics");
        var asked = SentenceEnd()
            .Split(request.Text)
            .Where(sentence => Question().IsMatch(sentence))
            .Where(sentence => PolicyRequests.ContainsAny(sentence, knownTopics, out _))
            .ToArray();
        if (asked.Length > 0)
            findings.Add(
                Finding(
                    "do not ask again what is already known about the customer",
                    "asks_for_a_known_fact",
                    "Use what is known and ask only what is not"
                )
            );

        var pressure = PolicyJson.Strings(voice, "pressurePhrases");
        if (PolicyRequests.ContainsAny(request.Text, pressure, out _))
            findings.Add(
                Finding(
                    "no pressure on the customer",
                    "pressure_wording",
                    "Say it plainly and leave the choice to the customer"
                )
            );

        return Task.FromResult(
            findings.Count == 0
                ? CheckOutcome.Pass(CheckId)
                : new CheckOutcome(CheckId, PolicyVerdict.AllowWithChanges, findings, [], [])
        );
    }

    private static PolicyFinding Finding(string rule, string code, string suggestion) =>
        new(CheckId, "fail", rule, suggestion, code);
}
