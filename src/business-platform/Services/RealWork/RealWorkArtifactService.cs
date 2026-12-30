// Implements: architecture/reference/product/ae02-real-work-solution-contract.md DC-2 Locked artifact projection (WC170-R005)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R064
// Constitutional basis: C-005, C-023, C-049, C-059, C-063
// IB: IB-170

using System.Text.Json;
using System.Text.RegularExpressions;

namespace Waooaw.BusinessPlatform.Services.RealWork;

public static class ArtifactStatus
{
    public const string Draft = "DRAFT";
    public const string Proposed = "PROPOSED";
    public const string Locked = "LOCKED";
    public const string Superseded = "SUPERSEDED";
}

public sealed record ArtifactProposal(
    string ArtifactType,
    JsonElement Content,
    string PlainLanguageSummary,
    IReadOnlyList<string>? Limitations = null,
    string? AuthorityBoundary = null,
    Guid? SupersedesArtifactId = null,
    bool Draft = false,
    string? VocabularyVersion = null,
    string? VocabularyDigest = null,
    Guid? OriginDispatchId = null,
    ArtifactProvenance? Provenance = null,
    string? WorkRef = null
);

public sealed record ArtifactView(
    Guid ArtifactId,
    string ArtifactType,
    int Version,
    string Digest,
    string Status,
    DateTimeOffset? LockedAt,
    Guid? ApprovalEvidenceId,
    Guid? SupersedesArtifactId,
    string PlainLanguageSummary,
    IReadOnlyList<string> Limitations,
    string? AuthorityBoundary,
    string? VocabularyVersion,
    string? VocabularyDigest,
    JsonElement Content,
    ArtifactProvenance? Provenance = null,
    DateTimeOffset? ProposedAt = null,
    string? WorkRef = null,
    Guid? OriginDispatchId = null
);

internal sealed record ArtifactPayload(
    Guid ArtifactId,
    string ArtifactType,
    int Version,
    string Digest,
    JsonElement Content,
    string PlainLanguageSummary,
    IReadOnlyList<string> Limitations,
    string? AuthorityBoundary,
    Guid? SupersedesArtifactId,
    bool Draft,
    string? VocabularyVersion,
    string? VocabularyDigest,
    Guid? OriginDispatchId = null,
    ArtifactProvenance? Provenance = null,
    string? WorkRef = null
);

/// <summary>
/// WC229-R031: what an artifact was produced under, beside its content and outside its digest: the producing skill, the professional version that ran, and the digest of the payload
/// schema the professional's own declaration pinned for it. The producing runtime states it; the platform stamps it once with the artifact, seals it to the artifact's digest and never
/// replaces it with a later declaration. It is absent for a proposal that named none: an unpinned artifact stays unpinned, never defaulted to the latest version.
/// </summary>
public sealed record ArtifactProvenance(
    string? SkillId,
    string? ProfessionalVersion,
    string SchemaDigest,
    string? Seal = null
)
{
    public static string SealOf(string artifactType, string artifactDigest, ArtifactProvenance p) =>
        Convert
            .ToHexString(
                System.Security.Cryptography.SHA256.HashData(
                    System.Text.Encoding.UTF8.GetBytes(
                        string.Join(
                            '\n',
                            artifactType,
                            artifactDigest,
                            p.SkillId ?? "",
                            p.ProfessionalVersion ?? "",
                            p.SchemaDigest
                        )
                    )
                )
            )
            .ToLowerInvariant();

    public bool IsSealedTo(string artifactType, string artifactDigest) =>
        string.Equals(Seal, SealOf(artifactType, artifactDigest, this), StringComparison.Ordinal);
}

internal sealed record ArtifactLockPayload(
    Guid ArtifactId,
    string Digest,
    Guid ApprovalEvidenceId,
    DateTimeOffset LockedAt
);

internal sealed record ArtifactRefPayload(Guid ArtifactId, string Digest, Guid? SuccessorId = null);

/// <summary>
/// The owner-side version lifecycle beside the Intent Crystallizer's LockedArtifact (ADR-043). A locked artifact is
/// never edited: a change is a successor version, and a successor never inherits the approval of its predecessor.
/// The lock transition needs a genuine approval evidence id from the approval gate; an empty id is refused.
/// </summary>
public sealed partial class RealWorkArtifactService(
    IRealWorkLedger ledger,
    TimeProvider clock,
    Waooaw.BusinessPlatform.Services.AgentOperation.ICurrentProposalSchemas? schemas = null,
    Microsoft.Extensions.Configuration.IConfiguration? configuration = null
)
{
    /// <summary>
    /// The governed moment from which a proposal of a kind the professional declares a schema for must carry provenance (RealWork:ProvenanceRequiredFrom). Unset means no requirement yet:
    /// artifacts proposed before the moment are the explicitly governed historical set and are not refused for having none. After it, missing or ambiguous provenance is refused when
    /// the artifact is proposed and again when it is approved or acted on, so an unpinned artifact can never pass the protection.
    /// </summary>
    private readonly DateTimeOffset? provenanceRequiredFrom = DateTimeOffset.TryParse(
        configuration?["RealWork:ProvenanceRequiredFrom"],
        System.Globalization.CultureInfo.InvariantCulture,
        System.Globalization.DateTimeStyles.AssumeUniversal,
        out var parsed
    )
        ? parsed
        : null;

    private bool Required(string artifactType, DateTimeOffset at) =>
        provenanceRequiredFrom is { } from
        && at >= from
        && schemas?.DigestsFor(artifactType) is not null;

    [GeneratedRegex("^sha256:[0-9a-f]{64}$")]
    private static partial Regex SchemaDigestPattern();

    // The work reference a turn's lessons were applied under: its run (a UUID) and step, the same pair the application record is written with.
    [GeneratedRegex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}:[0-9]{1,4}$")]
    private static partial Regex WorkRefPattern();

    /// <summary>
    /// An artifact prepared under a payload schema the professional no longer declares cannot be approved or acted on as it is: it must be prepared again, which is a new version
    /// that goes through approval again (the same rule the operation items follow). An artifact with no pin, or a kind the professional declares no schema for, is not checked, and
    /// a pin whose seal does not hold is refused: unknown is never read as unchanged, and a tampered pin is never trusted.
    /// </summary>
    public void RefuseChangedPin(ArtifactView artifact)
    {
        if (artifact.Provenance is not { } pin)
        {
            // Unknown time is treated as after the requirement, never as historical.
            if (Required(artifact.ArtifactType, artifact.ProposedAt ?? DateTimeOffset.MaxValue))
                throw new RealWorkConflictException("REAL_WORK_PROVENANCE_REQUIRED");
            return;
        }
        if (!pin.IsSealedTo(artifact.ArtifactType, artifact.Digest))
            throw new RealWorkConflictException("REAL_WORK_PROVENANCE_INVALID");
        if (
            schemas?.DigestsFor(artifact.ArtifactType) is { } current
            && !current.Contains(pin.SchemaDigest)
        )
            throw new RealWorkConflictException("REAL_WORK_PIN_CHANGED");
    }

    /// <summary>The non-throwing form for the places that answer with a reason.</summary>
    public string? PinRefusal(ArtifactView artifact)
    {
        try
        {
            RefuseChangedPin(artifact);
            return null;
        }
        catch (RealWorkConflictException refused)
        {
            return refused.Code;
        }
    }

    [GeneratedRegex("^[A-Z][A-Z0-9_]{2,63}$")]
    private static partial Regex TypePattern();

    public ArtifactView Propose(Guid tenantId, Guid relationshipId, ArtifactProposal proposal)
    {
        if (
            !TypePattern().IsMatch(proposal.ArtifactType)
            || proposal.Content.ValueKind != JsonValueKind.Object
            || string.IsNullOrWhiteSpace(proposal.PlainLanguageSummary)
            || proposal.PlainLanguageSummary.Length > 2000
            || (
                proposal.Limitations?.Any(item =>
                    string.IsNullOrWhiteSpace(item) || item.Length > 500
                )
                ?? false
            )
            || (proposal.AuthorityBoundary?.Length ?? 0) > 500
            || (proposal.WorkRef is not null && !WorkRefPattern().IsMatch(proposal.WorkRef))
            || (
                proposal.Provenance is { } named
                && (
                    !SchemaDigestPattern().IsMatch(named.SchemaDigest ?? "")
                    || (named.SkillId?.Length ?? 0) > 64
                    || (named.ProfessionalVersion?.Length ?? 0) > 64
                )
            )
        )
            throw new RealWorkConflictException("REAL_WORK_INVALID_REQUEST");
        // An unresolved domain-vocabulary token must never reach a customer as text (DC-1).
        if (
            Mentions(proposal.PlainLanguageSummary)
            || Mentions(proposal.AuthorityBoundary)
            || (proposal.Limitations?.Any(Mentions) ?? false)
        )
            throw new RealWorkConflictException("REAL_WORK_UNRESOLVED_VOCABULARY");

        if (proposal.Provenance is null && Required(proposal.ArtifactType, clock.GetUtcNow()))
            throw new RealWorkConflictException("REAL_WORK_PROVENANCE_REQUIRED");
        var digest = RealWorkDigest.Of(
            JsonSerializer.SerializeToElement(
                new { artifactType = proposal.ArtifactType, content = proposal.Content }
            )
        );
        var current = Fold(ledger.List(tenantId, relationshipId));
        var same = current.Where(item => item.ArtifactType == proposal.ArtifactType).ToArray();
        // The same content prepared under another schema is a new version, not a replay: it is how a changed artifact is prepared again.
        bool SameSchema(ArtifactView item) =>
            proposal.Provenance is null
            || string.Equals(
                item.Provenance?.SchemaDigest,
                proposal.Provenance.SchemaDigest,
                StringComparison.Ordinal
            );
        var repeated = same.FirstOrDefault(item =>
            item.Digest == digest
            && item.SupersedesArtifactId == proposal.SupersedesArtifactId
            && SameSchema(item)
        );
        if (repeated is not null)
            return repeated;
        if (proposal.SupersedesArtifactId is { } predecessorId)
        {
            var predecessor =
                same.FirstOrDefault(item => item.ArtifactId == predecessorId)
                ?? throw new RealWorkConflictException("REAL_WORK_ARTIFACT_NOT_FOUND");
            if (predecessor.Status == ArtifactStatus.Superseded)
                throw new RealWorkConflictException("REAL_WORK_ARTIFACT_STATE_CONFLICT");
            if (predecessor.Digest == digest && SameSchema(predecessor))
                throw new RealWorkConflictException("REAL_WORK_NO_CHANGE");
        }
        var payload = new ArtifactPayload(
            Guid.NewGuid(),
            proposal.ArtifactType,
            same.Length + 1,
            digest,
            proposal.Content,
            proposal.PlainLanguageSummary.Trim(),
            proposal.Limitations ?? [],
            proposal.AuthorityBoundary,
            proposal.SupersedesArtifactId,
            proposal.Draft,
            proposal.VocabularyVersion,
            proposal.VocabularyDigest,
            proposal.OriginDispatchId,
            proposal.Provenance is { } stated
                ? stated with
                {
                    Seal = ArtifactProvenance.SealOf(proposal.ArtifactType, digest, stated),
                }
                : null,
            proposal.WorkRef
        );
        var record = ledger.Append(
            tenantId,
            relationshipId,
            RealWorkKinds.Artifact,
            $"{proposal.ArtifactType}:{digest}:{proposal.SupersedesArtifactId:N}{(proposal.Provenance is { } keyed ? ":" + keyed.SchemaDigest : "")}",
            JsonSerializer.SerializeToElement(payload),
            clock.GetUtcNow()
        );
        var stored = record.Payload.Deserialize<ArtifactPayload>()!;
        return Get(tenantId, relationshipId, stored.ArtifactId)!;
    }

    /// <summary>Moves a DRAFT to PROPOSED: the agent is done and the customer may decide.</summary>
    public ArtifactView Submit(Guid tenantId, Guid relationshipId, Guid artifactId)
    {
        var artifact = Require(tenantId, relationshipId, artifactId);
        if (artifact.Status == ArtifactStatus.Draft)
            ledger.Append(
                tenantId,
                relationshipId,
                RealWorkKinds.ArtifactSubmitted,
                artifactId.ToString("N"),
                JsonSerializer.SerializeToElement(
                    new ArtifactRefPayload(artifactId, artifact.Digest)
                ),
                clock.GetUtcNow()
            );
        else if (artifact.Status != ArtifactStatus.Proposed)
            throw new RealWorkConflictException("REAL_WORK_ARTIFACT_STATE_CONFLICT");
        return Require(tenantId, relationshipId, artifactId);
    }

    public ArtifactView Lock(
        Guid tenantId,
        Guid relationshipId,
        Guid artifactId,
        string digest,
        Guid approvalEvidenceId
    )
    {
        if (approvalEvidenceId == Guid.Empty)
            throw new RealWorkConflictException("REAL_WORK_APPROVAL_EVIDENCE_REQUIRED");
        var artifact = Require(tenantId, relationshipId, artifactId);
        if (!string.Equals(artifact.Digest, digest, StringComparison.Ordinal))
            throw new RealWorkConflictException("REAL_WORK_DIGEST_MISMATCH");
        if (artifact.Status == ArtifactStatus.Locked)
            return artifact;
        if (artifact.Status != ArtifactStatus.Proposed)
            throw new RealWorkConflictException("REAL_WORK_ARTIFACT_STATE_CONFLICT");
        RefuseChangedPin(artifact);
        var now = clock.GetUtcNow();
        ledger.Append(
            tenantId,
            relationshipId,
            RealWorkKinds.ArtifactLocked,
            artifactId.ToString("N"),
            JsonSerializer.SerializeToElement(
                new ArtifactLockPayload(artifactId, artifact.Digest, approvalEvidenceId, now)
            ),
            now
        );
        if (artifact.SupersedesArtifactId is { } predecessorId)
        {
            var predecessor = Require(tenantId, relationshipId, predecessorId);
            ledger.Append(
                tenantId,
                relationshipId,
                RealWorkKinds.ArtifactSuperseded,
                predecessorId.ToString("N"),
                JsonSerializer.SerializeToElement(
                    new ArtifactRefPayload(predecessorId, predecessor.Digest, artifactId)
                ),
                now
            );
        }
        return Require(tenantId, relationshipId, artifactId);
    }

    /// <summary>
    /// WC213-R064: the owner or the system takes a PROPOSED artifact back without a successor (for example after a later
    /// policy refusal). It becomes SUPERSEDED, so it can never be approved. Withdrawing twice changes nothing; a locked
    /// artifact is never withdrawn, because an approval already stands behind it.
    /// </summary>
    public ArtifactView Withdraw(Guid tenantId, Guid relationshipId, Guid artifactId)
    {
        var artifact = Require(tenantId, relationshipId, artifactId);
        if (artifact.Status == ArtifactStatus.Superseded)
            return artifact;
        if (artifact.Status != ArtifactStatus.Proposed)
            throw new RealWorkConflictException("REAL_WORK_ARTIFACT_STATE_CONFLICT");
        ledger.Append(
            tenantId,
            relationshipId,
            RealWorkKinds.ArtifactSuperseded,
            $"withdrawn:{artifactId:N}",
            JsonSerializer.SerializeToElement(new ArtifactRefPayload(artifactId, artifact.Digest)),
            clock.GetUtcNow()
        );
        return Require(tenantId, relationshipId, artifactId);
    }

    /// <summary>
    /// The autonomous dispatch that produced an artifact, recorded once with the artifact itself (it is part of the immutable ledger record, not of the digest). Null for
    /// an artifact that no autonomous turn produced.
    /// </summary>
    public Guid? OriginOf(Guid tenantId, Guid relationshipId, Guid artifactId) =>
        ledger
            .List(tenantId, relationshipId)
            .Where(record => record.Kind == RealWorkKinds.Artifact)
            .Select(record => record.Payload.Deserialize<ArtifactPayload>()!)
            .FirstOrDefault(payload => payload.ArtifactId == artifactId)
            ?.OriginDispatchId;

    public ArtifactView? Get(Guid tenantId, Guid relationshipId, Guid artifactId) =>
        Fold(ledger.List(tenantId, relationshipId))
            .FirstOrDefault(item => item.ArtifactId == artifactId);

    public IReadOnlyList<ArtifactView> List(
        Guid tenantId,
        Guid relationshipId,
        string? artifactType = null
    ) =>
        Fold(ledger.List(tenantId, relationshipId))
            .Where(item => artifactType is null || item.ArtifactType == artifactType)
            .ToArray();

    private ArtifactView Require(Guid tenantId, Guid relationshipId, Guid artifactId) =>
        Get(tenantId, relationshipId, artifactId)
        ?? throw new RealWorkConflictException("REAL_WORK_ARTIFACT_NOT_FOUND");

    public static IReadOnlyList<ArtifactView> Fold(IReadOnlyList<RealWorkRecord> records)
    {
        var views = new Dictionary<Guid, ArtifactView>();
        var order = new List<Guid>();
        foreach (var record in records.OrderBy(item => item.Sequence))
        {
            switch (record.Kind)
            {
                case RealWorkKinds.Artifact:
                    var created = record.Payload.Deserialize<ArtifactPayload>()!;
                    order.Add(created.ArtifactId);
                    views[created.ArtifactId] = new ArtifactView(
                        created.ArtifactId,
                        created.ArtifactType,
                        created.Version,
                        created.Digest,
                        created.Draft ? ArtifactStatus.Draft : ArtifactStatus.Proposed,
                        null,
                        null,
                        created.SupersedesArtifactId,
                        created.PlainLanguageSummary,
                        created.Limitations,
                        created.AuthorityBoundary,
                        created.VocabularyVersion,
                        created.VocabularyDigest,
                        created.Content,
                        created.Provenance,
                        record.CreatedAt,
                        created.WorkRef,
                        created.OriginDispatchId
                    );
                    break;
                case RealWorkKinds.ArtifactSubmitted:
                    var submitted = record.Payload.Deserialize<ArtifactRefPayload>()!;
                    if (views.TryGetValue(submitted.ArtifactId, out var draft))
                        views[submitted.ArtifactId] = draft with
                        {
                            Status = ArtifactStatus.Proposed,
                        };
                    break;
                case RealWorkKinds.ArtifactLocked:
                    var locked = record.Payload.Deserialize<ArtifactLockPayload>()!;
                    if (views.TryGetValue(locked.ArtifactId, out var proposed))
                        views[locked.ArtifactId] = proposed with
                        {
                            Status = ArtifactStatus.Locked,
                            LockedAt = locked.LockedAt,
                            ApprovalEvidenceId = locked.ApprovalEvidenceId,
                        };
                    break;
                case RealWorkKinds.ArtifactSuperseded:
                    var superseded = record.Payload.Deserialize<ArtifactRefPayload>()!;
                    if (views.TryGetValue(superseded.ArtifactId, out var previous))
                        views[superseded.ArtifactId] = previous with
                        {
                            Status = ArtifactStatus.Superseded,
                        };
                    break;
            }
        }
        // A predecessor is retired by the fact that its successor is locked, not by a second write that could be lost.
        foreach (
            var successor in views
                .Values.Where(item =>
                    item.Status == ArtifactStatus.Locked && item.SupersedesArtifactId is not null
                )
                .ToArray()
        )
            if (
                views.TryGetValue(successor.SupersedesArtifactId!.Value, out var retired)
                && retired.Status != ArtifactStatus.Superseded
            )
                views[retired.ArtifactId] = retired with { Status = ArtifactStatus.Superseded };
        return order.Select(id => views[id]).ToArray();
    }

    private static bool Mentions(string? text) =>
        text is not null && text.Contains("{DVE.", StringComparison.Ordinal);
}
