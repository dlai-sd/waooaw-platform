// Implements: architecture/reference/product/ae02-real-work-solution-contract.md DC-2 Execution binding and DC-3 Decision steps (WC170-R005, WC170-R006)
// Implements: architecture/reference/components/dma-mesh-spec-ce-hardening.md Behaviour authorized, CE-1 and CE-2 (WC215-R001 to WC215-R012)
// constitutional_basis: C-001, C-005, C-023, C-059, C-063

using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;
using Waooaw.ConstitutionalEngine.Data.Entities;
using Waooaw.ConstitutionalEngine.Grpc;

namespace Waooaw.ConstitutionalEngine.Evaluators;

/// <summary>
/// Refuses a decision or an execution step that is not bound to one exact locked artifact version. A decision must name
/// the artifact id and its digest; a consequential step must also carry genuine approval and scope-confirmation evidence
/// ids (two different ids) and the LOCKED status the owner read. Anything else is outside this evaluator's scope.
/// With <see cref="ArtifactBindingOptions.StrictDecisions"/> (CE-1) a decision must also be customer explicit,
/// deterministic and name its actor. With <see cref="ArtifactBindingOptions.VerifyEvidence"/> (CE-2) both evidence ids
/// are looked up in the Constitutional Audit Ledger and must belong to this tenant and relationship, have the right
/// action type and state, record the same artifact and digest, match the Decision Space version and be inside the
/// bounded approval window. Every lookup failure denies. With both switches off the behaviour is the pre-WC-215 one.
/// </summary>
public sealed partial class ArtifactBindingEvaluator : IClaimEvaluator
{
    public const string ExecuteStep = "REAL_WORK_EXECUTE_STEP";
    private const string ApprovalAction = "EMPLOYMENT_ACCEPT_ARTIFACT_VERSION";
    private const string ScopeAction = "EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY";
    private const int MaximumWindowHours = 72;
    private static readonly TimeSpan LookupTimeout = TimeSpan.FromSeconds(3);

    private static readonly HashSet<string> Decisions = new(StringComparer.Ordinal)
    {
        ApprovalAction,
        ScopeAction,
    };

    private readonly ArtifactBindingOptions _options;
    private readonly TimeProvider _time;
    private readonly IEvidenceLookup? _lookup;

    public ArtifactBindingEvaluator()
        : this(Options.Create(new ArtifactBindingOptions()), TimeProvider.System, null) { }

    [ActivatorUtilitiesConstructor]
    public ArtifactBindingEvaluator(
        IOptions<ArtifactBindingOptions> options,
        TimeProvider time,
        IEvidenceLookup? lookup
    )
    {
        _options = options.Value;
        _time = time;
        _lookup = lookup;
    }

    public string ClaimId => "C-001; C-005; C-023; C-059; C-063";

    [GeneratedRegex("^[0-9a-f]{64}$")]
    private static partial Regex DigestPattern();

    public async Task<EvaluationResult> EvaluateAsync(
        EvaluationContext context,
        CancellationToken cancellationToken = default
    )
    {
        var decision = Decisions.Contains(context.ActionType);
        if (!decision && context.ActionType != ExecuteStep)
            return Allow("Outside artifact binding scope.");
        try
        {
            using var document = JsonDocument.Parse(
                string.IsNullOrEmpty(context.ActionParameters) ? "{}" : context.ActionParameters
            );
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
                return Deny("Artifact binding envelope is malformed.");
            var artifactId = Read(root, "artifactId", "artifact_id");
            var digest = Read(root, "artifactDigest", "artifact_digest");
            if (!IsGuid(artifactId) || digest is null || !DigestPattern().IsMatch(digest))
                return Deny("The step is not bound to one exact artifact id and digest.");
            if (decision)
            {
                if (_options.StrictDecisions)
                {
                    if (context.ApprovalType != ApprovalType.CustomerExplicit)
                        return Deny("A decision needs explicit approval from the customer.");
                    if (context.DcmCategory != DcmCategory.DeterministicRequired)
                        return Deny("A decision needs deterministic verification.");
                    if (!IsGuid(Read(root, "actorId", "actor_id")))
                        return Deny("A decision needs the identified actor who made it.");
                }
                return Allow("The decision names one exact artifact version.");
            }

            var approval = Read(root, "approvalEvidenceId", "approval_evidence_id");
            var scope = Read(root, "scopeEvidenceId", "scope_evidence_id");
            if (
                !string.Equals(
                    Read(root, "artifactStatus", "artifact_status"),
                    "LOCKED",
                    StringComparison.Ordinal
                )
            )
                return Deny("The artifact is not locked.");
            if (
                !IsGuid(approval)
                || !IsGuid(scope)
                || string.Equals(approval, scope, StringComparison.OrdinalIgnoreCase)
            )
                return Deny("Execution needs separate approval and scope-confirmation evidence.");
            if (!_options.VerifyEvidence)
                return Allow(
                    "The step runs under one locked, approved and scope-confirmed artifact."
                );

            return await VerifyEvidenceAsync(
                context,
                root,
                Guid.Parse(artifactId!),
                digest,
                Guid.Parse(approval!),
                Guid.Parse(scope!),
                cancellationToken
            );
        }
        catch (JsonException)
        {
            return Deny("Artifact binding envelope is malformed.");
        }
    }

    private async Task<EvaluationResult> VerifyEvidenceAsync(
        EvaluationContext context,
        JsonElement root,
        Guid artifactId,
        string digest,
        Guid approvalId,
        Guid scopeId,
        CancellationToken cancellationToken
    )
    {
        if (ReadWindowHours(root) is not { } windowHours)
            return Deny("APPROVAL_WINDOW_INVALID");
        if (
            !Guid.TryParse(context.TenantId, out var tenantId)
            || !Guid.TryParse(context.ContractId, out var contractId)
        )
            return Deny("EVIDENCE_NOT_FOUND");
        if (_lookup is null)
            return Deny("EVIDENCE_UNAVAILABLE");

        EvidenceRecord? approvalRecord;
        EvidenceRecord? scopeRecord;
        try
        {
            using var timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
            timeout.CancelAfter(LookupTimeout);
            approvalRecord = await _lookup.FindAsync(tenantId, approvalId, timeout.Token);
            scopeRecord = await _lookup.FindAsync(tenantId, scopeId, timeout.Token);
        }
        catch (Exception)
        {
            return Deny("EVIDENCE_UNAVAILABLE");
        }

        if (
            approvalRecord is null
            || scopeRecord is null
            || approvalRecord.TenantId != tenantId
            || scopeRecord.TenantId != tenantId
        )
            return Deny("EVIDENCE_NOT_FOUND");
        if (approvalRecord.ContractId != contractId || scopeRecord.ContractId != contractId)
            return Deny("EVIDENCE_CONTRACT_MISMATCH");
        if (
            !string.Equals(approvalRecord.ActionType, ApprovalAction, StringComparison.Ordinal)
            || !string.Equals(scopeRecord.ActionType, ScopeAction, StringComparison.Ordinal)
        )
            return Deny("EVIDENCE_ACTION_TYPE_MISMATCH");
        if (
            approvalRecord.State != EvidenceRecordState.Approved
            || scopeRecord.State != EvidenceRecordState.Approved
        )
            return Deny("EVIDENCE_STATE_INVALID");
        if (
            !Binds(approvalRecord.ProposedContent, artifactId, digest)
            || !Binds(scopeRecord.ProposedContent, artifactId, digest)
        )
            return Deny("ARTIFACT_BINDING_MISMATCH");
        if (scopeRecord.DecisionSpaceVersion != context.DecisionSpaceVersion)
            return Deny("SCOPE_CONFIRMATION_STALE");

        // Age is measured from the CE's own CreatedAt, never from a timestamp the Business Platform sent.
        var now = _time.GetUtcNow();
        var window = TimeSpan.FromHours(windowHours);
        if (now - approvalRecord.CreatedAt > window)
            return Deny("APPROVAL_EXPIRED");
        if (now - scopeRecord.CreatedAt > window)
            return Deny("SCOPE_CONFIRMATION_EXPIRED");
        return Allow(
            "The step runs under one locked, approved and scope-confirmed artifact, both records verified."
        );
    }

    // What the CE itself recorded when the decision was made, never the step's claim about it.
    private static bool Binds(string? recorded, Guid artifactId, string digest)
    {
        if (string.IsNullOrEmpty(recorded))
            return false;
        try
        {
            using var document = JsonDocument.Parse(recorded);
            if (document.RootElement.ValueKind != JsonValueKind.Object)
                return false;
            var recordedId = Read(document.RootElement, "artifactId", "artifact_id");
            var recordedDigest = Read(document.RootElement, "artifactDigest", "artifact_digest");
            return Guid.TryParse(recordedId, out var parsed)
                && parsed == artifactId
                && string.Equals(recordedDigest, digest, StringComparison.Ordinal);
        }
        catch (JsonException)
        {
            return false;
        }
    }

    // A whole number from 1 to 72 (a JSON number or its digits as a string); anything else, or absent, is invalid.
    private static int? ReadWindowHours(JsonElement root)
    {
        foreach (var property in root.EnumerateObject())
        {
            if (
                !string.Equals(
                    property.Name,
                    "approvalWindowHours",
                    StringComparison.OrdinalIgnoreCase
                )
                && !string.Equals(
                    property.Name,
                    "approval_window_hours",
                    StringComparison.OrdinalIgnoreCase
                )
            )
                continue;
            var hours = property.Value.ValueKind switch
            {
                JsonValueKind.Number when property.Value.TryGetInt32(out var number) => number,
                JsonValueKind.String
                    when int.TryParse(
                        property.Value.GetString(),
                        NumberStyles.None,
                        CultureInfo.InvariantCulture,
                        out var text
                    ) => text,
                _ => 0,
            };
            return hours is >= 1 and <= MaximumWindowHours ? hours : null;
        }
        return null;
    }

    private static string? Read(JsonElement root, params string[] names)
    {
        foreach (var property in root.EnumerateObject())
            if (
                names.Contains(property.Name, StringComparer.OrdinalIgnoreCase)
                && property.Value.ValueKind == JsonValueKind.String
            )
                return property.Value.GetString();
        return null;
    }

    private static bool IsGuid(string? value) =>
        Guid.TryParse(value, out var parsed) && parsed != Guid.Empty;

    private EvaluationResult Deny(string reason) => new(ClaimId, EvaluationVerdict.Deny, reason);

    private EvaluationResult Allow(string reason) => new(ClaimId, EvaluationVerdict.Allow, reason);
}
