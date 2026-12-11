// Implements: architecture/reference/components/dma-executors-pack.md §3.6 (the per-action-type opt-in, CE evidence EXECUTOR_PERMISSION_GRANT and EXECUTOR_PERMISSION_REVOKE, re-read at dispatch) (WC-218 package I)
// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1 U7 (the reader behind action.optin)
// Constitutional basis: C-001, C-023, C-041, C-059, C-063, ADR-069

using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Policy;
using Waooaw.BusinessPlatform.Services.Publication;

namespace Waooaw.BusinessPlatform.Services.RealWork;

public static class ExecutorPermissionKinds
{
    public const string Grant = "EXECUTOR_PERMISSION_GRANT";
    public const string Revoke = "EXECUTOR_PERMISSION_REVOKE";
}

/// <summary>
/// The owner's opt-in for one operation, kept in the real-work ledger as a decision whose artifact is the operation itself. The last grant
/// or revoke wins; an operation never granted, or revoked, reads as not granted. Anything that cannot be read answers null, never true.
/// </summary>
public sealed class LedgerActionPermissionReader(IRealWorkLedger ledger) : IActionPermissionReader
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public Task<bool?> IsGrantedAsync(
        Guid tenantId,
        Guid relationshipId,
        string operation,
        CancellationToken ct
    )
    {
        if (!ExecutorOperations.IsAdmitted(operation))
            return Task.FromResult<bool?>(false);
        try
        {
            var id = ExecutorPermissionIds.For(operation);
            var last = ledger
                .List(tenantId, relationshipId, RealWorkKinds.Decision)
                .Select(record =>
                    (record.Sequence, View: record.Payload.Deserialize<DecisionView>(Json))
                )
                .Where(entry =>
                    entry.View is { } view
                    && view.ArtifactId == id
                    && view.Kind is ExecutorPermissionKinds.Grant or ExecutorPermissionKinds.Revoke
                )
                .OrderBy(entry => entry.Sequence)
                .LastOrDefault();
            return Task.FromResult<bool?>(last.View?.Kind == ExecutorPermissionKinds.Grant);
        }
        catch (Exception exception) when (exception is not OperationCanceledException)
        {
            return Task.FromResult<bool?>(null);
        }
    }
}

public static class ExecutorPermissionIds
{
    /// <summary>The same operation always maps to the same id, so a decision about it is found without a table of its own.</summary>
    public static Guid For(string operation) =>
        new(
            SHA256
                .HashData(Encoding.UTF8.GetBytes($"wc218-executor-permission|{operation}"))
                .AsSpan(0, 16)
        );

    public static string DigestOf(string operation) =>
        RealWorkDigest.Of($"wc218-executor-permission|{operation}");
}

/// <summary>
/// Records the owner's opt-in or revoke: the Constitutional Engine evidence first (an engine that refuses or cannot answer stops it, so
/// nothing is recorded without evidence), then the ledger entry that carries the evidence id. A grant gives no authority by itself: every
/// item still needs both owner acts.
/// </summary>
public sealed class ExecutorPermissionService(
    IRealWorkLedger ledger,
    IRelationshipConstitutionalGateway constitutional,
    TimeProvider clock
)
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public Task<DecisionView> GrantAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        Guid actorId,
        string operation,
        long decisionSpaceVersion,
        CancellationToken ct
    ) =>
        RecordAsync(
            ExecutorPermissionKinds.Grant,
            tenantId,
            relationshipId,
            professionalType,
            actorId,
            operation,
            decisionSpaceVersion,
            ct
        );

    public Task<DecisionView> RevokeAsync(
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        Guid actorId,
        string operation,
        long decisionSpaceVersion,
        CancellationToken ct
    ) =>
        RecordAsync(
            ExecutorPermissionKinds.Revoke,
            tenantId,
            relationshipId,
            professionalType,
            actorId,
            operation,
            decisionSpaceVersion,
            ct
        );

    private async Task<DecisionView> RecordAsync(
        string kind,
        Guid tenantId,
        Guid relationshipId,
        string professionalType,
        Guid actorId,
        string operation,
        long decisionSpaceVersion,
        CancellationToken ct
    )
    {
        if (!ExecutorOperations.IsAdmitted(operation) || actorId == Guid.Empty)
            throw new RealWorkConflictException(PublicationCodes.OperationNotAdmitted);
        var id = ExecutorPermissionIds.For(operation);
        var earlier = ledger
            .List(tenantId, relationshipId, RealWorkKinds.Decision)
            .Count(record =>
                record.Payload.Deserialize<DecisionView>(Json) is { } view
                && view.ArtifactId == id
                && view.Kind is ExecutorPermissionKinds.Grant or ExecutorPermissionKinds.Revoke
            );
        var evidenceId = await constitutional.AuthorizeAndRecordAsync(
            tenantId,
            relationshipId,
            professionalType,
            kind,
            Guid.NewGuid(),
            new
            {
                relationshipId,
                operation,
                actorId,
            },
            checked((int)decisionSpaceVersion),
            ct
        );
        if (evidenceId == Guid.Empty)
            throw new RealWorkConflictException(PublishGuardCodes.EvidenceVerificationRequired);
        var now = clock.GetUtcNow();
        var view = new DecisionView(
            kind,
            id,
            ExecutorPermissionIds.DigestOf(operation),
            evidenceId,
            actorId,
            decisionSpaceVersion,
            now
        );
        var record = ledger.Append(
            tenantId,
            relationshipId,
            RealWorkKinds.Decision,
            $"{kind}:{id:N}:{earlier + 1}",
            JsonSerializer.SerializeToElement(view, Json),
            now
        );
        return record.Payload.Deserialize<DecisionView>(Json)!;
    }
}
