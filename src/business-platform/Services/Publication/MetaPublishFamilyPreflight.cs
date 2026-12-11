// Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §3 checks 4 and 5, U10 (WC217-R011, WC217-R018, WC217-R024)
// Constitutional basis: C-001, C-023, C-059, C-062, C-063

namespace Waooaw.BusinessPlatform.Services.Publication;

/// <summary>
/// The <c>META_PUBLISH</c> part of checks 4 and 5. Check 4: the Instagram connection of the account is ready with its scopes. Check 5: the
/// <c>SandboxGuard</c> of the family allows the account (today's <c>PublishSandboxOnly</c> and <c>SandboxAccountIds</c>, aliased) before
/// anything else, then the scope target of the confirmed approval is the same account, platform and window (C5).
/// </summary>
public sealed class MetaPublishFamilyPreflight(
    IMetaPublishConnection meta,
    ISandboxGuard sandbox,
    IScopeTargetReader scopeTarget
) : IFamilyPreflight
{
    public string Family => SandboxFamilies.MetaPublish;

    public async Task<PreflightResult> CheckConnectionAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var readiness = await meta.GetReadinessAsync(request.TenantId, request.TargetRef, ct);
        return readiness.State switch
        {
            MetaReadinessStates.Ready => PreflightResult.Pass,
            MetaReadinessStates.NeedsRepair => PreflightResult.Refuse(PublicationCodes.NeedsRepair),
            MetaReadinessStates.ScopeMissing => PreflightResult.Refuse(
                PublicationCodes.ScopeMissing
            ),
            _ => PreflightResult.Refuse(PublicationCodes.NeedsConnection),
        };
    }

    public async Task<PreflightResult> CheckTargetAsync(
        ExecutorRequest request,
        CancellationToken ct
    )
    {
        var verdict = await sandbox.CheckAsync(
            request.Family,
            request.TargetKind,
            request.TargetRef,
            ct
        );
        if (!verdict.Allowed)
            return PreflightResult.Refuse(verdict.Code ?? PublicationCodes.SandboxOnly);
        return await scopeTarget.CheckAsync(request, ct);
    }
}
