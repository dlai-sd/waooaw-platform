// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §5.2 and §7 (ledger kinds routed to the ledger, switches off by default)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R028, WC213-R037, WC213-R046
// Constitutional basis: C-023, C-049, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Ledger;

/// <summary>The memory switches, read from configuration at the moment of each call. Both are off unless set to true.</summary>
public static class MemorySwitches
{
    public const string ContextRead = "SkillEngine:ContextReadEnabled";
    public const string ImprovementLedger = "SkillEngine:ImprovementLedgerEnabled";
    public const string ConversationHistory = "SkillEngine:ConversationHistoryEnabled";
    public const string OwnerStatements = "SkillEngine:OwnerStatementMemoryEnabled";
    public const string SkillReadiness = "SkillEngine:SkillReadinessEnabled";
    public const string ConversationReferences = "SkillEngine:ConversationReferencesEnabled";

    // WC228 S4: the runtime may submit verified public industry knowledge. Off unless set to true.
    public const string IndustryKnowledgeWrite = "SkillEngine:IndustryKnowledgeWriteEnabled";

    // WC228 S3: the snapshot lists deliverables awaiting the owner's decision. Off unless set to true.
    public const string PendingApprovals = "SkillEngine:PendingApprovalsEnabled";

    public static bool On(IConfiguration configuration, string key) =>
        string.Equals(configuration[key], "true", StringComparison.OrdinalIgnoreCase);
}

/// <summary>Turns a skill's PREDICTION or LESSON proposal into a ledger record. A single number, a missing range or an unknown reconciliation is refused with the ledger's own code.</summary>
public sealed class ConfiguredProposalGovernance(
    IConfiguration configuration,
    ImprovementLedgerService ledger
) : IProposalGovernance
{
    public bool ProvenanceRequired => MemorySwitches.On(configuration, MemorySwitches.ContextRead);

    public bool LedgerEnabled => MemorySwitches.On(configuration, MemorySwitches.ImprovementLedger);

    public async Task<string?> RecordLedgerKindAsync(
        OperationCaller caller,
        OperationProposal proposal,
        CancellationToken ct
    )
    {
        var scope = new LedgerScope(caller.TenantId, caller.RelationshipId);
        var payload = proposal.Payload is { ValueKind: JsonValueKind.Object } value
            ? value
            : JsonDocument.Parse("{}").RootElement;
        try
        {
            if (proposal.Kind == OperationVocabulary.Kinds.Prediction)
                await ledger.RecordPredictionAsync(
                    scope,
                    new PredictionInput(
                        Text(payload, "skillId") ?? string.Empty,
                        Text(payload, "skillVersion"),
                        Text(payload, "operation"),
                        Text(payload, "invocationId"),
                        Text(payload, "metric") ?? string.Empty,
                        Number(payload, "low"),
                        Number(payload, "high"),
                        Text(payload, "unit") ?? string.Empty,
                        Text(payload, "confidence") ?? string.Empty,
                        payload.TryGetProperty("horizonDays", out var horizon)
                        && horizon.TryGetInt32(out var days)
                            ? days
                            : 0,
                        Basis(payload)
                    ),
                    proposal.ProposalKey,
                    ct
                );
            else
            {
                var experiment =
                    payload.TryGetProperty("experiment", out var found)
                    && found.ValueKind == JsonValueKind.Object
                        ? found
                        : JsonDocument.Parse("{}").RootElement;
                await ledger.RecordLessonAsync(
                    scope,
                    new LessonInput(
                        Text(payload, "skillId") ?? string.Empty,
                        proposal.Body ?? proposal.Title,
                        Text(experiment, "hypothesis"),
                        Text(experiment, "outcome"),
                        Text(payload, "reconciliationId")
                    ),
                    proposal.ProposalKey,
                    ct
                );
            }
            return null;
        }
        catch (LedgerException failure)
        {
            return failure.Code;
        }
    }

    private static string? Text(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value) && value.ValueKind == JsonValueKind.String
            ? value.GetString()
            : null;

    private static decimal? Number(JsonElement element, string name) =>
        element.TryGetProperty(name, out var value)
        && value.ValueKind == JsonValueKind.Number
        && value.TryGetDecimal(out var number)
            ? number
            : null;

    private static string[] Basis(JsonElement element) =>
        element.TryGetProperty("basis", out var basis)
        && basis.ValueKind == JsonValueKind.Array
        && basis.EnumerateArray().All(item => item.ValueKind == JsonValueKind.String)
            ? basis.EnumerateArray().Select(item => item.GetString()!).ToArray()
            : [];
}
