// Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md §4.1, §4.4, §10 GI-R027 (WC216-R008, WC216-R013)
// Constitutional basis: C-041, C-048, C-049, C-059, C-063

namespace Waooaw.BusinessPlatform.Services.Policy.Checks;

/// <summary>
/// <c>action.optin</c>: the owner has opted into this operation (the CE evidence <c>EXECUTOR_PERMISSION_GRANT</c>) and has not revoked it
/// (<c>EXECUTOR_PERMISSION_REVOKE</c>). Never granted or revoked is <c>BLOCK</c> with <c>ACTION_OPT_IN_MISSING</c>; a reader that cannot
/// answer holds the item. A request with no operation has nothing to opt into. Dynamic: re-run at dispatch.
/// </summary>
public sealed class ActionOptInCheck(IActionPermissionReader permissions) : IPolicyCheck
{
    public const string CheckId = "action.optin";

    public string Id => CheckId;
    public bool Dynamic => true;

    public async Task<CheckOutcome> CheckAsync(
        PolicyCheckRequest request,
        PolicyRuleSet ruleSet,
        CancellationToken ct
    )
    {
        if (string.IsNullOrWhiteSpace(request.Operation))
            return CheckOutcome.Pass(CheckId);

        var granted = await permissions.IsGrantedAsync(
            request.TenantId,
            request.RelationshipId,
            request.Operation,
            ct
        );
        if (granted is null)
            return CheckOutcome.Unavailable(CheckId, "action_permission_unavailable");
        return granted.Value
            ? CheckOutcome.Pass(CheckId)
            : CheckOutcome.Fail(
                CheckId,
                PolicyVerdict.Block,
                $"the owner has not opted into {request.Operation}, or has revoked it",
                "ACTION_OPT_IN_MISSING"
            );
    }
}
