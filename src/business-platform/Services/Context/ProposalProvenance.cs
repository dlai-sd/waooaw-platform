// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §4.2 B3 and B4, §5.2 (provenance on proposals, baselines, ledger kinds routed out of the calendar)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R028, WC213-R030, WC213-R031, WC213-R046
// Constitutional basis: C-023, C-049, C-059, C-062, C-063

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.AgentOperation;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>
/// What the agent intake adds when the memory switches are on. With both off, no part of this runs and the intake behaves as it did.
/// </summary>
public interface IProposalGovernance
{
    /// <summary>A finding or profile line must say where it came from, and a goal must start from a baseline and name its measure.</summary>
    bool ProvenanceRequired { get; }

    /// <summary>Predictions and lessons go to the improvement ledger, never to the owner's calendar.</summary>
    bool LedgerEnabled { get; }

    /// <returns>Null when the ledger kept the proposal, else the refusal code.</returns>
    Task<string?> RecordLedgerKindAsync(
        OperationCaller caller,
        OperationProposal proposal,
        CancellationToken ct
    );
}

public static class ProposalProvenanceRules
{
    /// <summary>Kinds an agent may name that only the platform writes: observed facts, results and reconciliations.</summary>
    private static readonly IReadOnlySet<string> PlatformOnlyKinds = new HashSet<string>(
        StringComparer.Ordinal
    )
    {
        "FACT",
        "OBSERVATION",
        "OBSERVED_FACT",
        "RESULT",
        "RECONCILIATION",
    };

    /// <returns>The refusal code, or null when the proposal carries what the intake requires of it.</returns>
    public static string? Check(OperationProposal proposal)
    {
        if (PlatformOnlyKinds.Contains(proposal.Kind))
            return AgentOperationCodes.ProvenanceReserved;
        return proposal.Kind switch
        {
            OperationVocabulary.Kinds.Finding or OperationVocabulary.Kinds.ProfileLabel =>
                CheckProvenance(proposal),
            OperationVocabulary.Kinds.Goal => CheckBaseline(proposal),
            _ => null,
        };
    }

    private static string? CheckProvenance(OperationProposal proposal)
    {
        if (
            proposal.Payload is not { ValueKind: JsonValueKind.Object } payload
            || !payload.TryGetProperty("provenance", out var declared)
            || declared.ValueKind != JsonValueKind.String
        )
            return AgentOperationCodes.ProvenanceMissing;
        switch (declared.GetString())
        {
            case ContextProvenance.Said when proposal.SourceRef is not null:
                return null;
            case ContextProvenance.Inferred
                when proposal.SourceRef is not null && proposal.Confidence is not null:
                return null;
            case ContextProvenance.Said or ContextProvenance.Inferred:
                // Said names the owner's words and Inferred names its evidence and confidence; without them it is not provenance.
                return AgentOperationCodes.ProvenanceMissing;
            case ContextProvenance.Observed or ContextProvenance.Owner:
                return AgentOperationCodes.ProvenanceReserved;
            default:
                return AgentOperationCodes.ProvenanceMissing;
        }
    }

    private static string? CheckBaseline(OperationProposal proposal)
    {
        if (proposal.Payload is not { ValueKind: JsonValueKind.Object } payload)
            return AgentOperationCodes.GoalBaselineMissing;
        var measure =
            payload.TryGetProperty("measure", out var measureValue)
            && measureValue.ValueKind == JsonValueKind.String
            && OperationVocabulary.IsPlainText(measureValue.GetString(), 100);
        var baseline =
            payload.TryGetProperty("baseline", out var baselineValue)
            && (
                baselineValue.ValueKind == JsonValueKind.Number
                || (
                    baselineValue.ValueKind == JsonValueKind.String
                    && OperationVocabulary.IsPlainText(baselineValue.GetString(), 160)
                )
            );
        if (!measure || !baseline)
            return AgentOperationCodes.GoalBaselineMissing;
        foreach (var optional in new[] { "asOf", "source" })
            if (
                payload.TryGetProperty(optional, out var value)
                && (
                    value.ValueKind != JsonValueKind.String
                    || !OperationVocabulary.IsPlainText(value.GetString(), 200)
                )
            )
                return AgentOperationCodes.GoalBaselineMissing;
        return null;
    }
}
