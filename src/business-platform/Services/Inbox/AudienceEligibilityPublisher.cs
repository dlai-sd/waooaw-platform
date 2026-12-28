// Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.2 (WC229-R005: the professional works with eligible counts that exclude ineligible and opted-out records)
// Constitutional basis: C-049, C-062, C-063, ADR-068

using System.Text.Json;
using Waooaw.BusinessPlatform.Services.Context;

namespace Waooaw.BusinessPlatform.Services.Inbox;

/// <summary>
/// Gives the professional the eligible count of a segment as a platform-observed fact, so audience work is judged on consented records only. The fact holds counts and closed
/// reasons, never a contact, a name or an identifier; the professional never receives the list (it stays in the Contact Book).
/// </summary>
public sealed class AudienceEligibilityPublisher(
    AudienceSegmentService segments,
    ContextFactWriter facts,
    TimeProvider clock
)
{
    public const string FactKey = "audience_eligibility";

    public async Task<SegmentResult> PublishAsync(
        InboxScope scope,
        SegmentDefinition definition,
        string segmentRef,
        CancellationToken ct
    )
    {
        var result = await segments.ResolveAsync(scope, definition, ct);
        var now = clock.GetUtcNow();
        await facts.RecordAsync(
            ContextWriter.Platform,
            new ContextScope(scope.TenantId, scope.RelationshipId),
            FactKey,
            ContextProvenance.Observed,
            JsonSerializer.SerializeToElement(
                new
                {
                    segmentRef,
                    purpose = definition.Purpose,
                    channel = definition.Channel,
                    eligibleCount = result.EligibleCount,
                    excluded = result.Excluded,
                }
            ),
            $"segment:{segmentRef}:{now:yyyyMMddHHmm}",
            now,
            ct: ct
        );
        return result;
    }
}
