// Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 1 (S4: a switch-gated signed route for verified industry knowledge)
// Constitutional basis: C-023, C-059, C-062, C-063, ADR-046

using System.Text.Json.Serialization;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>
/// A claim as the runtime submits it. It names no tenant and no relationship: both come from the signed workload identity, and a body that names one is
/// not a request. <c>Key</c> is the idempotency key of the claim.
/// </summary>
[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record IndustryKnowledgeSubmission(
    string Key,
    string Text,
    string Quote,
    string SourceUrl,
    DateOnly RetrievedOn,
    string ClaimKind,
    string Risk,
    int VerificationLevel,
    string Support,
    string KnowledgeClass,
    IReadOnlyList<string>? CorroboratedBy = null
);

/// <summary>RECORDED when this call stored the claim; ALREADY_RECORDED when the same key was stored earlier with the same claim.</summary>
public sealed record IndustryKnowledgeReceipt(string Status, string Key)
{
    public const string Recorded = "RECORDED";
    public const string AlreadyRecorded = "ALREADY_RECORDED";
}

public sealed class KnowledgeKeyConflictException() : Exception("idempotency_conflict");

/// <summary>One audit record of a submission: who it was for and what became of it. Identifiers and the outcome only, never the claim's text.</summary>
public sealed record KnowledgeWriteAuditRecord(
    Guid TenantId,
    Guid RelationshipId,
    string Key,
    string Outcome,
    DateTimeOffset At
);

public interface IKnowledgeWriteAudit
{
    void Record(KnowledgeWriteAuditRecord record);
}

/// <summary>The audit goes to the structured log under one event id, as the other platform audits do.</summary>
public sealed class LoggingKnowledgeWriteAudit(ILogger<LoggingKnowledgeWriteAudit> logger)
    : IKnowledgeWriteAudit
{
    private static readonly EventId AuditEvent = new(2280, "IndustryKnowledgeWriteAudit");

    public void Record(KnowledgeWriteAuditRecord record) =>
        logger.LogInformation(
            AuditEvent,
            "Industry knowledge write: tenant={TenantId} relationship={RelationshipId} key={Key} outcome={Outcome} at={At}",
            record.TenantId,
            record.RelationshipId,
            record.Key,
            record.Outcome,
            record.At
        );
}

/// <summary>
/// The write path of the knowledge route. It adds to <see cref="IndustryKnowledgeRecorder"/> only what a network boundary needs: bounds on the corroborating
/// sources, idempotency on the claim key and an audit record. The recorder's refusals (failed, unsupported or insufficiently verified claims, owner keys, a
/// source that is not a public HTTPS page) apply unchanged, and the fact is written in the signed relationship only.
/// </summary>
public sealed class IndustryKnowledgeSubmissionService(
    IndustryKnowledgeRecorder recorder,
    IContextFactStore facts,
    IKnowledgeWriteAudit audit,
    TimeProvider clock
)
{
    public const int MaximumCorroborations = 5;
    public const int MaximumUrlCharacters = 300;

    public async Task<IndustryKnowledgeReceipt> SubmitAsync(
        ContextScope scope,
        IndustryKnowledgeSubmission submission,
        CancellationToken ct
    )
    {
        var claim = new IndustryKnowledgeClaim(
            submission.Key ?? "",
            submission.Text ?? "",
            submission.Quote ?? "",
            submission.SourceUrl ?? "",
            submission.RetrievedOn,
            submission.ClaimKind ?? "",
            submission.Risk ?? "",
            submission.VerificationLevel,
            submission.Support ?? "",
            submission.KnowledgeClass ?? "",
            submission.CorroboratedBy ?? []
        );
        var refusal = Bounds(claim) ?? recorder.Refusal(claim);
        if (refusal is not null)
            throw Refused(scope, claim.Key, refusal);
        var value = IndustryKnowledgeRecorder.ValueOf(claim);
        if (await ExistingAsync(scope, claim.Key, ct) is { } earlier)
            return Replay(scope, claim.Key, earlier, value);
        bool written;
        try
        {
            written = await recorder.RecordAsync(scope.TenantId, scope.RelationshipId, claim, ct);
        }
        catch (ContextRequestException error)
        {
            throw Refused(scope, claim.Key, error.Code);
        }
        if (!written && await ExistingAsync(scope, claim.Key, ct) is { } raced)
            return Replay(scope, claim.Key, raced, value);
        Audit(scope, claim.Key, "recorded");
        return new IndustryKnowledgeReceipt(IndustryKnowledgeReceipt.Recorded, claim.Key);
    }

    private static string? Bounds(IndustryKnowledgeClaim claim)
    {
        if (claim.SourceUrl.Length > MaximumUrlCharacters)
            return "knowledge_source_invalid";
        var corroborations = claim.CorroboratedBy ?? [];
        return
            corroborations.Count > MaximumCorroborations
            || corroborations.Any(url =>
                url is null
                || url.Length > MaximumUrlCharacters
                || !Uri.TryCreate(url, UriKind.Absolute, out var uri)
                || uri.Scheme != Uri.UriSchemeHttps
                || !string.IsNullOrEmpty(uri.UserInfo)
            )
            ? "knowledge_corroboration_invalid"
            : null;
    }

    private async Task<ContextFact?> ExistingAsync(
        ContextScope scope,
        string key,
        CancellationToken ct
    ) =>
        (await facts.ListAsync(scope.TenantId, scope.RelationshipId, clock.GetUtcNow(), ct))
            .Where(fact => fact.Key == key && fact.Provenance == ContextProvenance.Observed)
            .OrderBy(fact => fact.ObservedAt)
            .FirstOrDefault();

    private IndustryKnowledgeReceipt Replay(
        ContextScope scope,
        string key,
        ContextFact earlier,
        System.Text.Json.JsonElement value
    )
    {
        if (
            AgentAdmissionCanonicalizer.Canonicalize(earlier.Value)
            != AgentAdmissionCanonicalizer.Canonicalize(value)
        )
        {
            Audit(scope, key, "conflict");
            throw new KnowledgeKeyConflictException();
        }
        Audit(scope, key, "replayed");
        return new IndustryKnowledgeReceipt(IndustryKnowledgeReceipt.AlreadyRecorded, key);
    }

    private ContextRequestException Refused(ContextScope scope, string key, string code)
    {
        Audit(scope, key, "refused:" + code);
        return new ContextRequestException(code);
    }

    private void Audit(ContextScope scope, string key, string outcome) =>
        audit.Record(
            new KnowledgeWriteAuditRecord(
                scope.TenantId,
                scope.RelationshipId,
                key.Length > 64 ? key[..64] : key,
                outcome,
                clock.GetUtcNow()
            )
        );
}
