// Implements: architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md §4.1 and §4.2 (the platform writes observed facts; Said and Observed side by side)
// Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R029, WC213-R030, WC213-R032
// Constitutional basis: C-023, C-059, C-062, C-063, FD-22

using System.Text.Json;
using System.Text.RegularExpressions;
using Waooaw.BusinessPlatform.Services.Observation;

namespace Waooaw.BusinessPlatform.Services.Context;

/// <summary>
/// The only way a fact enters the context store. The platform writes what it observed; the owner's own chat words are stored as
/// Said. An agent is refused: it may propose a finding that cites a fact, and the owner decides, but it never writes one.
/// </summary>
public sealed partial class ContextFactWriter(IContextFactStore store, TimeProvider clock)
{
    private const int MaximumValueBytes = 600;

    [GeneratedRegex("^[a-z][a-z0-9_.]{1,63}$")]
    private static partial Regex KeyPattern();

    /// <returns>True when stored; false when the same key, provenance and evidence were already stored.</returns>
    public async Task<bool> RecordAsync(
        ContextWriter writer,
        ContextScope scope,
        string key,
        string provenance,
        JsonElement value,
        string evidenceRef,
        DateTimeOffset? observedAt = null,
        bool googleDerived = false,
        int? retentionDays = null,
        CancellationToken ct = default
    )
    {
        if (writer == ContextWriter.Agent)
            throw new ContextRequestException("observed_write_refused");
        if (
            provenance is not (ContextProvenance.Said or ContextProvenance.Observed)
            || (provenance == ContextProvenance.Observed && writer != ContextWriter.Platform)
        )
            throw new ContextRequestException("observed_write_refused");
        var raw = value.GetRawText();
        if (
            !KeyPattern().IsMatch(key)
            || string.IsNullOrWhiteSpace(evidenceRef)
            || evidenceRef.Length > 256
            || raw.Length > MaximumValueBytes
            || (retentionDays is < 1 or > 365)
        )
            throw new ContextRequestException("context_fact_invalid");
        if (
            ContextCredentialScan.LooksLikeCredential(raw)
            || ContextCredentialScan.LooksLikeCredential(evidenceRef)
        )
            throw new ContextRequestException("credential_like_value");
        var now = clock.GetUtcNow();
        var seenAt = observedAt ?? now;
        var days = ObservationPolicy.Retention(googleDerived, retentionDays);
        var fact = new ContextFact(
            key,
            provenance,
            value,
            evidenceRef,
            seenAt,
            googleDerived,
            days,
            days is null ? null : seenAt.AddDays(days.Value)
        );
        return await store.AppendAsync(
            scope.TenantId,
            scope.RelationshipId,
            fact,
            writer == ContextWriter.Platform ? "PLATFORM" : "OWNER_CHAT",
            now,
            ct
        );
    }
}
