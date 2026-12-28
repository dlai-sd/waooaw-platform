// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §4.2, §4.4, §5, §7, §8, §9 GI-R002, GI-R003, GI-R008, GI-R010, GI-R011, GI-R013, GI-R020, GI-R023 (WC216-R001, WC216-R004, WC216-R014, WC216-R015, WC216-R020, WC216-R022, WC216-R023, WC216-R025)
// Constitutional basis: C-048, C-049, C-059, C-062, C-063

using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging;

namespace Waooaw.BusinessPlatform.Services.Policy;

/// <summary>Stable codes and check ids of the policy service.</summary>
public static class PolicyCodes
{
    public const string ServiceCheckId = "policy.service";
    public const string ClassifierCheckId = "claims.model";
    public const string NoRuleSet = "none";

    public const string ServiceUnavailable = "policy_service_unavailable";
    public const string ModelUnavailable = "model_unavailable";
    public const string ModelResultRejected = "model_result_rejected";
    public const string ModelAdvisory = "model_advisory";
    public const string VerdictStale = "verdict_stale";
    public const string ArtifactNotFound = "artifact_not_found";
    public const string DigestMismatch = "digest_mismatch";

    public const string RuleSetNotPublished = "rule_set_not_published";
    public const string RuleSetUnavailable = "rule_set_unavailable";
    public const string NoChecksRegistered = "no_checks_registered";
    public const string VerdictNotStored = "verdict_not_stored";
    public const string CounselStatusMissing = "counsel_status_missing";
    public const string RuleSetInvalid = "rule_set_invalid";
    public const string RuleSetBodyInvalid = "rule_set_body_invalid";
    public const string RuleSetCredentialRefused = "rule_set_credential_refused";
    public const string RuleSetVersionExists = "rule_set_version_exists";
    public const string RuleSetNotFound = "rule_set_not_found";
    public const string RuleSetNotDraft = "rule_set_not_draft";

    public const string PolicyAllowWithChangesNotExecutable =
        "POLICY_ALLOW_WITH_CHANGES_NOT_EXECUTABLE";
    public const string PolicyHoldForOwner = "POLICY_HOLD_FOR_OWNER";
    public const string PolicyHoldSystem = "POLICY_HOLD_SYSTEM";
    public const string PolicyBlock = "POLICY_BLOCK";
    public const string PolicyVerdictMissing = "POLICY_VERDICT_MISSING";
}

/// <summary>
/// <c>Policy:Enabled</c> (absent means off), <c>Policy:RuleSetName</c> (the one rule set the checks read) and
/// <c>Policy:RuleSetCacheSeconds</c> (how long a published rule set is reused).
/// </summary>
public sealed record PolicyOptions(bool Enabled, string RuleSetName, TimeSpan CacheTtl)
{
    public const string DefaultRuleSetName = "platform.policy";
    private const int DefaultCacheSeconds = 30;

    public static PolicyOptions From(IConfiguration configuration) =>
        new(
            string.Equals(
                configuration["Policy:Enabled"],
                "true",
                StringComparison.OrdinalIgnoreCase
            ),
            string.IsNullOrWhiteSpace(configuration["Policy:RuleSetName"])
                ? DefaultRuleSetName
                : configuration["Policy:RuleSetName"]!,
            TimeSpan.FromSeconds(
                int.TryParse(configuration["Policy:RuleSetCacheSeconds"], out var seconds)
                && seconds >= 0
                    ? seconds
                    : DefaultCacheSeconds
            )
        );
}

/// <summary>A recheck of a digest that was never checked (the controller answers 404 <c>artifact_not_found</c>).</summary>
public sealed class PolicyArtifactNotFoundException : Exception;

/// <summary>The artifact id already has a verdict for a different digest (the controller answers 409 <c>digest_mismatch</c>).</summary>
public sealed class PolicyDigestMismatchException : Exception;

/// <summary>The difference a new rule-set version makes to a past artifact (WC216-R025).</summary>
public sealed record PolicyReplayReport(
    string? FromRuleSetVersion,
    string ToRuleSetVersion,
    PolicyVerdict? FromVerdict,
    PolicyVerdict ToVerdict,
    IReadOnlyList<string> ChangedChecks
)
{
    public bool Changed => FromVerdict != ToVerdict || ChangedChecks.Count > 0;
}

/// <summary>
/// Runs the eleven checks, merges them by strictness (BLOCK over HOLD_FOR_OWNER over ALLOW_WITH_CHANGES over ALLOW) and stores the
/// verdict against the digest with the rule-set version. Nothing here ever answers <c>ALLOW</c> by failing: a throwing check, an
/// unreachable source, an unpublished or refused rule set or a verdict that could not be stored is <c>HOLD_FOR_OWNER</c> with code
/// <c>policy_service_unavailable</c>, a system hold the owner cannot approve away.
/// </summary>
public sealed class PolicyCheckService(
    IEnumerable<IPolicyCheck> checks,
    RuleSetRepository ruleSets,
    IPolicyVerdictStore verdicts,
    PolicyOptions options,
    IClaimsClassifier? classifier = null,
    ILogger<PolicyCheckService>? logger = null
) : IPolicyCheckService, IApprovalPolicyRecheck
{
    private sealed record Ran(string CheckId, bool Dynamic, CheckOutcome Outcome);

    public bool Enabled => options.Enabled;

    /// <summary>Only the restriction check, on the artifact as it stands now. Off with the policy; an unpublished rule set or a failing check holds.</summary>
    public async Task<ApprovalPolicyVerdict> RecheckRestrictionsAsync(
        PolicyCheckRequest request,
        CancellationToken ct
    )
    {
        if (!options.Enabled)
            return new ApprovalPolicyVerdict(PolicyVerdict.Allow, []);
        var (ruleSet, failure) = await LoadRuleSetAsync(request, ct);
        if (ruleSet is null)
            return new ApprovalPolicyVerdict(
                PolicyVerdict.HoldForOwner,
                [
                    new PolicyFinding(
                        PolicyCodes.ServiceCheckId,
                        "unavailable",
                        null,
                        null,
                        failure ?? PolicyCodes.NoRuleSet
                    ),
                ]
            );
        var restrictions = checks
            .Where(check => check.Id == Checks.RestrictionsFactsCheck.CheckId)
            .ToArray();
        var ran = await RunAsync(restrictions, request, ruleSet, ct);
        var verdict = ran.Aggregate(
            PolicyVerdict.Allow,
            (worst, item) => item.Outcome.Verdict > worst ? item.Outcome.Verdict : worst
        );
        return new ApprovalPolicyVerdict(
            verdict,
            ran.SelectMany(item => item.Outcome.Findings).ToArray()
        );
    }

    public async Task<PolicyCheckResult> CheckAsync(
        PolicyCheckRequest request,
        CancellationToken ct
    )
    {
        var (ruleSet, failure) = await LoadRuleSetAsync(request, ct);
        if (ruleSet is null)
            return await SystemHoldAsync(request, PolicyCodes.NoRuleSet, failure!, true, ct);
        try
        {
            var prior = await verdicts.ForArtifactAsync(
                request.TenantId,
                request.RelationshipId,
                request.ArtifactId,
                ct
            );
            if (prior.Any(row => row.ArtifactDigest != request.ArtifactDigest))
                throw new PolicyDigestMismatchException();
        }
        catch (PolicyDigestMismatchException)
        {
            throw;
        }
        catch (Exception error) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("Policy verdict store unavailable: {Type}", error.GetType().Name);
            return await SystemHoldAsync(
                request,
                ruleSet.Version,
                PolicyCodes.VerdictNotStored,
                false,
                ct
            );
        }

        var selected = checks.ToArray();
        if (selected.Length == 0)
            return await SystemHoldAsync(
                request,
                ruleSet.Version,
                PolicyCodes.NoChecksRegistered,
                true,
                ct
            );
        var ran = await RunAsync(selected, request, ruleSet, ct);
        var model = await ClassifyAsync(request, ruleSet, ct);
        var merged = Merge(request, ruleSet.Version, ran, model, null);

        try
        {
            var stored = await verdicts.AppendAsync(
                Candidate(request, ruleSet.Version, merged, ran, model),
                ct
            );
            return merged with { StoredWith = stored.VerdictId.ToString("N") };
        }
        catch (Exception error) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("Policy verdict was not stored: {Type}", error.GetType().Name);
            return await SystemHoldAsync(
                request,
                ruleSet.Version,
                PolicyCodes.VerdictNotStored,
                false,
                ct
            );
        }
    }

    public async Task<PolicyCheckResult> RecheckAsync(
        PolicyCheckRequest request,
        CancellationToken ct
    )
    {
        var (ruleSet, failure) = await LoadRuleSetAsync(request, ct);
        if (ruleSet is null)
            return Hold(request, PolicyCodes.NoRuleSet, failure!);
        StoredPolicyVerdict? stored;
        PolicyVerdictBody body;
        try
        {
            stored = await verdicts.LatestAsync(
                request.TenantId,
                request.RelationshipId,
                request.ArtifactDigest,
                ct
            );
            body = stored is null
                ? new PolicyVerdictBody([], [])
                : PolicyVerdictBody.Parse(stored.ChecksJson);
        }
        catch (Exception error) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("Policy verdict unreadable: {Type}", error.GetType().Name);
            return Hold(request, ruleSet.Version, PolicyCodes.VerdictNotStored);
        }
        if (stored is null)
            throw new PolicyArtifactNotFoundException();

        // The static part is what was decided at approval time; only the dynamic checks are asked again, now.
        var staticOutcomes = body.Outcomes.Where(outcome => !outcome.Dynamic).ToArray();
        var staticIds = staticOutcomes.Select(outcome => outcome.CheckId).ToHashSet();
        var staticFindings = body.Checks.Where(finding => staticIds.Contains(finding.CheckId));
        var again = await RunAsync(
            checks.Where(check => check.Dynamic).ToArray(),
            request,
            ruleSet,
            ct
        );
        var findings = staticFindings
            .Concat(again.SelectMany(ran => ran.Outcome.Findings))
            .ToList();
        var decided = staticOutcomes
            .Select(outcome => PolicyVerdictWire.Parse(outcome.Verdict))
            .Concat(again.Select(ran => ran.Outcome.Verdict))
            .ToList();
        // A verdict of an older rule-set version does not cover the current one: it needs a new check.
        if (
            stored.RuleSetVersion != ruleSet.Version
            && !findings.Any(finding => finding.Result == "unavailable")
        )
        {
            findings.Add(
                new PolicyFinding(
                    PolicyCodes.ServiceCheckId,
                    "fail",
                    PolicyCodes.VerdictStale,
                    null,
                    PolicyCodes.VerdictStale
                )
            );
            decided.Add(PolicyVerdict.HoldForOwner);
        }
        var verdict = FailClosed(PolicyVerdicts.Strictest(decided), findings);
        return new PolicyCheckResult(
            verdict,
            ruleSet.Version,
            request.ArtifactDigest,
            findings,
            again.SelectMany(ran => ran.Outcome.RequiredChanges).Distinct().ToArray(),
            again.SelectMany(ran => ran.Outcome.Alternatives).Distinct().ToArray(),
            verdict == PolicyVerdict.HoldForOwner
                ? again
                    .Where(ran => ran.Outcome.Verdict == PolicyVerdict.HoldForOwner)
                    .Select(ran => ran.Outcome.Handover)
                    .FirstOrDefault(handover => handover is not null)
                : null,
            stored.VerdictId.ToString("N")
        );
    }

    /// <summary>
    /// Replays a past artifact against one published or retired rule-set version without storing anything, and reports what changed
    /// against the verdict that stands for its digest.
    /// </summary>
    public async Task<PolicyReplayReport> ReplayAsync(
        PolicyCheckRequest request,
        string ruleSetVersion,
        CancellationToken ct
    )
    {
        var ruleSet =
            await ruleSets.GetVersionAsync(
                request.TenantId,
                request.RelationshipId,
                ruleSetVersion,
                ct
            ) ?? throw new RuleSetRefusedException(PolicyCodes.RuleSetNotFound);
        var ran = await RunAsync(checks.ToArray(), request, ruleSet, ct);
        var replayed = Merge(request, ruleSet.Version, ran, ([], PolicyVerdict.Allow), null);
        var stored = await verdicts.LatestAsync(
            request.TenantId,
            request.RelationshipId,
            request.ArtifactDigest,
            ct
        );
        var before = stored is null
            ? new Dictionary<string, string>()
            : PolicyVerdictBody
                .Parse(stored.ChecksJson)
                .Outcomes.GroupBy(outcome => outcome.CheckId)
                .ToDictionary(group => group.Key, group => group.Last().Verdict);
        var changed = ran.Where(item =>
                !before.TryGetValue(item.CheckId, out var old)
                || old != PolicyVerdicts.Wire(item.Outcome.Verdict)
            )
            .Select(item => item.CheckId)
            .ToArray();
        return new PolicyReplayReport(
            stored?.RuleSetVersion,
            ruleSet.Version,
            stored is null ? null : PolicyVerdictWire.Parse(stored.Verdict),
            replayed.Verdict,
            changed
        );
    }

    private async Task<(PolicyRuleSet? RuleSet, string? Failure)> LoadRuleSetAsync(
        PolicyCheckRequest request,
        CancellationToken ct
    )
    {
        try
        {
            var ruleSet = await ruleSets.GetPublishedAsync(
                request.TenantId,
                request.RelationshipId,
                ct
            );
            if (ruleSet is null)
                return (null, PolicyCodes.RuleSetNotPublished);
            return (ruleSet, null);
        }
        catch (RuleSetRefusedException refused)
        {
            return (null, refused.Code);
        }
        catch (Exception error) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("Rule set unavailable: {Type}", error.GetType().Name);
            return (null, PolicyCodes.RuleSetUnavailable);
        }
    }

    private async Task<IReadOnlyList<Ran>> RunAsync(
        IReadOnlyList<IPolicyCheck> selected,
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        var ran = new List<Ran>(selected.Count);
        foreach (var check in selected)
        {
            CheckOutcome outcome;
            try
            {
                outcome =
                    await check.CheckAsync(request, ruleSet, ct)
                    ?? CheckOutcome.Unavailable(check.Id, PolicyCodes.ServiceUnavailable);
            }
            catch (Exception error) when (!ct.IsCancellationRequested)
            {
                logger?.LogWarning(
                    "Policy check {CheckId} failed: {Type}",
                    check.Id,
                    error.GetType().Name
                );
                outcome = CheckOutcome.Unavailable(check.Id, PolicyCodes.ServiceUnavailable);
            }
            ran.Add(new Ran(check.Id, check.Dynamic, outcome));
        }
        return ran;
    }

    /// <summary>
    /// The model is advisory (C-062): its answer is bound to this request id, its verdicts are clamped to the two raising ones, and
    /// nothing it says reaches the verdict except as a raise. A model that is down leaves the deterministic result and records the finding.
    /// </summary>
    private async Task<(
        IReadOnlyList<PolicyFinding> Findings,
        PolicyVerdict Verdict
    )> ClassifyAsync(PolicyCheckRequest request, PolicyRuleSet ruleSet, CancellationToken ct)
    {
        if (classifier is null || string.IsNullOrWhiteSpace(request.Text))
            return ([], PolicyVerdict.Allow);
        try
        {
            var output = await classifier.ClassifyAsync(request, ruleSet, ct);
            if (!string.Equals(output.RequestId, request.RequestId, StringComparison.Ordinal))
                return (
                    [ModelFinding("unavailable", null, null, PolicyCodes.ModelResultRejected)],
                    PolicyVerdict.Allow
                );
            var findings = new List<PolicyFinding>();
            var verdict = PolicyVerdict.Allow;
            foreach (var finding in output.Findings)
            {
                var raise = finding.Raise switch
                {
                    PolicyVerdict.AllowWithChanges => PolicyVerdict.AllowWithChanges,
                    PolicyVerdict.HoldForOwner or PolicyVerdict.Block => PolicyVerdict.HoldForOwner,
                    _ => PolicyVerdict.Allow,
                };
                if (raise == PolicyVerdict.Allow)
                    continue;
                findings.Add(
                    ModelFinding(
                        "fail",
                        finding.Rule,
                        finding.Suggestion,
                        PolicyCodes.ModelAdvisory
                    )
                );
                verdict = PolicyVerdicts.Strictest([verdict, raise]);
            }
            return (findings, verdict);
        }
        catch (Exception error) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("Claims classifier unavailable: {Type}", error.GetType().Name);
            return (
                [ModelFinding("unavailable", null, null, PolicyCodes.ModelUnavailable)],
                PolicyVerdict.Allow
            );
        }
    }

    private static PolicyFinding ModelFinding(
        string result,
        string? rule,
        string? suggestion,
        string code
    ) => new(PolicyCodes.ClassifierCheckId, result, rule, suggestion, code);

    private static PolicyCheckResult Merge(
        PolicyCheckRequest request,
        string ruleSetVersion,
        IReadOnlyList<Ran> ran,
        (IReadOnlyList<PolicyFinding> Findings, PolicyVerdict Verdict) model,
        string? storedWith
    )
    {
        var findings = ran.SelectMany(item => item.Outcome.Findings)
            .Concat(model.Findings)
            .ToList();
        var verdict = FailClosed(
            PolicyVerdicts.Strictest(
                ran.Select(item => item.Outcome.Verdict).Append(model.Verdict)
            ),
            findings
        );
        return new PolicyCheckResult(
            verdict,
            ruleSetVersion,
            request.ArtifactDigest,
            findings,
            ran.SelectMany(item => item.Outcome.RequiredChanges).Distinct().ToArray(),
            ran.SelectMany(item => item.Outcome.Alternatives).Distinct().ToArray(),
            verdict == PolicyVerdict.HoldForOwner
                ? ran.Where(item => item.Outcome.Verdict == PolicyVerdict.HoldForOwner)
                    .Select(item => item.Outcome.Handover)
                    .FirstOrDefault(handover => handover is not null)
                : null,
            storedWith
        );
    }

    /// <summary>A check that says it could not answer never leaves the verdict below a hold, whatever verdict it attached.</summary>
    private static PolicyVerdict FailClosed(
        PolicyVerdict verdict,
        IEnumerable<PolicyFinding> findings
    ) =>
        verdict < PolicyVerdict.HoldForOwner
        && findings.Any(finding =>
            finding.Result == "unavailable"
            && finding.Code is not (PolicyCodes.ModelUnavailable or PolicyCodes.ModelResultRejected)
        )
            ? PolicyVerdict.HoldForOwner
            : verdict;

    private static StoredPolicyVerdict Candidate(
        PolicyCheckRequest request,
        string ruleSetVersion,
        PolicyCheckResult merged,
        IReadOnlyList<Ran> ran,
        (IReadOnlyList<PolicyFinding> Findings, PolicyVerdict Verdict) model
    )
    {
        var outcomes = ran.Select(item => new StoredCheckOutcome(
                item.CheckId,
                PolicyVerdicts.Wire(item.Outcome.Verdict),
                item.Dynamic
            ))
            .ToList();
        if (model.Findings.Count > 0)
            outcomes.Add(
                new StoredCheckOutcome(
                    PolicyCodes.ClassifierCheckId,
                    PolicyVerdicts.Wire(model.Verdict),
                    false
                )
            );
        return new StoredPolicyVerdict(
            Guid.NewGuid(),
            request.TenantId,
            request.RelationshipId,
            request.ArtifactId,
            request.ArtifactDigest,
            ruleSetVersion,
            1,
            PolicyVerdicts.Wire(merged.Verdict),
            new PolicyVerdictBody(merged.Checks, outcomes).ToJson(),
            DateTimeOffset.UtcNow,
            null
        );
    }

    private static PolicyCheckResult Hold(
        PolicyCheckRequest request,
        string ruleSetVersion,
        string rule
    ) =>
        new(
            PolicyVerdict.HoldForOwner,
            ruleSetVersion,
            request.ArtifactDigest,
            [
                new PolicyFinding(
                    PolicyCodes.ServiceCheckId,
                    "unavailable",
                    rule,
                    null,
                    PolicyCodes.ServiceUnavailable
                ),
            ],
            [],
            [],
            null,
            null
        );

    /// <summary>The system hold, stored when the store still answers so the approval path can read it; a store that is down leaves it unstored.</summary>
    private async Task<PolicyCheckResult> SystemHoldAsync(
        PolicyCheckRequest request,
        string ruleSetVersion,
        string rule,
        bool store,
        CancellationToken ct
    )
    {
        var hold = Hold(request, ruleSetVersion, rule);
        if (!store)
            return hold;
        try
        {
            var outcomes = new[]
            {
                new StoredCheckOutcome(
                    PolicyCodes.ServiceCheckId,
                    PolicyVerdicts.Wire(PolicyVerdict.HoldForOwner),
                    false
                ),
            };
            var stored = await verdicts.AppendAsync(
                new StoredPolicyVerdict(
                    Guid.NewGuid(),
                    request.TenantId,
                    request.RelationshipId,
                    request.ArtifactId,
                    request.ArtifactDigest,
                    ruleSetVersion,
                    1,
                    PolicyVerdicts.Wire(hold.Verdict),
                    new PolicyVerdictBody(hold.Checks, outcomes).ToJson(),
                    DateTimeOffset.UtcNow,
                    null
                ),
                ct
            );
            return hold with { StoredWith = stored.VerdictId.ToString("N") };
        }
        catch (Exception error) when (!ct.IsCancellationRequested)
        {
            logger?.LogWarning("System hold was not stored: {Type}", error.GetType().Name);
            return hold;
        }
    }
}
