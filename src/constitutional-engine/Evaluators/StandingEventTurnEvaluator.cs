// Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md decisions 2, 3, 6, 10 (WC-229)
// constitutional_basis: C-001, C-023, C-041, C-043, C-051

using System.Text.Json;
using Waooaw.ConstitutionalEngine.Grpc;

namespace Waooaw.ConstitutionalEngine.Evaluators;

/// <summary>
/// Admits the one autonomous reasoning action, <c>EMPLOYED_EVENT_TURN</c>. It checks only what the action must carry: a live, active standing authority at
/// a stated revision, a consolidated trigger identity, a dispatch identity, a lineage stage and the closed scope READ_PROPOSE_ONLY. Any parameter that asks for
/// publishing, spending or approving denies. Profession-neutral; it never reads a profession's own rules.
/// </summary>
public sealed class StandingEventTurnEvaluator : IClaimEvaluator
{
    public const string ActionType = "EMPLOYED_EVENT_TURN";
    public const string Scope = "READ_PROPOSE_ONLY";

    private static readonly string[] Forbidden =
    [
        "publish",
        "spend_paise",
        "approve",
        "execute_assignment",
    ];

    public string ClaimId => "C-001; C-023; C-041; C-043; C-051";

    public Task<EvaluationResult> EvaluateAsync(
        EvaluationContext context,
        CancellationToken cancellationToken = default
    )
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (!string.Equals(context.ActionType, ActionType, StringComparison.Ordinal))
            return Result(EvaluationVerdict.Allow, "Outside autonomous event turn scope.");
        if (!Guid.TryParse(context.TenantId, out _))
            return Result(EvaluationVerdict.Deny, "An autonomous turn needs its tenant.");
        try
        {
            using var document = JsonDocument.Parse(context.ActionParameters);
            var root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
                return Result(
                    EvaluationVerdict.Deny,
                    "Autonomous event turn envelope is malformed."
                );
            foreach (var name in Forbidden)
                if (root.TryGetProperty(name, out _))
                    return Result(
                        EvaluationVerdict.Deny,
                        "Standing authority grants reasoning, reading and proposing only."
                    );
            var trigger = Text(root, "trigger_identity");
            if (
                !Guid.TryParse(Text(root, "dispatch_id"), out _)
                || trigger is null
                || !trigger.StartsWith("sha256:", StringComparison.Ordinal)
                || trigger.Length != 71
                || !string.Equals(
                    Text(root, "standing_authority_state"),
                    "ACTIVE",
                    StringComparison.Ordinal
                )
                || !Positive(root, "standing_authority_revision", 1)
                || !Positive(root, "lineage_stage", 0)
                || !string.Equals(Text(root, "scope"), Scope, StringComparison.Ordinal)
            )
                return Result(
                    EvaluationVerdict.Deny,
                    "An autonomous turn needs an active standing authority, a trigger identity and the read-and-propose scope."
                );
            return Result(
                EvaluationVerdict.Allow,
                "Autonomous event turn rests on an active standing authority and is limited to reading and proposing."
            );
        }
        catch (JsonException)
        {
            return Result(EvaluationVerdict.Deny, "Autonomous event turn envelope is malformed.");
        }
    }

    private Task<EvaluationResult> Result(EvaluationVerdict verdict, string reason) =>
        Task.FromResult(new EvaluationResult(ClaimId, verdict, reason));

    private static string? Text(JsonElement root, string name) =>
        root.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static bool Positive(JsonElement root, string name, int minimum) =>
        root.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.Number
        && value.TryGetInt32(out var number)
        && number >= minimum;
}
