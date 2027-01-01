// Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R021 (readiness of the purchased capabilities before payment)
// Constitutional basis: C-059 (Implementation Traceability)

using Waooaw.BusinessPlatform.Services.PromptLayers;

namespace Waooaw.BusinessPlatform.Services;

/// <summary>The exact runtime binding of one purchased skill, as the admission holds it.</summary>
public sealed record PurchasedSkillBinding(
    string SkillId,
    string SkillVersion,
    string PromptVersion,
    string PromptDigest
);

/// <summary>What the customer is buying, and every reason it cannot be delivered now. The reasons are for the operator; the customer is told one plain sentence.</summary>
public sealed record PurchaseReadiness(
    bool Ready,
    IReadOnlyList<string> BlockedReasons,
    IReadOnlyList<PurchasedSkillBinding> Bindings
);

/// <summary>Raised before any order or capture when the purchased capabilities cannot be delivered. Nothing has been created or charged.</summary>
public sealed class PurchaseNotReadyException(IReadOnlyList<string> reasons)
    : Exception("The purchased capabilities are not ready to be delivered.")
{
    public IReadOnlyList<string> Reasons { get; } = reasons;

    public const string CustomerMessage =
        "This professional is not ready to start work for you yet, so nothing has been charged. Please try again shortly or contact support.";
}

public interface IPurchaseReadiness
{
    /// <summary>Throws <see cref="PurchaseNotReadyException"/> when the purchase cannot be delivered; returns when it can or when the check is off.</summary>
    Task RequireReadyAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    );
}

/// <summary>
/// Readiness before payment covers what is being purchased, not only the first conversation: the admission and its current revision, the
/// contract and decision evidence, an exact active runtime binding and operational authority for every purchased skill, the published
/// instruction asset each binding pins, the availability of execution, and the commercial configuration of the accepted offering. It reuses the
/// existing mandate readiness read (<see cref="OperationalMandateResolver.GetReadinessAsync"/>) and adds only what is specific to a purchase.
/// Off by default (<c>PurchaseReadiness:Enabled</c>): with it off nothing changes. The goal predicate is not part of it: a goal is verified
/// after the hire starts, by the confirmation step.
/// </summary>
public sealed class PurchaseReadinessService(
    OperationalMandateResolver resolver,
    IConfiguration configuration,
    IPromptLayerStore? layers = null,
    IConversationExecutionGateway? execution = null
) : IPurchaseReadiness
{
    public const string EnabledKey = "PurchaseReadiness:Enabled";

    /// <summary>The Founder switch that writes <see cref="EnabledKey"/> at runtime (WC236-R021); off unless a value says exactly true.</summary>
    public const string SwitchKey = "purchase_readiness_enabled";

    public async Task RequireReadyAsync(
        Guid tenantId,
        Guid participantId,
        Guid relationshipId,
        CancellationToken cancellationToken
    )
    {
        if (!string.Equals(configuration[EnabledKey], "true", StringComparison.OrdinalIgnoreCase))
            return;
        var readiness = await resolver.GetPurchaseReadinessAsync(
            tenantId,
            participantId,
            relationshipId,
            cancellationToken
        );
        var blocked = readiness.BlockedReasons.ToList();
        if (execution is UnconfiguredConversationExecutionGateway)
            blocked.Add("Execution is unavailable.");
        if (layers is not null)
            foreach (var binding in readiness.Bindings)
                if (!await AssetPublishedAsync(binding, cancellationToken))
                    blocked.Add(
                        $"Skill {binding.SkillId} pins an instruction asset that is not published."
                    );
        if (blocked.Count > 0)
            throw new PurchaseNotReadyException(blocked);
    }

    // The binding pins "name@version" and a digest; the asset must be published and unchanged since it was pinned.
    private async Task<bool> AssetPublishedAsync(
        PurchasedSkillBinding binding,
        CancellationToken cancellationToken
    )
    {
        var at = binding.PromptVersion.LastIndexOf('@');
        if (
            at <= 0
            || !int.TryParse(binding.PromptVersion[(at + 1)..], out var version)
            || await layers!.FindAsync(binding.PromptVersion[..at], version, cancellationToken)
                is not { } layer
        )
            return false;
        return string.Equals(layer.Status, "PUBLISHED", StringComparison.OrdinalIgnoreCase)
            && string.Equals(
                Bare(layer.TextDigest),
                Bare(binding.PromptDigest),
                StringComparison.OrdinalIgnoreCase
            );
    }

    private static string Bare(string digest) =>
        digest.StartsWith("sha256:", StringComparison.OrdinalIgnoreCase) ? digest[7..] : digest;
}
